import CryptoKit
import Foundation

extension RemoteModelManager {
    func startTransfer(
        _ descriptor: RemoteModelTransferDescriptor,
        downloadedBytes: Int64,
        result: String
    ) {
        guard isDownloadAuthorized else {
            activeTransfer = nil
            state.transition(to: .notInstalled, downloadedBytes: downloadedBytes)
            finishModelDownloadMeasurement()
            return
        }
        transferStartedAt[descriptor] = Date()
        AudioDiagnostics.remoteModel(
            "model_transfer_started",
            release: descriptor.release,
            object: objectName(for: descriptor),
            bytes: downloadedBytes,
            retry: currentRetryCount(for: descriptor),
            result: result
        )
        transferDriver.start(descriptor)
    }

    func finishModelDownloadMeasurement() {
        modelDownloadInterval?.finish()
        modelDownloadInterval = nil
    }

    func objectName(for descriptor: RemoteModelTransferDescriptor) -> String {
        guard let manifest,
              manifest.files.indices.contains(descriptor.fileIndex)
        else { return descriptor.fileName }
        return manifest.files[descriptor.fileIndex].object
    }

    func currentRetryCount(for descriptor: RemoteModelTransferDescriptor) -> Int {
        max(retryCounts[descriptor, default: 0], connectivityRetryCounts[descriptor, default: 0])
    }

    func takeTransferDuration(for descriptor: RemoteModelTransferDescriptor) -> Int64 {
        elapsedMilliseconds(since: transferStartedAt.removeValue(forKey: descriptor))
    }

    func elapsedMilliseconds(since date: Date?) -> Int64 {
        guard let date else { return 0 }
        return max(0, Int64(Date().timeIntervalSince(date) * 1000))
    }

    func logResumeSuccessIfNeeded(
        _ descriptor: RemoteModelTransferDescriptor,
        status: Int,
        bytes: Int64,
        retry: Int,
        durationMilliseconds: Int64
    ) {
        guard shouldLogResumeSuccess else { return }
        shouldLogResumeSuccess = false
        AudioDiagnostics.remoteModel(
            "model_resume_succeeded",
            release: descriptor.release,
            object: objectName(for: descriptor),
            status: status,
            bytes: bytes,
            retry: retry,
            durationMilliseconds: durationMilliseconds,
            result: "hash_passed"
        )
    }

    static func statusCode(for failure: ModelDownloadFailure) -> Int {
        if case let .server(statusCode) = failure { return statusCode }
        return 0
    }

    static func resultLabel(for failure: ModelDownloadFailure) -> String {
        switch failure {
        case .manifest: "manifest"
        case .network: "network"
        case .server: "server"
        case .integrity: "integrity"
        case .insufficientStorage: "storage"
        case .unknown: "unknown"
        }
    }

    func allDescriptors(manifest: RemoteModelManifest) -> [RemoteModelTransferDescriptor] {
        manifest.files.indices.flatMap { fileIndex in
            manifest.files[fileIndex].chunks.indices.compactMap { chunkIndex in
                try? RemoteModelTransferDescriptor(
                    manifest: manifest,
                    fileIndex: fileIndex,
                    chunkIndex: chunkIndex
                )
            }
        }
    }

    static func materializeCandidate(
        source: URL,
        decision: RemoteModelHTTPDecision,
        descriptor: RemoteModelTransferDescriptor
    ) async throws -> URL {
        try await Task.detached(priority: .utility) {
            switch decision {
            case .append:
                return source
            case .reset:
                return try materializeResetCandidate(source: source, descriptor: descriptor)
            case .verifyLocal, .restart:
                throw RemoteModelStore.StoreError.chunkSizeMismatch(
                    fileName: descriptor.fileName,
                    index: descriptor.chunkIndex,
                    expected: descriptor.size,
                    actual: 0
                )
            }
        }.value
    }

    private nonisolated static func materializeResetCandidate(
        source: URL,
        descriptor: RemoteModelTransferDescriptor
    ) throws -> URL {
        let attributes = try FileManager.default.attributesOfItem(atPath: source.path)
        let sourceSize = (attributes[.size] as? NSNumber)?.int64Value ?? -1
        guard sourceSize == descriptor.objectSize else {
            throw RemoteModelStore.StoreError.fileSizeMismatch(
                fileName: descriptor.fileName,
                expected: descriptor.objectSize,
                actual: sourceSize
            )
        }
        let candidate = source.deletingLastPathComponent()
            .appendingPathComponent("candidate-\(UUID().uuidString)")
        guard FileManager.default.createFile(atPath: candidate.path, contents: nil) else {
            throw CocoaError(.fileWriteUnknown)
        }
        let input = try FileHandle(forReadingFrom: source)
        let output = try FileHandle(forWritingTo: candidate)
        do {
            try input.seek(toOffset: UInt64(descriptor.offset))
            var remaining = descriptor.size
            while remaining > 0 {
                let count = Int(min(remaining, 1_048_576))
                guard let data = try input.read(upToCount: count), !data.isEmpty else {
                    throw CocoaError(.fileReadCorruptFile)
                }
                try output.write(contentsOf: data)
                remaining -= Int64(data.count)
            }
            try output.synchronize()
            try input.close()
            try output.close()
            return candidate
        } catch {
            try? input.close()
            try? output.close()
            try? FileManager.default.removeItem(at: candidate)
            throw error
        }
    }

