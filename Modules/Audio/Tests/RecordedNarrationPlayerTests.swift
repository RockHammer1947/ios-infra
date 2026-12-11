import Foundation
import AVFoundation
import CryptoKit
import Testing
@testable import Audio

@Suite("Recorded narration playback")
@MainActor
struct RecordedNarrationPlayerTests {
    let digest = String(repeating: "a", count: 64)

    func sheet() -> NarrationCueSheet {
        NarrationCueSheet(schemaVersion: 1, scriptSHA256: digest, duration: 5, segments: [
            .init(text: "Water.", start: 0, end: 2, words: [.init(utf16Offset: 0, utf16Length: 6, start: 0, end: 2)]),
            .init(text: "It flows.", start: 3, end: 5, words: [.init(utf16Offset: 0, utf16Length: 9, start: 3, end: 5)]),
        ])
    }

    @Test("The actual audio clock drives highlights, pauses and resumed playback")
    func playbackClock() throws {
        let device = FakeRecordedPlaybackDevice()
        let player = RecordedNarrationPlayer(deviceFactory: { _ in device })
        try player.play(fileURL: URL(filePath: "/tmp/narration-test.m4a"), cues: sheet(),
                        scriptSHA256: digest, spokenSegments: ["Water.", "It flows."])
        device.currentTime = 1
        player.refresh()
        #expect(player.snapshot?.highlightedCharacters == 3)
        player.pause()
        #expect(player.isPaused)
        #expect(player.snapshot?.elapsed == 1)
        try player.resume()
        #expect(player.isPlaying)
        device.currentTime = 3.5
        player.refresh()
        #expect(player.snapshot?.segmentIndex == 1)
        #expect(player.snapshot?.completedSegments == 1)
        #expect(player.snapshot?.highlightedCharacters == 2)
        player.stop()
        #expect(player.snapshot == nil)
        #expect(!device.isPlaying)
    }

    #if DEBUG
    @Test("QA seeks use the decoder clock in both directions without resuming")
    func pausedSeek() throws {
        let device = FakeRecordedPlaybackDevice()
        var activations = 0
        let player = RecordedNarrationPlayer(deviceFactory: { _ in device }, activateAudio: { activations += 1 })
        #expect(!player.seekWhilePaused(to: 1))
        try player.play(fileURL: URL(filePath: "/tmp/narration-test.m4a"), cues: sheet(),
                        scriptSHA256: digest, spokenSegments: ["Water.", "It flows."])
        #expect(!player.seekWhilePaused(to: 3.5))
        player.pause()
        #expect(!player.seekWhilePaused(to: .nan))
        #expect(player.seekWhilePaused(to: 3.5))
        #expect(device.currentTime == 3.5)
        #expect(player.snapshot?.segmentIndex == 1)
        #expect(player.snapshot?.highlightedCharacters == 2)
        #expect(player.seekWhilePaused(to: -20))
        #expect(player.snapshot?.segmentIndex == 0)
        #expect(player.snapshot?.elapsed == 0)
        #expect(player.seekWhilePaused(to: 100))
        #expect(device.currentTime < device.duration)
        #expect(player.isPaused && !device.isPlaying && activations == 1)
        try player.resume()
        #expect(player.isPlaying && activations == 2)
        player.stop()
        #expect(!player.seekWhilePaused(to: 1))
    }
    #endif

    @Test("Silence between segments keeps earlier text highlighted; completion clears it")
    func gapsAndCompletion() throws {
        let device = FakeRecordedPlaybackDevice()
        let player = RecordedNarrationPlayer(deviceFactory: { _ in device })
        var completed = false
        player.onFinished = { completed = true }
        try player.play(fileURL: URL(filePath: "/tmp/narration-test.m4a"), cues: sheet(),
                        scriptSHA256: digest, spokenSegments: ["Water.", "It flows."])
        device.currentTime = 2.5
        player.refresh()
        #expect(player.snapshot?.currentText == "Water.")
        #expect(player.snapshot?.highlightedCharacters == 6)
        #expect(player.snapshot?.completedSegments == 1)
        device.onCompletion?(true)
        #expect(completed)
        #expect(player.snapshot == nil)
        #expect(!player.isPlaying)
    }

