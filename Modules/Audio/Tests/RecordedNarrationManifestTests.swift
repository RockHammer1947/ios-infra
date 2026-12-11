import Foundation
import Testing
@testable import Audio

@Suite("Recorded narration contract")
struct RecordedNarrationManifestTests {
    let digest = String(repeating: "a", count: 64)

    @Test("Unsafe and encoded paths cannot escape the downloaded asset store")
    func paths() throws {
        for path in ["../secret", "/audio.m4a", "fr/%2e%2e/private", "de//audio.m4a", "https://evil.test/audio"] {
            #expect(throws: NarrationAssetError.unsafePath) {
                try NarrationAssetFile(path: path, bytes: 1, sha256: digest).validate()
            }
        }
        try NarrationAssetFile(path: "pt-BR/ch08-original/abc-audio.m4a", bytes: 64, sha256: digest).validate()
    }

    @Test("Progress follows word timing and keeps earlier words highlighted")
    func wordTiming() throws {
        let sheet = NarrationCueSheet(schemaVersion: 1, scriptSHA256: digest, duration: 4, segments: [
            NarrationSegmentCue(text: "L’eau nourrit.", start: 0, end: 4, words: [
                NarrationWordCue(utf16Offset: 0, utf16Length: 5, start: 0, end: 1),
                NarrationWordCue(utf16Offset: 6, utf16Length: 7, start: 2, end: 3),
            ]),
        ])
        try sheet.validate(scriptSHA256: digest, spokenSegments: ["L’eau nourrit."])
        try sheet.validate(scriptSHA256: digest, spokenSegments: ["L’eau", "nourrit."])
        #expect(sheet.segments[0].highlightedCharacterCount(at: 1.5) == 5)
        #expect(sheet.segments[0].highlightedCharacterCount(at: 3) == 13)
        #expect(sheet.segments[0].highlightedCharacterCount(at: 4) == 14)
        #expect(throws: NarrationAssetError.scriptMismatch) {
            try sheet.validate(scriptSHA256: digest, spokenSegments: ["A changed edition."])
        }
    }

    @Test("A free chapter grant cannot authorize another chapter")
    func freeGrant() throws {
        let file = NarrationAssetFile(path: "ch08/audio.m4a", bytes: 64, sha256: digest)
        let timing = NarrationAssetFile(path: "ch08/cues.json", bytes: 32, sha256: String(repeating: "b", count: 64))
        let manifest = RecordedNarrationManifest(
            schemaVersion: 1, contentVersion: "test-v1", locale: "pt-BR", voiceID: "selected",
            voiceName: "Narrator", baseURL: URL(string: "https://example.com/narration/")!,
            assets: [ChapterNarrationAsset(chapter: 8, mode: .original, duration: 10,
                scriptSHA256: digest, audio: file, timeline: timing)]
        )
        #expect(try manifest.filesToPrepare(chapters: [8], accessible: [8]).count == 2)
        #expect(throws: NarrationAssetError.chapterNotAccessible) {
            try manifest.filesToPrepare(chapters: [9], accessible: [8])
        }
        #expect(!manifest.hasCompleteBook)
    }

    @Test("Download planning reuses installed assets and refuses nonexistent chapters")
    func planning() throws {
        let audio = NarrationAssetFile(path: "ch08/audio.m4a", bytes: 64, sha256: digest)
        let cues = NarrationAssetFile(path: "ch08/cues.json", bytes: 32, sha256: String(repeating: "b", count: 64))
        let manifest = RecordedNarrationManifest(schemaVersion: 1, contentVersion: "v1", locale: "fr-FR",
            voiceID: "narrator", voiceName: "Narrator", baseURL: URL(string: "https://example.com/narration/")!,
            assets: [ChapterNarrationAsset(chapter: 8, mode: .original, duration: 10,
                scriptSHA256: digest, audio: audio, timeline: cues)])
        let plan = try manifest.downloadPlan(chapters: [8], accessible: [8], installedHashes: [digest])
        #expect(plan.additionalBytes == 32)
        #expect(plan.totalBytes == 96)
        #expect(plan.files == [cues])
        #expect(throws: NarrationAssetError.missingReading) {
            try manifest.downloadPlan(chapters: [9], accessible: [8, 9])
        }
    }

    @Test("Large assets require bounded contiguous verified resume chunks")
    func chunks() throws {
        let size: Int64 = 1_048_577
        #expect(throws: NarrationAssetError.invalidFile) {
            try NarrationAssetFile(path: "ch08/audio.m4a", bytes: size, sha256: digest).validate()
        }
        let file = NarrationAssetFile(path: "ch08/audio.m4a", bytes: size, sha256: digest, chunks: [
            .init(offset: 0, size: 1_048_576, sha256: digest),
            .init(offset: 1_048_576, size: 1, sha256: digest),
        ])
        let transfer = try file.transferManifest(baseURL: URL(string: "https://example.com/")!)
        #expect(transfer.files[0].chunks.count == 2)
        #expect(transfer.release == "asset-\(digest)")
        #expect(try transfer.remoteURL(for: transfer.files[0]).absoluteString == "https://example.com/ch08/audio.m4a")
    }

    @Test("Highlighting cannot move backwards in a surrogate pair or combining character")
    func graphemeBoundaries() {
        let cue = NarrationSegmentCue(text: "a😀e\u{301}b", start: 0, end: 6, words: [
            NarrationWordCue(utf16Offset: 0, utf16Length: 6, start: 0, end: 6),
        ])
        #expect(cue.highlightedCharacterCount(at: 1) == 1)
        #expect(cue.highlightedCharacterCount(at: 2) == 1)
        #expect(cue.highlightedCharacterCount(at: 3) == 2)
        #expect(cue.highlightedCharacterCount(at: 4) == 2)
        #expect(cue.highlightedCharacterCount(at: 5) == 3)
    }
}
