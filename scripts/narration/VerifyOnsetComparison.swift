import AVFoundation
import CryptoKit
import Foundation

/// Compile with the app's RecordedNarrationManifest, RecordedNarrationPlayer,
/// RemoteModelManifest, SpeechRequest and MeloTTS sources.
@main
enum VerifyOnsetComparison {
    struct Script: Decodable { let scriptSHA256: String; let segments: [String] }
    struct Review: Decodable {
        struct Patch: Decodable {
            let segment: Int
            let wordIndex: Int
            let before: Double
            let after: Double
        }
        let baseCueSHA256: String
        let candidateCueSHA256: String
        let audioSHA256: String
        let applied: [Patch]
        let releaseApproved: Bool
    }

    static func file(_ path: String) throws -> Data { try Data(contentsOf: URL(filePath: path)) }
    static func hash(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
    static func check(_ condition: Bool, _ message: String) throws {
        if !condition { throw NSError(domain: "ChangDaoLocalCueQA", code: 1, userInfo: [NSLocalizedDescriptionKey: message]) }
    }

    static func main() throws {
        let paths = Array(CommandLine.arguments.dropFirst())
        try check(paths.count == 5, "Require original cues, candidate cues, review, app script and AAC")
        let decoder = JSONDecoder()
        let oldData = try file(paths[0])
        let newData = try file(paths[1])
        let review = try decoder.decode(Review.self, from: file(paths[2]))
        let script = try decoder.decode(Script.self, from: file(paths[3]))
        let old = try decoder.decode(NarrationCueSheet.self, from: oldData)
        let new = try decoder.decode(NarrationCueSheet.self, from: newData)
        let audioData = try file(paths[4])
        try check(!review.releaseApproved && hash(oldData) == review.baseCueSHA256
                  && hash(newData) == review.candidateCueSHA256 && hash(audioData) == review.audioSHA256,
                  "Unexpected QA artifacts")
        try old.validate(scriptSHA256: script.scriptSHA256, spokenSegments: script.segments)
        try new.validate(scriptSHA256: script.scriptSHA256, spokenSegments: script.segments)
        let player = try AVAudioPlayer(data: audioData, fileTypeHint: AVFileType.m4a.rawValue)
        try check(abs(player.duration - new.duration) < 0.1 && player.numberOfChannels == 1,
                  "Candidate clock does not match the unchanged AAC")
        try check(old.duration == new.duration && old.segments.count == new.segments.count,
                  "Candidate changed the chapter coverage")
        var diffs = Set<String>()
        for (si, (a, b)) in zip(old.segments, new.segments).enumerated() {
            try check(a.text == b.text && a.start == b.start && a.end == b.end && a.words.count == b.words.count,
                      "Candidate changed a text segment")
            for (wi, (w, v)) in zip(a.words, b.words).enumerated() where w != v {
                try check(w.end == v.end && w.utf16Offset == v.utf16Offset && w.utf16Length == v.utf16Length,
                          "Candidate changed something other than a word start")
                diffs.insert("\(si).\(wi)")
            }
        }
        for change in review.applied {
            let a = old.segments[change.segment]
            let b = new.segments[change.segment]
            try check(diffs.remove("\(change.segment).\(change.wordIndex)") != nil
                      && a.words[change.wordIndex].start == change.before
                      && b.words[change.wordIndex].start == change.after,
                      "Cue edit differs from the review")
            let probe = change.after - 0.005
            let prior = old.playbackSnapshot(at: probe)
            let corrected = new.playbackSnapshot(at: probe)
            try check(prior.segmentIndex == corrected.segmentIndex
                      && prior.highlightedCharacters > corrected.highlightedCharacters,
                      "Expected the same segment with less early highlighting")
        }
        try check(diffs.isEmpty, "Candidate contains unreviewed changes")
        print("Native AAC and cue validation passed; \(review.applied.count) early highlights delayed.")
    }
}
