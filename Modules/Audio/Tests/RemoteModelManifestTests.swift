import Foundation
import Testing
@testable import Audio

@Suite("Remote model manifest")
struct RemoteModelManifestTests {
    @Test("The production manifest is valid and pins every resumable chunk")
    func productionManifest() throws {
        let repositoryRoot = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
        let url = repositoryRoot.appendingPathComponent("RemoteModels/melo-en-fp32-v1.json")
        let manifest = try RemoteModelManifest.decode(Data(contentsOf: url)).validated()

        #expect(manifest.release == "melo-en-fp32-v1")
        #expect(manifest.files.flatMap(\.chunks).count == 23)
        #expect(manifest.installedSize == 175_420_465)
    }

    @Test("A valid manifest decodes and validates its aggregate size")
    func validManifest() throws {
        let manifest = try RemoteModelManifest.decode(Data(Self.validJSON.utf8))

        #expect(manifest.schemaVersion == 1)
        #expect(manifest.release == "melo-en-fp32-v1")
        #expect(manifest.files.count == 3)
        #expect(manifest.files[0].chunks.count == 1)
        #expect(manifest.installedSize == 175_420_465)
        #expect(try manifest.validated().release == manifest.release)
    }

    @Test("Manifest rejects a chunk gap")
    func rejectsChunkGap() throws {
        let data = Data(Self.validJSON.replacingOccurrences(
            of: "\"offset\": 0, \"size\": 170604201",
            with: "\"offset\": 1, \"size\": 170604201"
        ).utf8)

        #expect(throws: RemoteModelManifest.ValidationError.self) {
            try RemoteModelManifest.decode(data).validated()
        }
    }

    @Test("Manifest rejects an unsafe object path")
    func rejectsUnsafeObjectPath() throws {
        let data = Data(Self.validJSON.replacingOccurrences(
            of: "5f72fbbc4105b008d-model.onnx",
            with: "../model.onnx"
        ).utf8)
        let manifest = try RemoteModelManifest.decode(data)

        #expect(throws: RemoteModelManifest.ValidationError.self) {
            try manifest.validated()
        }
    }

    @Test("Manifest rejects an invalid digest and mismatched total")
    func rejectsInvalidIntegrityMetadata() throws {
        let invalidDigest = Data(Self.validJSON.replacingOccurrences(
            of: "5f72fbbc4105b008de8141049c0535b7a99a527ddb80fcbc0c0ac8a046997544",
            with: "not-a-sha"
        ).utf8)
        #expect(throws: RemoteModelManifest.ValidationError.self) {
            try RemoteModelManifest.decode(invalidDigest).validated()
        }

        let invalidTotal = Data(Self.validJSON.replacingOccurrences(
            of: "\"installedSize\": 175420465",
            with: "\"installedSize\": 1"
        ).utf8)
        #expect(throws: RemoteModelManifest.ValidationError.self) {
            try RemoteModelManifest.decode(invalidTotal).validated()
        }
    }

    private static let validJSON = #"""
    {
      "schemaVersion": 1,
      "release": "melo-en-fp32-v1",
      "engine": "melo",
      "locale": "en",
      "baseURL": "https://models.rockhammerlabs.com/tts/melo-en/fp32-v1/",
      "files": [
        {
          "name": "model.onnx",
          "object": "5f72fbbc4105b008d-model.onnx",
          "size": 170604201,
          "sha256": "5f72fbbc4105b008de8141049c0535b7a99a527ddb80fcbc0c0ac8a046997544",
          "chunks": [
            {"offset": 0, "size": 170604201, "sha256": "5f72fbbc4105b008de8141049c0535b7a99a527ddb80fcbc0c0ac8a046997544"}
          ]
        },
        {
          "name": "lexicon.txt",
          "object": "d9180223df27dc6a-lexicon.txt",
          "size": 4814824,
          "sha256": "d9180223df27dc6addafbcc2a4236388ebd170d22df89ac7008a24448d37906b",
          "chunks": [
            {"offset": 0, "size": 4814824, "sha256": "d9180223df27dc6addafbcc2a4236388ebd170d22df89ac7008a24448d37906b"}
          ]
        },
        {
          "name": "tokens.txt",
          "object": "96026b19956133d2-tokens.txt",
          "size": 1440,
          "sha256": "96026b19956133d23b7048c0e75466d061f31dea4e848315689259876b531376",
          "chunks": [
            {"offset": 0, "size": 1440, "sha256": "96026b19956133d23b7048c0e75466d061f31dea4e848315689259876b531376"}
          ]
        }
      ],
      "installedSize": 175420465
    }
    """#
}
