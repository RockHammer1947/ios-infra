import CryptoKit
import Foundation

/// Content-addressed storage shared by trial downloads and full editions.
/// Each file is published atomically only after all bounded resume chunks pass.
public actor RecordedNarrationAssetCache {
    private let root: URL
    private let bundledAssets: [String: URL]
    private var stores: [String: RemoteModelStore] = [:]

    public init(root: URL) throws {
        try self.init(root: root, bundledAssets: [:])
    }

    init(root: URL, bundledAssets: [String: URL]) throws {
        guard root.isFileURL else { throw NarrationAssetError.unsafePath }
        self.root = root.standardizedFileURL
        self.bundledAssets = bundledAssets
    }

    public func store(for file: NarrationAssetFile, baseURL: URL) throws -> RemoteModelStore {
        let manifest = try file.transferManifest(baseURL: baseURL)
        if let store = stores[file.sha256] { return store }
        let store = try RemoteModelStore(root: root, manifest: manifest)
        stores[file.sha256] = store
        return store
    }

    public func readyURL(for file: NarrationAssetFile, baseURL: URL) async throws -> URL? {
        try file.validate()
        if let bundled = bundledAssets[file.sha256], bundled.isFileURL,
           let values = try? bundled.resourceValues(forKeys: [.isRegularFileKey, .fileSizeKey]),
           values.isRegularFile == true, values.fileSize.map(Int64.init) == file.bytes,
           (try? digest(at: bundled)) == file.sha256 {
            return bundled
        }
        let store = try store(for: file, baseURL: baseURL)
        do {
            guard let directory = try await store.scan().installedDirectory else { return nil }
            let url = directory.appendingPathComponent("asset")
            // The generic transfer store checks marker/size on reopen. Audio needs
            // a digest check too, so same-size corruption cannot reach playback.
            guard try digest(at: url) == file.sha256 else {
                try FileManager.default.removeItem(at: directory)
                return nil
            }
            return url
        } catch let error as CocoaError where error.code == .fileNoSuchFile || error.code == .fileReadNoSuchFile {
            // While scan() is suspended, another reader can evict the same corrupt
            // asset. A disappeared file is not ready; propagate other I/O failures.
            return nil
        }
    }

    public func installedHashes(in files: [NarrationAssetFile], baseURL: URL) async throws -> Set<String> {
        var result = Set<String>()
        for file in files where !result.contains(file.sha256) {
            if try await readyURL(for: file, baseURL: baseURL) != nil { result.insert(file.sha256) }
        }
        return result
    }

    public func remove(_ file: NarrationAssetFile) throws {
        try file.validate()
        for suffix in ["", ".partial", ".installing"] {
            let directory = root.appendingPathComponent("asset-\(file.sha256)\(suffix)", isDirectory: true)
            if FileManager.default.fileExists(atPath: directory.path) {
                try FileManager.default.removeItem(at: directory)
            }
        }
        stores[file.sha256] = nil
    }

    private func digest(at url: URL) throws -> String {
        let input = try FileHandle(forReadingFrom: url)
        defer { try? input.close() }
        var hash = SHA256()
        while let data = try input.read(upToCount: 1_048_576), !data.isEmpty { hash.update(data: data) }
        return hash.finalize().map { String(format: "%02x", $0) }.joined()
    }
}