    @Test("A refusal to play or a duration mismatch cannot leave a zombie player")
    func failures() throws {
        let device = FakeRecordedPlaybackDevice()
        device.acceptsPlay = false
        let player = RecordedNarrationPlayer(deviceFactory: { _ in device })
        #expect(throws: NarrationPlaybackError.cannotStart) {
            try player.play(fileURL: URL(filePath: "/tmp/narration-test.m4a"), cues: sheet(),
                            scriptSHA256: digest, spokenSegments: ["Water.", "It flows."])
        }
        #expect(!player.isPlaying)
        #expect(player.snapshot == nil)
        device.duration = 20
        #expect(throws: NarrationAssetError.invalidTimeline) {
            try player.play(fileURL: URL(filePath: "/tmp/narration-test.m4a"), cues: sheet(),
                            scriptSHA256: digest, spokenSegments: ["Water.", "It flows."])
        }
    }

    @Test("Recorded playback releases its session after pause, stop and completion, but not when idle")
    func audioSessionOwnership() throws {
        let device = FakeRecordedPlaybackDevice()
        var events: [String] = []
        let player = RecordedNarrationPlayer(deviceFactory: { _ in device },
            activateAudio: { events.append("activate") },
            deactivateAudio: {
                #expect(!device.isPlaying, "Stop or pause the decoder before deactivating")
                events.append("deactivate")
            })
        let file = URL(filePath: "/tmp/narration-test.m4a")
        let lines = ["Water.", "It flows."]
        player.stop()
        try player.resume()
        #expect(events.isEmpty)
        try player.play(fileURL: file, cues: sheet(), scriptSHA256: digest, spokenSegments: lines)
        #expect(events == ["activate"])
        player.pause()
        player.pause()
        #expect(events == ["activate", "deactivate"])
        try player.resume()
        player.stop()
        player.stop()
        #expect(events == ["activate", "deactivate", "activate", "deactivate"])
        try player.play(fileURL: file, cues: sheet(), scriptSHA256: digest, spokenSegments: lines)
        device.onCompletion?(true)
        #expect(events == ["activate", "deactivate", "activate", "deactivate", "activate", "deactivate"])
    }

    @Test("Invalid media cannot activate audio; decoder and activation failures cannot leave an owned session")
    func audioSessionOnFailure() throws {
        let device = FakeRecordedPlaybackDevice()
        var activationFails = false
        var events: [String] = []
        let player = RecordedNarrationPlayer(deviceFactory: { _ in device },
            activateAudio: {
                events.append("activate")
                if activationFails { throw NarrationPlaybackError.cannotStart }
            },
            deactivateAudio: { events.append("deactivate") })
        let file = URL(filePath: "/tmp/narration-test.m4a")
        let lines = ["Water.", "It flows."]
        device.duration = 10
        #expect(throws: NarrationAssetError.invalidTimeline) {
            try player.play(fileURL: file, cues: sheet(), scriptSHA256: digest, spokenSegments: lines)
        }
        #expect(events.isEmpty)
        device.duration = 5
        device.acceptsPlay = false
        #expect(throws: NarrationPlaybackError.cannotStart) {
            try player.play(fileURL: file, cues: sheet(), scriptSHA256: digest, spokenSegments: lines)
        }
        #expect(events == ["activate", "deactivate"])
        activationFails = true
        device.acceptsPlay = true
        #expect(throws: NarrationPlaybackError.cannotStart) {
            try player.play(fileURL: file, cues: sheet(), scriptSHA256: digest, spokenSegments: lines)
        }
        #expect(events == ["activate", "deactivate", "activate"])
        #expect(!player.isPlaying && player.snapshot == nil && !device.isPlaying)
    }

    @Test("A generated NAS specimen matches its source, hashes, timeline and native AAC decoder",
          .enabled(if: ProcessInfo.processInfo.environment["CHANGDAO_NARRATION_FIXTURE"] != nil))
    func packagedAudioDecodes() throws {
        let path = try #require(ProcessInfo.processInfo.environment["CHANGDAO_NARRATION_FIXTURE"])
        let root = URL(filePath: path)
        let reading = try JSONDecoder().decode(ChapterNarrationAsset.self, from: Data(contentsOf: root.appendingPathComponent("reading.json")))
        let cues = try JSONDecoder().decode(NarrationCueSheet.self, from: Data(contentsOf: root.appendingPathComponent("cues.json")))
        struct Audit: Decodable { let sourceAudio: String }
        struct Source: Decodable {
            struct Segment: Decodable { let text: String }
            let segments: [Segment]
        }
        let audit = try JSONDecoder().decode(Audit.self, from: Data(contentsOf: root.appendingPathComponent("package-audit.json")))
        let sourceURL = URL(filePath: audit.sourceAudio).deletingPathExtension().appendingPathExtension("narration.json")
        let source = try JSONDecoder().decode(Source.self, from: Data(contentsOf: sourceURL))
        let expectedHash = SHA256.hash(data: Data(NarrationScript.canonicalText(source.segments.map(\.text)).utf8))
            .map { String(format: "%02x", $0) }.joined()
        try cues.validate(scriptSHA256: expectedHash, spokenSegments: source.segments.map(\.text))
        #expect(reading.scriptSHA256 == expectedHash)
        for (name, contract) in [("audio.m4a", reading.audio), ("cues.json", reading.timeline)] {
            try contract.validate()
            let data = try Data(contentsOf: root.appendingPathComponent(name))
            #expect(data.count == contract.bytes)
            #expect(SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() == contract.sha256)
        }
        let audio = try AVAudioPlayer(contentsOf: root.appendingPathComponent("audio.m4a"), fileTypeHint: AVFileType.m4a.rawValue)
        #expect(abs(audio.duration - cues.duration) < 0.1)
        #expect(audio.numberOfChannels == 1)
        // Decode/duration acceptance is intentionally not called a listening verdict.
    }
}

@MainActor
private final class FakeRecordedPlaybackDevice: RecordedPlaybackDevice {
    var currentTime = 0.0
    var duration = 5.0
    var rate: Float = 1
    var isPlaying = false
    var acceptsPlay = true
    var onCompletion: (@MainActor (Bool) -> Void)?
    func prepareToPlay() -> Bool { true }
    func play() -> Bool { isPlaying = acceptsPlay; return acceptsPlay }
    func pause() { isPlaying = false }
    func stop() { isPlaying = false }
}
