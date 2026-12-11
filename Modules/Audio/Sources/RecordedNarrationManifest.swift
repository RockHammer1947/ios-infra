import Foundation

public enum NarrationAssetError: Error, Equatable {
    case invalidManifest
    case unsafePath
    case invalidFile
    case duplicateReading
    case invalidTimeline
    case scriptMismatch
    case chapterNotAccessible
    case missingReading
}

/// A versioned static asset. ETags help resuming; the digest proves integrity.
public struct NarrationAssetFile: Codable, Equatable, Sendable {
    public let path: String
    public let bytes: Int64
    public let sha256: String
    public let chunks: [RemoteModelManifest.Chunk]?

    public init(path: String, bytes: Int64, sha256: String, chunks: [RemoteModelManifest.Chunk]? = nil) {
        self.path = path
        self.bytes = bytes
        self.sha256 = sha256
        self.chunks = chunks
    }

    public func validate() throws {
        let components = path.split(separator: "/", omittingEmptySubsequences: false)
        guard !path.isEmpty, !components.contains(where: { $0.isEmpty || $0 == "." || $0 == ".." }),
              path.utf8.allSatisfy({ (48 ... 57).contains($0) || (65 ... 90).contains($0)
                  || (97 ... 122).contains($0) || [45, 46, 47, 95].contains($0) })
        else { throw NarrationAssetError.unsafePath }
        guard bytes > 0, sha256.count == 64,
              sha256.utf8.allSatisfy({ (48 ... 57).contains($0) || (97 ... 102).contains($0) })
        else { throw NarrationAssetError.invalidFile }
        if let chunks {
            guard !chunks.isEmpty else { throw NarrationAssetError.invalidFile }
            var cursor: Int64 = 0
            for chunk in chunks {
                guard chunk.offset == cursor, chunk.size > 0, chunk.size <= 1_048_576,
                      cursor <= bytes, chunk.size <= bytes - cursor,
                      chunk.sha256.count == 64,
                      chunk.sha256.utf8.allSatisfy({ (48 ... 57).contains($0) || (97 ... 102).contains($0) })
                else { throw NarrationAssetError.invalidFile }
                cursor += chunk.size
            }
            guard cursor == bytes else { throw NarrationAssetError.invalidFile }
        } else if bytes > 1_048_576 {
            throw NarrationAssetError.invalidFile
        }
    }

    /// Reuse the proven Range/ETag/chunk-integrity transfer implementation.
    /// Cache identity depends on the bytes, not which trial/edition requested it.
    public func transferManifest(baseURL: URL) throws -> RemoteModelManifest {
        try validate()
        guard baseURL.scheme == "https", baseURL.host != nil,
              baseURL.user == nil, baseURL.password == nil,
              baseURL.query == nil, baseURL.fragment == nil
        else { throw NarrationAssetError.invalidManifest }
        return try RemoteModelManifest(schemaVersion: 1, release: "asset-\(sha256)",
            engine: "recorded-narration", locale: "shared", baseURL: baseURL,
            files: [.init(name: "asset", object: path, size: bytes, sha256: sha256,
                chunks: chunks ?? [.init(offset: 0, size: bytes, sha256: sha256)])],
            installedSize: bytes).validated()
    }
}

public struct NarrationDownloadPlan: Equatable, Sendable {
    public let locale: String
    public let totalBytes: Int64
    public let additionalBytes: Int64
    /// Only missing files; verified trial audio is reused after full unlock.
    public let files: [NarrationAssetFile]
}

public struct ChapterNarrationAsset: Codable, Equatable, Sendable, Identifiable {
    public let chapter: Int
    public let mode: ReadingMode
    public let duration: Double
    public let scriptSHA256: String
    public let audio: NarrationAssetFile
    public let timeline: NarrationAssetFile

    public var id: String { "\(chapter).\(mode.rawValue)" }
}

/// Small enough to bundle. Waveforms and per-word timelines stay outside the IPA.
public struct RecordedNarrationManifest: Codable, Equatable, Sendable {
    public let schemaVersion: Int
    public let contentVersion: String
    public let locale: String
    public let voiceID: String
    public let voiceName: String
    public let baseURL: URL
    public let assets: [ChapterNarrationAsset]

    public static let supportedLocales: Set<String> = [
        "de-DE", "fr-FR", "es-ES", "it-IT", "pt-PT", "pt-BR",
    ]

    public func validate() throws {
        guard schemaVersion == 1, Self.supportedLocales.contains(locale),
              !contentVersion.isEmpty, !voiceID.isEmpty, !voiceName.isEmpty,
              baseURL.scheme == "https", baseURL.host != nil,
              baseURL.user == nil, baseURL.password == nil,
              baseURL.query == nil, baseURL.fragment == nil,
              !assets.isEmpty
        else { throw NarrationAssetError.invalidManifest }
        var identities = Set<String>()
        var paths = Set<String>()
        var hashSizes: [String: Int64] = [:]
        var total: Int64 = 0
        for asset in assets {
            guard (1 ... 81).contains(asset.chapter), asset.mode != .vernacular,
                  asset.duration.isFinite, asset.duration > 0,
                  asset.scriptSHA256.count == 64,
                  asset.scriptSHA256.utf8.allSatisfy({ (48 ... 57).contains($0) || (97 ... 102).contains($0) })
            else { throw NarrationAssetError.invalidManifest }
            guard identities.insert(asset.id).inserted else { throw NarrationAssetError.duplicateReading }
            for file in [asset.audio, asset.timeline] {
                try file.validate()
                guard hashSizes[file.sha256].map({ $0 == file.bytes }) != false else {
                    throw NarrationAssetError.invalidFile
                }
                hashSizes[file.sha256] = file.bytes
                guard paths.insert(file.path).inserted else { throw NarrationAssetError.invalidFile }
                let sum = total.addingReportingOverflow(file.bytes)
                guard !sum.overflow else { throw NarrationAssetError.invalidFile }
                total = sum.partialValue
            }
        }
    }