    static func verifyFullObject(
        source: URL,
        file: RemoteModelManifest.File
    ) async throws {
        try await Task.detached(priority: .utility) {
            let attributes = try FileManager.default.attributesOfItem(atPath: source.path)
            let size = (attributes[.size] as? NSNumber)?.int64Value ?? -1
            guard size == file.size else {
                throw RemoteModelStore.StoreError.fileSizeMismatch(
                    fileName: file.name,
                    expected: file.size,
                    actual: size
                )
            }
            let handle = try FileHandle(forReadingFrom: source)
            defer { try? handle.close() }
            var hasher = SHA256()
            while let data = try handle.read(upToCount: 1_048_576), !data.isEmpty {
                hasher.update(data: data)
            }
            let digest = hasher.finalize().map { String(format: "%02x", $0) }.joined()
            guard digest == file.sha256 else {
                throw RemoteModelStore.StoreError.fileHashMismatch(fileName: file.name)
            }
        }.value
    }

    static func extractCandidate(
        source: URL,
        descriptor: RemoteModelTransferDescriptor
    ) async throws -> URL {
        try await Task.detached(priority: .utility) {
            let candidate = source.deletingLastPathComponent()
                .appendingPathComponent("candidate-\(UUID().uuidString)")
            guard FileManager.default.createFile(atPath: candidate.path, contents: nil) else {
                throw CocoaError(.fileWriteUnknown)
            }
            let input = try FileHandle(forReadingFrom: source)
            let output = try FileHandle(forWritingTo: candidate)
            do {
                try input.seek(toOffset: UInt64(descriptor.offset))
                var remaining = descriptor.size
                while remaining > 0 {
                    let count = Int(min(remaining, 1_048_576))
                    guard let data = try input.read(upToCount: count), !data.isEmpty else {
                        throw CocoaError(.fileReadCorruptFile)
                    }
                    try output.write(contentsOf: data)
                    remaining -= Int64(data.count)
                }
                try output.synchronize()
                try input.close()
                try output.close()
                return candidate
            } catch {
                try? input.close()
                try? output.close()
                try? FileManager.default.removeItem(at: candidate)
                throw error
            }
        }.value
    }

    static func retryDelay(from value: String?, now: Date = Date()) -> Int? {
        guard let value else { return nil }
        let trimmedValue = value.trimmingCharacters(in: .whitespacesAndNewlines)
        if let seconds = Int(trimmedValue), seconds >= 0 {
            return min(seconds, 60)
        }
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.timeZone = TimeZone(secondsFromGMT: 0)
        formatter.dateFormat = "EEE',' dd MMM yyyy HH':'mm':'ss z"
        guard let date = formatter.date(from: trimmedValue) else { return nil }
        return min(60, max(0, Int(ceil(date.timeIntervalSince(now)))))
    }

    /// Additional free bytes required at bootstrap. Verified chunks already
    /// occupy disk, but the remaining transfer and one complete assembly coexist
    /// until the atomic install, followed by a fixed safety margin.
    static func requiredCapacity(installedSize: Int64, verifiedBytes: Int64) -> Int64? {
        let remaining = max(0, installedSize - min(max(0, verifiedBytes), installedSize))
        let safetyMargin: Int64 = 64 * 1024 * 1024
        let (downloadAndAssembly, firstOverflow) = remaining.addingReportingOverflow(installedSize)
        let (required, secondOverflow) = downloadAndAssembly.addingReportingOverflow(safetyMargin)
        return firstOverflow || secondOverflow ? nil : required
    }

    static func defaultRootDirectory() -> URL {
        let base = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first
            ?? FileManager.default.temporaryDirectory
        return base.appendingPathComponent("RemoteModels", isDirectory: true)
    }

    static func availableCapacity(at url: URL) -> Int64? {
        let values = try? url.resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey])
        return values?.volumeAvailableCapacityForImportantUsage
    }
}
