import Foundation
import Testing
@testable import Audio

@Suite("Bundled narration model manager")
@MainActor
struct BundledNarrationModelManagerTests {
    @Test("Complete Melo directory is immediately ready")
    func completeDirectoryIsReady() throws {
        let directory = try makeDirectory(files: ["model.onnx", "lexicon.txt", "tokens.txt"])
        defer { try? FileManager.default.removeItem(at: directory) }

        let manager = BundledNarrationModelManager(directory: directory)

        #expect(manager.state.phase == .ready)
        #expect(manager.readyDirectory == directory)
    }

    @Test("Incomplete Melo directory fails closed")
    func incompleteDirectoryFailsClosed() throws {
        let directory = try makeDirectory(files: ["model.onnx", "tokens.txt"])
        defer { try? FileManager.default.removeItem(at: directory) }

        let manager = BundledNarrationModelManager(directory: directory)

        #expect(manager.state.phase == .failed(.manifest))
        #expect(manager.readyDirectory == nil)
    }

    private func makeDirectory(files: [String]) throws -> URL {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        for file in files {
            #expect(FileManager.default.createFile(
                atPath: directory.appendingPathComponent(file).path,
                contents: Data([0x1])
            ))
        }
        return directory
    }
}
