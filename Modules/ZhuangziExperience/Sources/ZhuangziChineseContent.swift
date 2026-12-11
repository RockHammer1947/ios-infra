import Foundation

public struct ZhuangziChineseReviewDocument: Decodable, Sendable {
    public let schemaVersion: Int
    public let locale: String
    public let editorialStatus: String
    public let chapters: [ZhuangziChapter]
}

public struct ZhuangziGlossaryEntry: Identifiable, Decodable, Hashable, Sendable {
    public let id: String
    public let term: String
    public let pinyin: String
    public let definition: String
}

public struct ZhuangziChapter: Identifiable, Decodable, Hashable, Sendable {
    public let id: String
    public let number: Int
    public let title: String
    public let division: ZhuangziDivision
    public let overview: String
    public let insight: String
    public let vernacularText: String
    public let originalText: String
    public let glossary: [ZhuangziGlossaryEntry]
    public let themes: [String]
    public let estimatedMinutes: Int
    public let sourceURL: URL
    public let sourceRevision: Int

    private enum CodingKeys: String, CodingKey {
        case id
        case number
        case title
        case division
        case overview
        case insight
        case vernacularText
        case originalText
        case glossary
        case themes
        case estimatedMinutes
        case sourceURL
        case sourceRevision
    }

    public init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        id = try container.decode(String.self, forKey: .id)
        number = try container.decode(Int.self, forKey: .number)
        title = try container.decode(String.self, forKey: .title)
        division = try container.decode(ZhuangziDivision.self, forKey: .division)
        overview = try container.decode(String.self, forKey: .overview)
        insight = try container.decode(String.self, forKey: .insight)
        vernacularText = try container.decodeIfPresent(String.self, forKey: .vernacularText) ?? ""
        originalText = try container.decode(String.self, forKey: .originalText)
        glossary = try container.decodeIfPresent([ZhuangziGlossaryEntry].self, forKey: .glossary) ?? []
        themes = try container.decode([String].self, forKey: .themes)
        estimatedMinutes = try container.decode(Int.self, forKey: .estimatedMinutes)
        sourceURL = try container.decode(URL.self, forKey: .sourceURL)
        sourceRevision = try container.decode(Int.self, forKey: .sourceRevision)
    }

    public var originalParagraphs: [String] {
        paragraphs(in: originalText)
    }

    public var vernacularParagraphs: [String] {
        paragraphs(in: vernacularText)
    }

    public var insightParagraphs: [String] {
        paragraphs(in: insight)
    }

    private func paragraphs(in text: String) -> [String] {
        text
            .components(separatedBy: "\n")
            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            .filter { !$0.isEmpty }
    }
}

public enum ZhuangziChineseReviewCatalog {
    public enum CatalogError: Error, Equatable {
        case resourceMissing
        case invalidChapterCount(Int)
        case invalidChapterOrder
    }

    public static func load(bundle: Bundle? = nil) throws -> [ZhuangziChapter] {
        let resourceBundle = bundle ?? Bundle(for: ZhuangziExperienceBundleToken.self)
        guard let url = resourceBundle.url(
            forResource: "zhuangzi-chinese-master.zh-Hans",
            withExtension: "json"
        ) else {
            throw CatalogError.resourceMissing
        }

        let document = try JSONDecoder().decode(
            ZhuangziChineseReviewDocument.self,
            from: Data(contentsOf: url)
        )
        guard document.chapters.count == 33 else {
            throw CatalogError.invalidChapterCount(document.chapters.count)
        }
        guard document.chapters.map(\.number) == Array(1 ... 33) else {
            throw CatalogError.invalidChapterOrder
        }
        return document.chapters
    }

    public static let chapters: [ZhuangziChapter] = {
        do {
            return try load()
        } catch {
            assertionFailure("Unable to load the Chinese review master: \(error)")
            return []
        }
    }()

    public static func filter(
        _ chapters: [ZhuangziChapter],
        searchText: String,
        division: ZhuangziDivision?
    ) -> [ZhuangziChapter] {
        let needle = searchText.trimmingCharacters(in: .whitespacesAndNewlines)
        return chapters.filter { chapter in
            let divisionMatches = division.map { chapter.division == $0 } ?? true
            let searchable = [chapter.title, chapter.overview, chapter.insight] + chapter.themes
            let textMatches = needle.isEmpty || searchable.contains {
                $0.localizedCaseInsensitiveContains(needle)
            }
            return divisionMatches && textMatches
        }
    }
}

private final class ZhuangziExperienceBundleToken {}
