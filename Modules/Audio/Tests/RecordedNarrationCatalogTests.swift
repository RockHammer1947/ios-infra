import Foundation
import Testing
@testable import Audio

@Suite("Bundled narration release gate")
struct RecordedNarrationCatalogTests {
    @Test("Draft or incomplete catalogs cannot enable prerecorded editions")
    func releaseGate() throws {
        let complete = manifest(chapters: 1...81)
        let draft = try envelope(complete, status: "diagnostic-only")
        #expect(throws: NarrationAssetError.invalidManifest) {
            try RecordedNarrationCatalog.approvedManifest(from: draft)
        }
        let waitingForReadback = try envelope(complete, status: "pending-r2-readback")
        #expect(throws: NarrationAssetError.invalidManifest) {
            try RecordedNarrationCatalog.approvedManifest(from: waitingForReadback)
        }
        let partial = try envelope(manifest(chapters: 1...1), status: "approved-for-release")
        #expect(throws: NarrationAssetError.missingReading) {
            try RecordedNarrationCatalog.approvedManifest(from: partial)
        }
        let approved = try envelope(complete, status: "approved-for-release")
        #expect(try RecordedNarrationCatalog.approvedManifest(from: approved) == complete)
    }

    private func envelope(_ manifest: RecordedNarrationManifest, status: String) throws -> Data {
        struct Envelope: Encodable {
            let publicationStatus: String
            let manifest: RecordedNarrationManifest
        }
        return try JSONEncoder().encode(Envelope(publicationStatus: status, manifest: manifest))
    }

    private func manifest(chapters: ClosedRange<Int>) -> RecordedNarrationManifest {
        let hash = String(repeating: "a", count: 64)
        return RecordedNarrationManifest(schemaVersion: 1, contentVersion: "reviewed-v1", locale: "de-DE",
            voiceID: "narrator", voiceName: "Narrator", baseURL: URL(string: "https://example.com/audio/")!,
            assets: chapters.flatMap { chapter in
                [ReadingMode.original, .interpretation].map { mode in
                    ChapterNarrationAsset(chapter: chapter, mode: mode, duration: 1, scriptSHA256: hash,
                        audio: .init(path: "\(chapter)/\(mode.rawValue).m4a", bytes: 100, sha256: hash),
                        timeline: .init(path: "\(chapter)/\(mode.rawValue).json", bytes: 100, sha256: hash))
                }
            })
    }
}
