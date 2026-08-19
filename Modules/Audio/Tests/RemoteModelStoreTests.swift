import CryptoKit
import Foundation
import Testing
@testable import Audio

@Suite("Remote model store")
struct RemoteModelStoreTests {
    @Test("A verified chunk is discovered and reused after a store restart")
    func completedChunkSurvivesRestart() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let first = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)

        let candidate = try fixture.write(Data("abc".utf8), named: "first-candidate")
        try await first.commitChunk(fileName: "model.onnx", index: 0, from: candidate)

        let relaunched = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)
        let state = try await relaunched.scan()

        #expect(state.completedChunks == [.init(fileName: "model.onnx", index: 0)])
        #expect(state.verifiedBytes == 3)
        #expect(!state.isReady)
    }

    @Test("Chunk size and SHA-256 are checked before completion is persisted")
    func invalidChunkIsNotPersisted() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let store = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)
        let wrongSize = try fixture.write(Data("ab".utf8), named: "wrong-size")
        let wrongHash = try fixture.write(Data("abd".utf8), named: "wrong-hash")

        await #expect(throws: RemoteModelStore.StoreError.self) {
            try await store.commitChunk(fileName: "model.onnx", index: 0, from: wrongSize)
        }
        await #expect(throws: RemoteModelStore.StoreError.self) {
            try await store.commitChunk(fileName: "model.onnx", index: 0, from: wrongHash)
        }

        let state = try await store.scan()
        #expect(state.completedChunks.isEmpty)
        #expect(!state.isReady)
        #expect(!FileManager.default.fileExists(atPath: store.installedMarkerURL.path))
    }

    @Test("All chunks assemble into verified files and publish one atomic installed marker")
    func completeInstallIsAtomicAndReusable() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let store = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)

        try await fixture.commitAllChunks(to: store)
        let installed = try #require(try await store.installIfComplete())

        #expect(try Data(contentsOf: installed.appendingPathComponent("model.onnx")) == Data("abcdef".utf8))
        #expect(try Data(contentsOf: installed.appendingPathComponent("tokens.txt")) == Data("xy".utf8))
        #expect(FileManager.default.fileExists(atPath: store.installedMarkerURL.path))

        let relaunched = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)
        let state = try await relaunched.scan()
        #expect(state.isReady)
        #expect(state.verifiedBytes == fixture.manifest.installedSize)
        #expect(state.installedDirectory == installed)
    }

    @Test("A full-file digest mismatch never publishes ready state")
    func fullFileHashMismatchIsNotReady() async throws {
        let fixture = try Fixture(fullModelDigest: Self.digest(Data("not-the-model".utf8)))
        defer { fixture.remove() }
        let store = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)

        try await fixture.commitAllChunks(to: store)
        await #expect(throws: RemoteModelStore.StoreError.self) {
            _ = try await store.installIfComplete()
        }

        let state = try await store.scan()
        #expect(!state.isReady)
        #expect(!FileManager.default.fileExists(atPath: store.installedMarkerURL.path))
    }

    @Test("Downloaded model roots and installed directories are excluded from backup")
    func excludesModelFromBackup() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let store = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)

        _ = try await store.scan()
        #expect(try fixture.root.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true)

        try await fixture.commitAllChunks(to: store)
        let installed = try #require(try await store.installIfComplete())
        #expect(try installed.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true)
    }

    @Test("A file ETag survives relaunch and resetting that file removes all of its resume state")
    func etagAndChunksResetTogether() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let first = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)
        let candidate = try fixture.write(Data("abc".utf8), named: "etag-candidate")

        try await first.commitChunk(fileName: "model.onnx", index: 0, from: candidate)
        try await first.recordETag("\"fixture-v1\"", for: "model.onnx")

        let relaunched = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)
        #expect(try await relaunched.recordedETag(for: "model.onnx") == "\"fixture-v1\"")
        #expect(try await relaunched.scan().verifiedBytes == 3)

        try await relaunched.resetFile("model.onnx")

        #expect(try await relaunched.recordedETag(for: "model.onnx") == nil)
        #expect(try await relaunched.scan().completedChunks.isEmpty)
    }

    private static func digest(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    private struct Fixture {
        let root: URL
        let manifest: RemoteModelManifest
        let chunks: [ChunkFixture]

        init(fullModelDigest: String? = nil) throws {
            root = FileManager.default.temporaryDirectory
                .appendingPathComponent("remote-model-store-\(UUID().uuidString)", isDirectory: true)

            let first = Data("abc".utf8)
            let second = Data("def".utf8)
            let tokens = Data("xy".utf8)
            let model = first + second
            chunks = [
                .init(fileName: "model.onnx", index: 0, data: first),
                .init(fileName: "model.onnx", index: 1, data: second),
                .init(fileName: "tokens.txt", index: 0, data: tokens),
            ]
            let baseURL = try #require(URL(string: "https://models.example.test/fixture/"))
            manifest = try RemoteModelManifest(
                schemaVersion: 1,
                release: "fixture-v1",
                engine: "melo",
                locale: "en",
                baseURL: baseURL,
                files: [
                    .init(
                        name: "model.onnx",
                        object: "model.onnx",
                        size: Int64(model.count),
                        sha256: fullModelDigest ?? Self.digest(model),
                        chunks: [
                            .init(offset: 0, size: Int64(first.count), sha256: Self.digest(first)),
                            .init(offset: Int64(first.count), size: Int64(second.count), sha256: Self.digest(second)),
                        ]
                    ),
                    .init(
                        name: "tokens.txt",
                        object: "tokens.txt",
                        size: Int64(tokens.count),
                        sha256: Self.digest(tokens),
                        chunks: [.init(offset: 0, size: Int64(tokens.count), sha256: Self.digest(tokens))]
                    ),
                ],
                installedSize: Int64(model.count + tokens.count)
            ).validated()
        }

        func write(_ data: Data, named name: String) throws -> URL {
            try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
            let url = root.appendingPathComponent(name)
            try data.write(to: url)
            return url
        }

        func commitAllChunks(to store: RemoteModelStore) async throws {
            for chunk in chunks {
                let candidate = try write(chunk.data, named: "candidate-\(chunk.fileName)-\(chunk.index)")
                try await store.commitChunk(fileName: chunk.fileName, index: chunk.index, from: candidate)
            }
        }

        func remove() {
            try? FileManager.default.removeItem(at: root)
        }

        private static func digest(_ data: Data) -> String {
            RemoteModelStoreTests.digest(data)
        }
    }
}

private struct ChunkFixture {
    let fileName: String
    let index: Int
    let data: Data
}
