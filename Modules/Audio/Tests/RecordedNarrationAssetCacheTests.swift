import CryptoKit
import Foundation
import Testing
@testable import Audio

@Suite("Recorded narration asset cache")
struct RecordedNarrationAssetCacheTests {
    @Test("A bundled QA asset must match the catalog and does not write to the download cache")
    func localAssetMustMatchCatalog() async throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: root) }
        let data = Data("narration".utf8)
        let hash = SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
        let file = NarrationAssetFile(path: "test/audio.m4a", bytes: Int64(data.count), sha256: hash,
            chunks: [.init(offset: 0, size: Int64(data.count), sha256: hash)])
        let baseURL = try #require(URL(string: "https://example.com/narration/"))
        let bundleFile = root.appendingPathComponent("audio.m4a")
        let cacheRoot = root.appendingPathComponent("cache")
        try Data(repeating: 0, count: data.count).write(to: bundleFile)
        let cache = try RecordedNarrationAssetCache(root: cacheRoot, bundledAssets: [hash: bundleFile])
        #expect(try await cache.readyURL(for: file, baseURL: baseURL) == nil)
        try data.write(to: bundleFile)
        #expect(try await cache.readyURL(for: file, baseURL: baseURL) == bundleFile)
        try await cache.remove(file)
        #expect(try Data(contentsOf: bundleFile) == data)
        let installed = cacheRoot.appendingPathComponent("asset-\(hash)")
        #expect(!FileManager.default.fileExists(atPath: installed.path))
    }

    @Test("A new cache instance recovers verified chunks and publishes only the complete file")
    func recoversChunks() async throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: root) }
        let data = Data("narration".utf8)
        func sha(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
        let a = data.prefix(4), b = data.suffix(data.count - 4)
        let file = NarrationAssetFile(path: "test/audio.m4a", bytes: Int64(data.count), sha256: sha(data), chunks: [
            .init(offset: 0, size: Int64(a.count), sha256: sha(Data(a))),
            .init(offset: Int64(a.count), size: Int64(b.count), sha256: sha(Data(b))),
        ])
        let baseURL = URL(string: "https://example.com/narration/")!
        let first = try RecordedNarrationAssetCache(root: root)
        let store = try await first.store(for: file, baseURL: baseURL)
        let temporaryChunk = root.appendingPathComponent("incoming")
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        try Data(a).write(to: temporaryChunk)
        try await store.commitChunk(fileName: "asset", index: 0, from: temporaryChunk)

        let restored = try RecordedNarrationAssetCache(root: root)
        let restoredStore = try await restored.store(for: file, baseURL: baseURL)
        #expect(try await restoredStore.scan().verifiedBytes == 4)
        #expect(try await restored.readyURL(for: file, baseURL: baseURL) == nil)
        try Data(b).write(to: temporaryChunk)
        try await restoredStore.commitChunk(fileName: "asset", index: 1, from: temporaryChunk)
        #expect(try await restoredStore.installIfComplete() != nil)
        let ready = try #require(await restored.readyURL(for: file, baseURL: baseURL))
        #expect(try Data(contentsOf: ready) == data)

        // A same-size corrupted payload must not be offered for playback.
        try Data(repeating: 0, count: data.count).write(to: ready)
        let reopened = try RecordedNarrationAssetCache(root: root)
        #expect(try await reopened.readyURL(for: file, baseURL: baseURL) == nil)
    }

    @Test("Concurrent lookups can all treat an evicted corrupt file as a cache miss")
    func concurrentCorruptLookups() async throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: root) }
        let data = Data("narration".utf8)
        let hash = SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
        let file = NarrationAssetFile(path: "test/audio.m4a", bytes: Int64(data.count), sha256: hash,
            chunks: [.init(offset: 0, size: Int64(data.count), sha256: hash)])
        let baseURL = try #require(URL(string: "https://example.com/narration/"))
        let cache = try RecordedNarrationAssetCache(root: root)
        let store = try await cache.store(for: file, baseURL: baseURL)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        let chunk = root.appendingPathComponent("incoming")
        try data.write(to: chunk)
        try await store.commitChunk(fileName: "asset", index: 0, from: chunk)
        let directory = try #require(await store.installIfComplete())
        let installed = directory.appendingPathComponent("asset")
        try Data(repeating: 0, count: data.count).write(to: installed)

        try await withThrowingTaskGroup(of: URL?.self) { group in
            for _ in 0..<48 {
                group.addTask { try await cache.readyURL(for: file, baseURL: baseURL) }
            }
            for try await url in group { #expect(url == nil) }
        }
        #expect(!FileManager.default.fileExists(atPath: installed.path))

        // The shared transfer store still accepts a verified replacement.
        try await store.commitChunk(fileName: "asset", index: 0, from: chunk)
        _ = try await store.installIfComplete()
        let repaired = try #require(await cache.readyURL(for: file, baseURL: baseURL))
        #expect(try Data(contentsOf: repaired) == data)
    }
}
