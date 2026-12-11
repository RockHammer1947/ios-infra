import CryptoKit
import Foundation

public struct RemoteModelChunkID: Hashable, Sendable {
    public let fileName: String
    public let index: Int

    public init(fileName: String, index: Int) {
        self.fileName = fileName
        self.index = index
    }
}

public struct RemoteModelStoreState: Equatable, Sendable {
    public let completedChunks: Set<RemoteModelChunkID>
    public let verifiedBytes: Int64
    public let isReady: Bool
    public let installedDirectory: URL?

    public init(
        completedChunks: Set<RemoteModelChunkID>,
        verifiedBytes: Int64,
        isReady: Bool,
        installedDirectory: URL?
    ) {
        self.completedChunks = completedChunks
        self.verifiedBytes = verifiedBytes
        self.isReady = isReady
        self.installedDirectory = installedDirectory
    }
}

/// Durable, integrity-checked storage for one immutable remote model release.
///
/// Verified chunks are the persisted resume state. A model becomes visible to
/// consumers only after every assembled file passes its full size and SHA-256
/// checks and the staging directory is atomically renamed into place.
public actor RemoteModelStore {
    public enum StoreError: Error, Equatable, Sendable {
        case invalidRelease(String)
        case unknownFile(String)
        case invalidChunkIndex(fileName: String, index: Int)
        case chunkSizeMismatch(fileName: String, index: Int, expected: Int64, actual: Int64)
        case chunkHashMismatch(fileName: String, index: Int)
        case fileSizeMismatch(fileName: String, expected: Int64, actual: Int64)
        case fileHashMismatch(fileName: String)
    }

    public nonisolated let installedMarkerURL: URL

    private let root: URL
    private let manifest: RemoteModelManifest
    private let partialDirectory: URL
    private let installingDirectory: URL
    private let installedDirectory: URL

    public init(root: URL, manifest: RemoteModelManifest) throws {
        self.manifest = try manifest.validated()
        guard Self.isSafeRelease(manifest.release) else {
            throw StoreError.invalidRelease(manifest.release)
        }
        self.root = root
        partialDirectory = root.appendingPathComponent("\(manifest.release).partial", isDirectory: true)
        installingDirectory = root.appendingPathComponent("\(manifest.release).installing", isDirectory: true)
        installedDirectory = root.appendingPathComponent(manifest.release, isDirectory: true)
        installedMarkerURL = installedDirectory.appendingPathComponent("installed.json", isDirectory: false)
    }

    /// Recognizes an existing installation without preparing a transfer.
    func existingInstallation() throws -> URL? {
        try hasValidInstalledMarker() ? installedDirectory : nil
    }

    /// Reconstructs durable state from verified files, so no in-memory download
    /// progress is required after the app process is killed.
    public func scan() throws -> RemoteModelStoreState {
        try prepareDirectory(root)
        if try hasValidInstalledMarker() {
            return RemoteModelStoreState(
                completedChunks: allChunkIDs,
                verifiedBytes: manifest.installedSize,
                isReady: true,
                installedDirectory: installedDirectory
            )
        }

        try prepareDirectory(partialDirectory)
        var completed = Set<RemoteModelChunkID>()
        var verifiedBytes: Int64 = 0
        for (fileIndex, file) in manifest.files.enumerated() {
            for (chunkIndex, chunk) in file.chunks.enumerated() {
                let url = chunkURL(fileIndex: fileIndex, chunkIndex: chunkIndex)
                guard FileManager.default.fileExists(atPath: url.path) else { continue }
                guard try fileSize(at: url) == chunk.size,
                      try sha256(at: url) == chunk.sha256
                else {
                    try? FileManager.default.removeItem(at: url)
                    continue
                }
                completed.insert(RemoteModelChunkID(fileName: file.name, index: chunkIndex))
                verifiedBytes += chunk.size
            }
        }
        return RemoteModelStoreState(
            completedChunks: completed,
            verifiedBytes: verifiedBytes,
            isReady: false,
            installedDirectory: nil
        )
    }

    /// Validates a completed chunk before publishing it as reusable resume state.
    public func commitChunk(fileName: String, index: Int, from candidateURL: URL) throws {
        let (fileIndex, file) = try manifestFile(named: fileName)
        guard file.chunks.indices.contains(index) else {
            throw StoreError.invalidChunkIndex(fileName: fileName, index: index)
        }
        let chunk = file.chunks[index]
        let actualSize = try fileSize(at: candidateURL)
        guard actualSize == chunk.size else {
            throw StoreError.chunkSizeMismatch(
                fileName: fileName,
                index: index,
                expected: chunk.size,
                actual: actualSize
            )
        }
        guard try sha256(at: candidateURL) == chunk.sha256 else {
            throw StoreError.chunkHashMismatch(fileName: fileName, index: index)
        }

        try prepareDirectory(root)
        try prepareDirectory(partialDirectory)
        let destination = chunkURL(fileIndex: fileIndex, chunkIndex: index)
        let incoming = partialDirectory.appendingPathComponent("incoming-\(UUID().uuidString)")
        do {
            try FileManager.default.copyItem(at: candidateURL, to: incoming)
            if FileManager.default.fileExists(atPath: destination.path) {
                try FileManager.default.removeItem(at: destination)
            }
            try FileManager.default.moveItem(at: incoming, to: destination)
        } catch {
            try? FileManager.default.removeItem(at: incoming)
            throw error
        }
    }

    /// The first strong ETag returned for a file is part of its durable resume
    /// state. Every later Range response for that file must match it.
    public func recordETag(_ etag: String, for fileName: String) throws {
        let (fileIndex, _) = try manifestFile(named: fileName)
        let etag = etag.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !etag.isEmpty else { return }
        try prepareDirectory(root)
        try prepareDirectory(partialDirectory)
        try etag.write(
            to: etagURL(fileIndex: fileIndex),
            atomically: true,
            encoding: .utf8
        )
    }

    public func recordedETag(for fileName: String) throws -> String? {
        let (fileIndex, _) = try manifestFile(named: fileName)
        let url = etagURL(fileIndex: fileIndex)
        guard let data = try? Data(contentsOf: url) else { return nil }
        let value = String(decoding: data, as: UTF8.self)
            .trimmingCharacters(in: .whitespacesAndNewlines)
        return value.isEmpty ? nil : value
    }

    /// Clears all persisted resume state for one file. This is deliberately
    /// file-wide: after an ETag or Content-Range mismatch no verified chunk
    /// from the previous object may be combined with the new response.
    public func resetFile(_ fileName: String) throws {
        let (fileIndex, file) = try manifestFile(named: fileName)
        for chunkIndex in file.chunks.indices {
            try? FileManager.default.removeItem(
                at: chunkURL(fileIndex: fileIndex, chunkIndex: chunkIndex)
            )
        }
        try? FileManager.default.removeItem(at: etagURL(fileIndex: fileIndex))
    }

    /// Assembles and validates every file, then atomically publishes the release.
    /// Returns `nil` while one or more chunks are still missing or invalid.
    public func installIfComplete() throws -> URL? {
        if try hasValidInstalledMarker() { return installedDirectory }
        let state = try scan()
        guard state.completedChunks == allChunkIDs else { return nil }

        try prepareInstallingDirectory()
        do {
            try assembleFiles()
            try publishInstallation()
            return installedDirectory
        } catch {
            try? FileManager.default.removeItem(at: installingDirectory)
            throw error
        }
    }

    private func prepareInstallingDirectory() throws {
        if FileManager.default.fileExists(atPath: installingDirectory.path) {
            try FileManager.default.removeItem(at: installingDirectory)
        }
        try prepareDirectory(installingDirectory)
    }

    private func assembleFiles() throws {
        for (fileIndex, file) in manifest.files.enumerated() {
            try assembleFile(file, fileIndex: fileIndex)
        }
    }

    private func assembleFile(_ file: RemoteModelManifest.File, fileIndex: Int) throws {
        let outputURL = installingDirectory.appendingPathComponent(file.name, isDirectory: false)
        try FileManager.default.createDirectory(
            at: outputURL.deletingLastPathComponent(),
            withIntermediateDirectories: true
        )
        guard FileManager.default.createFile(atPath: outputURL.path, contents: nil) else {
            throw CocoaError(.fileWriteUnknown)
        }
        try writeChunks(of: file, fileIndex: fileIndex, to: outputURL)

        let actualSize = try fileSize(at: outputURL)
        guard actualSize == file.size else {
            throw StoreError.fileSizeMismatch(
                fileName: file.name,
                expected: file.size,
                actual: actualSize
            )
        }
        guard try sha256(at: outputURL) == file.sha256 else {
            throw StoreError.fileHashMismatch(fileName: file.name)
        }
    }

    private func writeChunks(
        of file: RemoteModelManifest.File,
        fileIndex: Int,
        to outputURL: URL
    ) throws {
        let output = try FileHandle(forWritingTo: outputURL)
        do {
            for chunkIndex in file.chunks.indices {
                try appendFile(
                    at: chunkURL(fileIndex: fileIndex, chunkIndex: chunkIndex),
                    to: output
                )
            }
            try output.synchronize()
            try output.close()
        } catch {
            try? output.close()
            throw error
        }
    }

    private func publishInstallation() throws {
        try writeInstalledMarker(
            to: installingDirectory.appendingPathComponent("installed.json", isDirectory: false)
        )
        try excludeFromBackup(installingDirectory)
        if FileManager.default.fileExists(atPath: installedDirectory.path) {
            try FileManager.default.removeItem(at: installedDirectory)
        }
        try FileManager.default.moveItem(at: installingDirectory, to: installedDirectory)
        try excludeFromBackup(installedDirectory)
        try? FileManager.default.removeItem(at: partialDirectory)
    }

    private var allChunkIDs: Set<RemoteModelChunkID> {
        Set(manifest.files.flatMap { file in
            file.chunks.indices.map { RemoteModelChunkID(fileName: file.name, index: $0) }
        })
    }

    private func manifestFile(named name: String) throws -> (index: Int, file: RemoteModelManifest.File) {
        guard let index = manifest.files.firstIndex(where: { $0.name == name }) else {
            throw StoreError.unknownFile(name)
        }
        return (index, manifest.files[index])
    }

    private func chunkURL(fileIndex: Int, chunkIndex: Int) -> URL {
        partialDirectory.appendingPathComponent("chunk-\(fileIndex)-\(chunkIndex)", isDirectory: false)
    }

    private func etagURL(fileIndex: Int) -> URL {
        partialDirectory.appendingPathComponent("etag-\(fileIndex).txt", isDirectory: false)
    }

    private func hasValidInstalledMarker() throws -> Bool {
        guard FileManager.default.fileExists(atPath: installedMarkerURL.path),
              let data = try? Data(contentsOf: installedMarkerURL),
              let marker = try? JSONDecoder().decode(InstalledMarker.self, from: data),
              marker == InstalledMarker(manifest: manifest)
        else { return false }

        for file in manifest.files {
            let url = installedDirectory.appendingPathComponent(file.name, isDirectory: false)
            guard FileManager.default.fileExists(atPath: url.path),
                  try fileSize(at: url) == file.size
            else { return false }
        }
        try excludeFromBackup(root)
        try excludeFromBackup(installedDirectory)
        return true
    }

    private func prepareDirectory(_ url: URL) throws {
        try FileManager.default.createDirectory(at: url, withIntermediateDirectories: true)
        try excludeFromBackup(url)
    }

    private func excludeFromBackup(_ url: URL) throws {
        var url = url
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try url.setResourceValues(values)
    }

    private func fileSize(at url: URL) throws -> Int64 {
        let attributes = try FileManager.default.attributesOfItem(atPath: url.path)
        return (attributes[.size] as? NSNumber)?.int64Value ?? -1
    }

    private func sha256(at url: URL) throws -> String {
        let handle = try FileHandle(forReadingFrom: url)
        defer { try? handle.close() }
        var hasher = SHA256()
        while let data = try handle.read(upToCount: 1_048_576), !data.isEmpty {
            hasher.update(data: data)
        }
        return hasher.finalize().map { String(format: "%02x", $0) }.joined()
    }

    private func appendFile(at url: URL, to output: FileHandle) throws {
        let input = try FileHandle(forReadingFrom: url)
        defer { try? input.close() }
        while let data = try input.read(upToCount: 1_048_576), !data.isEmpty {
            try output.write(contentsOf: data)
        }
    }

    private func writeInstalledMarker(to url: URL) throws {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        try encoder.encode(InstalledMarker(manifest: manifest)).write(to: url, options: .atomic)
    }

    private static func isSafeRelease(_ release: String) -> Bool {
        guard !release.isEmpty, release != ".", release != ".." else { return false }
        let allowed = CharacterSet.alphanumerics.union(CharacterSet(charactersIn: "-_."))
        return release.unicodeScalars.allSatisfy(allowed.contains)
    }

    private struct InstalledMarkerFile: Codable, Equatable, Sendable {
        let name: String
        let size: Int64
        let sha256: String
    }

    private struct InstalledMarker: Codable, Equatable, Sendable {
        let schemaVersion: Int
        let release: String
        let engine: String
        let locale: String
        let installedSize: Int64
        let files: [InstalledMarkerFile]

        init(manifest: RemoteModelManifest) {
            schemaVersion = manifest.schemaVersion
            release = manifest.release
            engine = manifest.engine
            locale = manifest.locale
            installedSize = manifest.installedSize
            files = manifest.files.map {
                InstalledMarkerFile(name: $0.name, size: $0.size, sha256: $0.sha256)
            }
        }
    }
}