    /// Access is expressed as canonical chapter IDs, never a per-locale quota.
    public func filesToPrepare(chapters: Set<Int>, accessible: Set<Int>) throws -> [NarrationAssetFile] {
        guard chapters.isSubset(of: accessible) else { throw NarrationAssetError.chapterNotAccessible }
        try validate()
        guard chapters.isSubset(of: Set(assets.map(\.chapter))) else { throw NarrationAssetError.missingReading }
        return assets.filter { chapters.contains($0.chapter) }.flatMap { [$0.audio, $0.timeline] }
    }

    public func downloadPlan(chapters: Set<Int>, accessible: Set<Int>, installedHashes: Set<String> = []) throws -> NarrationDownloadPlan {
        let selected = try filesToPrepare(chapters: chapters, accessible: accessible)
        var seen = Set<String>()
        let unique = selected.filter { seen.insert($0.sha256).inserted }
        let missing = unique.filter { !installedHashes.contains($0.sha256) }
        return NarrationDownloadPlan(locale: locale, totalBytes: unique.reduce(0) { $0 + $1.bytes },
            additionalBytes: missing.reduce(0) { $0 + $1.bytes }, files: missing)
    }

    public func url(for file: NarrationAssetFile) throws -> URL {
        try file.validate()
        return baseURL.appendingPathComponent(file.path)
    }

    public var hasCompleteBook: Bool {
        let expected = Set((1 ... 81).flatMap { number in
            ["\(number).original", "\(number).interpretation"]
        })
        return Set(assets.map(\.id)) == expected
    }
}

public struct NarrationWordCue: Codable, Equatable, Sendable {
    /// UTF-16 offsets are shared explicitly with the future Android consumer.
    public let utf16Offset: Int
    public let utf16Length: Int
    public let start: Double
    public let end: Double
}

public struct NarrationSegmentCue: Codable, Equatable, Sendable {
    public let text: String
    public let start: Double
    public let end: Double
    public let words: [NarrationWordCue]

    public func highlightedCharacterCount(at time: Double) -> Int {
        guard time.isFinite else { return 0 }
        if time >= end { return text.count }
        var utf16End = 0
        for word in words where time >= word.start {
            let fraction = min(1, max(0, (time - word.start) / max(0.001, word.end - word.start)))
            utf16End = max(utf16End, word.utf16Offset + Int(floor(Double(word.utf16Length) * fraction)))
        }
        let limit = min(text.utf16.count, max(0, utf16End))
        var units = 0
        var characters = 0
        for character in text {
            let next = units + character.utf16.count
            guard next <= limit else { break }
            units = next
            characters += 1
        }
        return characters
    }
}

public struct NarrationCueSheet: Codable, Equatable, Sendable {
    public let schemaVersion: Int
    public let scriptSHA256: String
    public let duration: Double
    public let segments: [NarrationSegmentCue]

    public func validate(scriptSHA256 expectedHash: String, spokenSegments: [String]) throws {
        guard scriptSHA256 == expectedHash,
              NarrationScript.canonicalText(segments.map(\.text)) == NarrationScript.canonicalText(spokenSegments)
        else { throw NarrationAssetError.scriptMismatch }
        guard schemaVersion == 1, duration.isFinite, duration > 0, !segments.isEmpty
        else { throw NarrationAssetError.invalidTimeline }
        var previousEnd = 0.0
        for segment in segments {
            guard segment.start.isFinite, segment.end.isFinite,
                  segment.start >= previousEnd, segment.end > segment.start,
                  segment.end <= duration + 0.05, !segment.words.isEmpty
            else { throw NarrationAssetError.invalidTimeline }
            var wordEnd = segment.start
            var characterEnd = 0
            for word in segment.words {
                guard word.start.isFinite, word.end.isFinite,
                      word.start >= wordEnd, word.end >= word.start, word.end <= segment.end + 0.05,
                      word.utf16Offset >= characterEnd, word.utf16Length > 0,
                      word.utf16Offset <= segment.text.utf16.count,
                      word.utf16Length <= segment.text.utf16.count - word.utf16Offset
                else { throw NarrationAssetError.invalidTimeline }
                wordEnd = word.end
                characterEnd = word.utf16Offset + word.utf16Length
            }
            previousEnd = segment.end
        }
    }
}

public enum NarrationScript {
    /// Grouping may differ between on-device synthesis and longer prerecorded
    /// passages. Compare the complete spoken text without losing punctuation.
    public static func canonicalText(_ lines: [String]) -> String {
        lines.joined(separator: " ").split(whereSeparator: \.isWhitespace).joined(separator: " ")
    }
}
