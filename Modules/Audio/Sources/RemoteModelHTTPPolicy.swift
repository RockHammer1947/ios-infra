import Foundation

/// The only response outcomes a resumable model downloader may act on.
public enum RemoteModelHTTPDecision: Equatable, Sendable {
    /// Append the response body to the already persisted bytes for this chunk.
    case append(etag: String)
    /// Discard the partial chunk before consuming a full `200` response.
    case reset(etag: String?)
    /// The server says the requested range is exhausted; verify the local chunk.
    case verifyLocal
    /// The local chunk is not complete and must be requested from byte zero.
    case restart
}

/// Strict validation for HTTP responses used by resumable model downloads.
///
/// Keeping this policy independent of `URLSession` makes response handling
/// deterministic and prevents an unexpected proxy/CDN response from being
/// appended to unrelated partial bytes.
public enum RemoteModelHTTPPolicy {
    public enum ValidationError: Error, Equatable, Sendable {
        case invalidLocalChunkSize(Int64)
        case invalidObjectSize(Int64)
        case unsupportedStatus(Int)
        case missingContentRange
        case malformedContentRange(String)
        case rangeMismatch(expectedStart: Int64, expectedEnd: Int64, actualStart: Int64, actualEnd: Int64)
        case objectSizeMismatch(expected: Int64, actual: Int64)
        case missingETag
        case etagMismatch(expected: String, actual: String)
    }

    private struct DecisionContext {
        let expectedETag: String?
        let localChunkBytes: Int64
        let chunk: RemoteModelManifest.Chunk
        let objectSize: Int64
    }

    private struct SatisfiedContentRange {
        let start: Int64
        let end: Int64
        let total: Int64
    }

    // Keep the established call-site API while routing the policy through a context value.
    // swiftlint:disable:next function_parameter_count
    public static func decision(
        statusCode: Int,
        contentRange: String?,
        etag: String?,
        expectedETag: String?,
        localChunkBytes: Int64,
        chunk: RemoteModelManifest.Chunk,
        objectSize: Int64
    ) throws -> RemoteModelHTTPDecision {
        let context = DecisionContext(
            expectedETag: expectedETag,
            localChunkBytes: localChunkBytes,
            chunk: chunk,
            objectSize: objectSize
        )
        try validate(context)

        switch statusCode {
        case 200:
            return .reset(etag: normalizedETag(etag))
        case 206:
            return try partialDecision(contentRange: contentRange, etag: etag, context: context)
        case 416:
            return try rangeNotSatisfiableDecision(contentRange: contentRange, etag: etag, context: context)
        default:
            throw ValidationError.unsupportedStatus(statusCode)
        }
    }

    private static func validate(_ context: DecisionContext) throws {
        let objectSize = context.objectSize
        guard objectSize > 0 else { throw ValidationError.invalidObjectSize(objectSize) }
        let localChunkBytes = context.localChunkBytes
        let chunk = context.chunk
        guard localChunkBytes >= 0, localChunkBytes <= chunk.size else {
            throw ValidationError.invalidLocalChunkSize(localChunkBytes)
        }
    }

    private static func partialDecision(
        contentRange: String?,
        etag: String?,
        context: DecisionContext
    ) throws -> RemoteModelHTTPDecision {
        guard context.localChunkBytes < context.chunk.size else {
            throw ValidationError.invalidLocalChunkSize(context.localChunkBytes)
        }
        guard let contentRange else { throw ValidationError.missingContentRange }
        let parsed = try parseSatisfiedContentRange(contentRange)
        let expectedRange = try expectedRange(context: context, contentRange: contentRange)
        guard parsed.start == expectedRange.start, parsed.end == expectedRange.end else {
            throw ValidationError.rangeMismatch(
                expectedStart: expectedRange.start,
                expectedEnd: expectedRange.end,
                actualStart: parsed.start,
                actualEnd: parsed.end
            )
        }
        guard parsed.total == context.objectSize else {
            throw ValidationError.objectSizeMismatch(expected: context.objectSize, actual: parsed.total)
        }
        let responseETag = try requiredETag(etag)
        try validateETag(responseETag, expected: context.expectedETag)
        return .append(etag: responseETag)
    }

    private static func expectedRange(
        context: DecisionContext,
        contentRange: String
    ) throws -> (start: Int64, end: Int64) {
        let (chunkEndExclusive, overflow) = context.chunk.offset.addingReportingOverflow(context.chunk.size)
        guard !overflow, chunkEndExclusive > context.chunk.offset else {
            throw ValidationError.malformedContentRange(contentRange)
        }
        let (start, startOverflow) = context.chunk.offset.addingReportingOverflow(context.localChunkBytes)
        guard !startOverflow else { throw ValidationError.malformedContentRange(contentRange) }
        return (start, chunkEndExclusive - 1)
    }

    private static func rangeNotSatisfiableDecision(
        contentRange: String?,
        etag: String?,
        context: DecisionContext
    ) throws -> RemoteModelHTTPDecision {
        if let contentRange {
            let total = try parseUnsatisfiedContentRange(contentRange)
            guard total == context.objectSize else {
                throw ValidationError.objectSizeMismatch(expected: context.objectSize, actual: total)
            }
        }
        if let responseETag = normalizedETag(etag) {
            try validateETag(responseETag, expected: context.expectedETag)
        }
        return context.localChunkBytes == context.chunk.size ? .verifyLocal : .restart
    }

    private static func validateETag(_ responseETag: String, expected: String?) throws {
        if let expectedETag = normalizedETag(expected), responseETag != expectedETag {
            throw ValidationError.etagMismatch(expected: expectedETag, actual: responseETag)
        }
    }

    private static func requiredETag(_ value: String?) throws -> String {
        guard let value = normalizedETag(value) else { throw ValidationError.missingETag }
        return value
    }

    private static func normalizedETag(_ value: String?) -> String? {
        guard let value else { return nil }
        let normalized = value.trimmingCharacters(in: .whitespacesAndNewlines)
        return normalized.isEmpty ? nil : normalized
    }

    private static func parseSatisfiedContentRange(_ value: String) throws -> SatisfiedContentRange {
        let original = value
        let value = value.trimmingCharacters(in: .whitespacesAndNewlines)
        guard value.lowercased().hasPrefix("bytes ") else {
            throw ValidationError.malformedContentRange(original)
        }
        let payload = value.dropFirst(6)
        let slash = payload.split(separator: "/", omittingEmptySubsequences: false)
        guard slash.count == 2,
              let total = Int64(slash[1]),
              total > 0
        else { throw ValidationError.malformedContentRange(original) }
        let range = slash[0].split(separator: "-", omittingEmptySubsequences: false)
        guard range.count == 2,
              let start = Int64(range[0]),
              let end = Int64(range[1]),
              start >= 0,
              end >= start,
              end < total
        else { throw ValidationError.malformedContentRange(original) }
        return SatisfiedContentRange(start: start, end: end, total: total)
    }

    private static func parseUnsatisfiedContentRange(_ value: String) throws -> Int64 {
        let original = value
        let value = value.trimmingCharacters(in: .whitespacesAndNewlines)
        guard value.lowercased().hasPrefix("bytes */"),
              let total = Int64(value.dropFirst(8)),
              total > 0
        else { throw ValidationError.malformedContentRange(original) }
        return total
    }
}
