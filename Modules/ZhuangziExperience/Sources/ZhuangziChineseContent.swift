import Foundation

public struct ZhuangziChineseReviewDocument: Decodable, Sendable {
    public let schemaVersion: Int
    public let locale: String
    public let editorialStatus: String
    public let chapters: [ZhuangziChapter]
}

public struct ZhuangziChapter: Identifiable, Codable, Hashable, Sendable {
    public let id: String
    public let number: Int
    public let title: String
    public let division: ZhuangziDivision
    public let overview: String
    public let insight: String
    public let originalText: String
    public let themes: [String]
    public let estimatedMinutes: Int
    public let sourceURL: URL
    public let sourceRevision: Int

    public var originalParagraphs: [String] {
        originalText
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
