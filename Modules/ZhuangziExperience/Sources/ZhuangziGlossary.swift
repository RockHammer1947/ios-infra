import Foundation

public struct ZhuangziGlossarySegment: Equatable, Sendable {
    public let text: String
    public let entry: ZhuangziGlossaryEntry?

    public init(text: String, entry: ZhuangziGlossaryEntry?) {
        self.text = text
        self.entry = entry
    }
}

public enum ZhuangziGlossary {
    private struct Match {
        let range: NSRange
        let entry: ZhuangziGlossaryEntry
    }

    public static func segments(
        in text: String,
        entries: [ZhuangziGlossaryEntry],
        highlightsEnabled: Bool = true
    ) -> [ZhuangziGlossarySegment] {
        guard highlightsEnabled, !text.isEmpty, !entries.isEmpty else {
            return text.isEmpty ? [] : [ZhuangziGlossarySegment(text: text, entry: nil)]
        }

        let source = text as NSString
        let candidates = entries
            .filter { !$0.term.isEmpty }
            .flatMap { entry -> [Match] in
                var matches: [Match] = []
                var searchRange = NSRange(location: 0, length: source.length)

                while searchRange.length > 0 {
                    let range = source.range(of: entry.term, options: [], range: searchRange)
                    guard range.location != NSNotFound else { break }
                    matches.append(Match(range: range, entry: entry))
                    let nextLocation = NSMaxRange(range)
                    searchRange = NSRange(location: nextLocation, length: source.length - nextLocation)
                }
                return matches
            }
            .sorted { lhs, rhs in
                if lhs.range.location == rhs.range.location {
                    return lhs.range.length > rhs.range.length
                }
                return lhs.range.location < rhs.range.location
            }

        var selected: [Match] = []
        var coveredUntil = 0
        for candidate in candidates where candidate.range.location >= coveredUntil {
            selected.append(candidate)
            coveredUntil = NSMaxRange(candidate.range)
        }

        guard !selected.isEmpty else {
            return [ZhuangziGlossarySegment(text: text, entry: nil)]
        }

        var result: [ZhuangziGlossarySegment] = []
        var cursor = 0
        for match in selected {
            if match.range.location > cursor {
                result.append(ZhuangziGlossarySegment(
                    text: source.substring(with: NSRange(location: cursor, length: match.range.location - cursor)),
                    entry: nil
                ))
            }
            result.append(ZhuangziGlossarySegment(
                text: source.substring(with: match.range),
                entry: match.entry
            ))
            cursor = NSMaxRange(match.range)
        }
        if cursor < source.length {
            result.append(ZhuangziGlossarySegment(
                text: source.substring(from: cursor),
                entry: nil
            ))
        }
        return result
    }

    public static func linkURL(for entry: ZhuangziGlossaryEntry) -> URL? {
        var components = URLComponents()
        components.scheme = "zhuangzi-glossary"
        components.host = "entry"
        components.path = "/\(entry.id)"
        return components.url
    }

    public static func entryID(from url: URL) -> String? {
        guard url.scheme == "zhuangzi-glossary", url.host == "entry" else { return nil }
        return url.pathComponents.dropFirst().first
    }
}

private struct ZhuangziGlossaryDocument: Decodable {
    let schemaVersion: Int
    let locale: String
    let chapters: [ZhuangziChapterGlossary]
}

private struct ZhuangziChapterGlossary: Decodable {
    let chapterID: String
    let entries: [ZhuangziGlossaryEntry]
}

public enum ZhuangziReaderGlossaryCatalog {
    public enum CatalogError: Error, Equatable {
        case resourceMissing
        case duplicateChapterID
    }

    public static func load(bundle: Bundle? = nil) throws -> [String: [ZhuangziGlossaryEntry]] {
        let resourceBundle = bundle ?? Bundle(for: ZhuangziGlossaryBundleToken.self)
        guard let url = resourceBundle.url(
            forResource: "zhuangzi-glossary.zh-Hans",
            withExtension: "json"
        ) else {
            throw CatalogError.resourceMissing
        }

        let document = try JSONDecoder().decode(
            ZhuangziGlossaryDocument.self,
            from: Data(contentsOf: url)
        )
        guard Set(document.chapters.map(\.chapterID)).count == document.chapters.count else {
            throw CatalogError.duplicateChapterID
        }
        return Dictionary(uniqueKeysWithValues: document.chapters.map { ($0.chapterID, $0.entries) })
    }

    private static let entriesByChapterID: [String: [ZhuangziGlossaryEntry]] = {
        do {
            return try load()
        } catch {
            assertionFailure("Unable to load the Zhuangzi glossary: \(error)")
            return [:]
        }
    }()

    public static func entries(for chapterID: String) -> [ZhuangziGlossaryEntry] {
        entriesByChapterID[chapterID] ?? []
    }
}

public extension ZhuangziChapter {
    var readerGlossary: [ZhuangziGlossaryEntry] {
        var seenTerms = Set<String>()
        return (glossary + ZhuangziReaderGlossaryCatalog.entries(for: id)).filter { entry in
            originalText.contains(entry.term) && seenTerms.insert(entry.term).inserted
        }
    }
}

private final class ZhuangziGlossaryBundleToken {}
