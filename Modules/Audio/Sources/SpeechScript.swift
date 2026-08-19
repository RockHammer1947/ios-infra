import Foundation

/// Turns a chapter's lines into speakable segments. Kept free of AVFoundation so
/// the segmentation logic is unit-testable without an audio engine.
public enum SpeechScript {
    /// Sentence-terminating punctuation we break on (keeping the mark attached).
    /// English used to miss this path entirely, turning a whole paragraph into
    /// one expensive synthesis job and starving playback between paragraphs.
    private static let immediateTerminators: Set<Character> = ["。", "！", "？", "；"]
    private static let englishTerminators: Set<Character> = [".", "!", "?", ";"]
    private static let closingMarks: Set<Character> = ["\"", "'", "’", "”", ")", "]", "}"]
    /// Long VITS inputs are disproportionately expensive on older iPhones.
    /// Natural clause boundaries keep first-audio latency bounded without
    /// turning every comma into a tiny, choppy clip.
    private static let englishSoftBreaks: Set<Character> = [",", ":", "—", "–"]
    private static let maxEnglishSegmentCharacters = 120
    private static let minEnglishClauseCharacters = 48

    /// Flatten lines into segments: blank lines are dropped, and each line is
    /// split after sentence punctuation so playback progress advances smoothly.
    public static func segments(from lines: [String]) -> [String] {
        lines.flatMap { line -> [String] in
            let trimmed = line.trimmingCharacters(in: .whitespacesAndNewlines)
            return trimmed.isEmpty ? [] : split(trimmed)
        }
    }

    static func split(_ text: String) -> [String] {
        var segments: [String] = []
        var current = ""
        var pendingEnglishTerminator: Character?

        func flush() {
            let segment = current.trimmingCharacters(in: .whitespacesAndNewlines)
            if !segment.isEmpty { segments.append(segment) }
            current = ""
            pendingEnglishTerminator = nil
        }

        for character in text {
            if let pending = pendingEnglishTerminator {
                if englishTerminators.contains(character) || closingMarks.contains(character) {
                    // Keep ellipses and closing quotes/brackets with the sentence.
                    current.append(character)
                    continue
                }
                if character.isWhitespace {
                    if pending == ".", endsInInitialism(current) {
                        // Keep common initialisms such as e.g. and i.e. inside
                        // the sentence instead of producing a tiny audio clip.
                        pendingEnglishTerminator = nil
                        current.append(character)
                        continue
                    }
                    flush()
                    continue
                }
                if pending == "." {
                    // A period followed immediately by a letter/number belongs
                    // to an abbreviation or decimal (e.g. / i.e. / 1.5).
                    pendingEnglishTerminator = nil
                    current.append(character)
                    continue
                }
                flush()
            }

            current.append(character)
            if immediateTerminators.contains(character) {
                flush()
            } else if englishTerminators.contains(character) {
                pendingEnglishTerminator = character
            }
        }
        flush()
        let sentenceSegments = segments.isEmpty ? [text] : segments
        return sentenceSegments.flatMap(splitLongEnglishSegment)
    }

    private static func endsInInitialism(_ text: String) -> Bool {
        guard let token = text.split(whereSeparator: { $0.isWhitespace }).last else { return false }
        let pieces = token.split(separator: ".", omittingEmptySubsequences: false)
        guard pieces.count >= 3, pieces.last?.isEmpty == true else { return false }
        return pieces.dropLast().allSatisfy { $0.count == 1 && $0.first?.isLetter == true }
    }

    /// Split only predominantly-Latin, overlong sentences. Chinese already has
    /// dense punctuation and much shorter token sequences, so applying this
    /// heuristic there would hurt prosody for no measurable latency win.
    private static func splitLongEnglishSegment(_ text: String) -> [String] {
        guard text.count > maxEnglishSegmentCharacters, isPredominantlyLatin(text) else {
            return [text]
        }

        var remaining = Array(text)
        var result: [String] = []
        while remaining.count > maxEnglishSegmentCharacters {
            let upper = min(maxEnglishSegmentCharacters, remaining.count)
            let lower = min(minEnglishClauseCharacters, upper)
            let preferred = (lower ..< upper).reversed().first { index in
                englishSoftBreaks.contains(remaining[index])
            }
            let whitespace = (lower ..< upper).reversed().first { remaining[$0].isWhitespace }
            let split = preferred.map { $0 + 1 } ?? whitespace ?? upper
            let clause = String(remaining[..<split])
                .trimmingCharacters(in: .whitespacesAndNewlines)
            if !clause.isEmpty { result.append(clause) }
            remaining = Array(
                String(remaining[split...]).trimmingCharacters(in: .whitespacesAndNewlines)
            )
        }
        let tail = String(remaining).trimmingCharacters(in: .whitespacesAndNewlines)
        if !tail.isEmpty { result.append(tail) }
        return result
    }

    private static func isPredominantlyLatin(_ text: String) -> Bool {
        let letters = text.filter(\.isLetter)
        guard letters.count >= 8 else { return false }
        let latin = letters.filter { character in
            character.unicodeScalars.allSatisfy(\.isASCII)
        }
        return latin.count * 4 >= letters.count * 3
    }
}
