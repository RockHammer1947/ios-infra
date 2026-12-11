import AVFoundation
import Foundation

/// Local QA only. Uses the same cue model and playback clock as the reader.
@main
enum VerifyLocalFrenchHighlight {
    struct Script: Decodable { let scriptSHA256: String; let segments: [String] }
    struct Quiet: Decodable { let start: Double; let end: Double }
    struct Early: Encodable {
        let paragraph: Int
        let word: Int
        let cueSeconds: Double
        let quietEnds: Double
        let firstVisibleHighlightSeconds: Double
        let wordCharactersHighlightedBeforeQuietEnds: Int
    }
    struct Result: Encodable {
        let decoderDuration: Double
        let durationDelta: Double
        let paragraphs: Int
        let wordCues: Int
        let zeroDurationWordCues: Int
        let early: [Early]
    }

    static func require(_ condition: Bool, _ message: String) throws {
        guard condition else { throw NSError(domain: "LocalFrenchHighlight", code: 1,
                                             userInfo: [NSLocalizedDescriptionKey: message]) }
    }

    static func main() throws {
        let paths = Array(CommandLine.arguments.dropFirst())
        try require(paths.count == 4, "Require cues, Swift script, source WAV and quiet intervals")
        func data(_ i: Int) throws -> Data { try Data(contentsOf: URL(filePath: paths[i])) }
        let decoder = JSONDecoder()
        let cues = try decoder.decode(NarrationCueSheet.self, from: data(0))
        let script = try decoder.decode(Script.self, from: data(1))
        let quiet = try decoder.decode([Quiet].self, from: data(3))
        try cues.validate(scriptSHA256: script.scriptSHA256, spokenSegments: script.segments)
        let player = try AVAudioPlayer(contentsOf: URL(filePath: paths[2]))
        let delta = abs(player.duration - cues.duration)
        try require(delta < 0.01 && player.numberOfChannels == 1, "Decoder clock differs from source timebase")
        var early: [Early] = []
        var words = 0, zeros = 0, q = 0
        for (p, segment) in cues.segments.enumerated() {
            let atStart = cues.playbackSnapshot(at: segment.start)
            try require(atStart.segmentIndex == p && atStart.completedSegments == p,
                        "Reader clock selected the wrong paragraph")
            var previous = atStart.highlightedCharacters
            for (i, word) in segment.words.enumerated() {
                words += 1
                if word.start == word.end { zeros += 1 }
                while q < quiet.count && quiet[q].end <= word.start { q += 1 }
                if q < quiet.count {
                    let interval = quiet[q]
                    if (word.start >= interval.start + 0.035 || word.start == 0 && interval.start == 0)
                        && interval.end - word.start >= 0.18 {
                        let time = min(interval.end.nextDown, word.end)
                        let unitsBeforeWord = String.Index(utf16Offset: word.utf16Offset, in: segment.text)
                        let probe = min(time, segment.end.nextDown)
                        let count = cues.playbackSnapshot(at: probe)
                        let displayed = count.segmentIndex == p
                            ? max(0, count.highlightedCharacters - segment.text[..<unitsBeforeWord].count) : 0
                        if displayed > 0 {
                            // Query the same Swift Character accounting used by the app,
                            // rather than equating one UTF-16 unit to one character.
                            let prefixCount = segment.text[..<unitsBeforeWord].count
                            var left = word.start
                            var right = probe
                            while right - left > 0.0001 {
                                let mid = (left + right) / 2
                                if segment.highlightedCharacterCount(at: mid) > prefixCount { right = mid }
                                else { left = mid }
                            }
                            let first = right
                            early.append(.init(paragraph: p + 1, word: i + 1, cueSeconds: word.start,
                                               quietEnds: interval.end,
                                               firstVisibleHighlightSeconds: first,
                                               wordCharactersHighlightedBeforeQuietEnds: displayed))
                        }
                    }
                }
                let inside = min(word.end, segment.end.nextDown)
                let snapshot = cues.playbackSnapshot(at: inside)
                try require(snapshot.segmentIndex == p && snapshot.highlightedCharacters >= previous
                            && snapshot.highlightedCharacters <= segment.text.count,
                            "Reader highlight moved backwards or outside the paragraph")
                previous = snapshot.highlightedCharacters
            }
        }
        let finish = cues.playbackSnapshot(at: player.duration + 0.01)
        try require(finish.completedSegments == cues.segments.count && finish.currentText == nil,
                    "Reader did not clear the highlight on completion")
        let result = Result(decoderDuration: player.duration, durationDelta: delta,
                            paragraphs: cues.segments.count, wordCues: words, zeroDurationWordCues: zeros, early: early)
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        print(String(decoding: try encoder.encode(result), as: UTF8.self))
    }
}
