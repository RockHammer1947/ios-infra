import Foundation

public enum ZhuangziAppLanguage: String, CaseIterable, Identifiable, Sendable {
    case chinese = "zh"
    case english = "en"

    public var id: String { rawValue }

    public static var current: ZhuangziAppLanguage {
        UserDefaults.standard.string(forKey: "contentLanguage") == chinese.rawValue
            ? .chinese
            : .english
    }

    public func pick<T>(zh: T, en: T) -> T {
        self == .english ? en : zh
    }

    public var displayName: String {
        pick(zh: "中文", en: "English")
    }
}

public struct ZhuangziEnglishReviewDocument: Decodable, Sendable {
    public let schemaVersion: Int
    public let locale: String
    public let editorialStatus: String
    public let chapters: [ZhuangziEnglishChapterContent]
}

public struct ZhuangziEnglishChapterContent: Identifiable, Decodable, Hashable, Sendable {
    public let id: String
    public let title: String
    public let overview: String
    public let text: String
    public let plainText: String
    public let reflection: String
    public let themes: [String]
    public let estimatedMinutes: Int

    public var textParagraphs: [String] { paragraphs(in: text) }
    public var plainTextParagraphs: [String] { paragraphs(in: plainText) }
    public var reflectionParagraphs: [String] { paragraphs(in: reflection) }

    /// Long source paragraphs are useful for editorial alignment, but they
    /// become walls of text on a phone. Keep the source intact and create a
    /// reading-only rhythm at complete sentence boundaries.
    public var readingTextParagraphs: [String] {
        readingParagraphs(from: textParagraphs)
    }

    public var readingReflectionParagraphs: [String] {
        readingParagraphs(from: reflectionParagraphs)
    }

    private func paragraphs(in value: String) -> [String] {
        value
            .components(separatedBy: "\n")
            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            .filter { !$0.isEmpty }
    }

    private func readingParagraphs(from source: [String]) -> [String] {
        source.flatMap { paragraph in
            var sentences: [String] = []
            paragraph.enumerateSubstrings(
                in: paragraph.startIndex ..< paragraph.endIndex,
                options: [.bySentences, .substringNotRequired]
            ) { _, range, _, _ in
                let sentence = paragraph[range]
                    .trimmingCharacters(in: .whitespacesAndNewlines)
                if !sentence.isEmpty {
                    sentences.append(sentence)
                }
            }

            guard sentences.count > 1 else { return [paragraph] }

            var result: [String] = []
            var current = ""
            for sentence in sentences {
                let candidate = current.isEmpty ? sentence : "\(current) \(sentence)"
                if !current.isEmpty, candidate.count > 520, current.count >= 180 {
                    result.append(current)
                    current = sentence
                } else {
                    current = candidate
                }
            }
            if !current.isEmpty {
                result.append(current)
            }
            return result
        }
    }
}

/// Reflection copy can be reviewed before the corresponding literary text is
/// ready for readers. Keeping that editorial layer separate prevents a
/// reflection-only chapter from appearing as a finished English chapter.
public struct ZhuangziEnglishReflectionReviewDocument: Decodable, Sendable {
    public let schemaVersion: Int
    public let locale: String
    public let editorialStatus: String
    public let reflections: [ZhuangziEnglishReflectionContent]
}

public struct ZhuangziEnglishReflectionContent: Identifiable, Decodable, Hashable, Sendable {
    public let id: String
    public let number: Int
    public let title: String
    public let reflection: String

    public var paragraphs: [String] {
        reflection
            .components(separatedBy: "\n")
            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            .filter { !$0.isEmpty }
    }
}

/// Complete English reading text for chapters that have moved beyond the
/// chapter-one editorial baseline. `plainText` is intentionally absent: the
/// modern English text is the reader-facing text, not a translation layer
/// followed by a second English paraphrase.
public struct ZhuangziEnglishTextReviewDocument: Decodable, Sendable {
    public let schemaVersion: Int
    public let locale: String
    public let editorialStatus: String
    public let chapters: [ZhuangziEnglishTextContent]
}

public struct ZhuangziEnglishTextContent: Identifiable, Decodable, Hashable, Sendable {
    public let id: String
    public let number: Int
    public let title: String
    public let overview: String
    public let text: String
    public let themes: [String]
    public let estimatedMinutes: Int
}

public enum ZhuangziEnglishReviewCatalog {
    public enum CatalogError: Error, Equatable {
        case resourceMissing
        case duplicateChapterID
        case incompleteChapterSet
        case mismatchedEditorialLayers
    }

    public static func load(bundle: Bundle? = nil) throws -> [ZhuangziEnglishChapterContent] {
        let resourceBundle = bundle ?? Bundle(for: ZhuangziEnglishBundleToken.self)
        guard let url = resourceBundle.url(
            forResource: "zhuangzi-english-review.en-US",
            withExtension: "json"
        ) else {
            throw CatalogError.resourceMissing
        }
        let document = try JSONDecoder().decode(
            ZhuangziEnglishReviewDocument.self,
            from: Data(contentsOf: url)
        )
        let reviewed = document.chapters
        guard Set(reviewed.map(\.id)).count == reviewed.count else {
            throw CatalogError.duplicateChapterID
        }

        let textDrafts = try ZhuangziEnglishTextCatalog.load(bundle: resourceBundle)
        let reflectionDrafts = try ZhuangziEnglishReflectionCatalog.load(bundle: resourceBundle)
        let reflectionsByID = Dictionary(
            uniqueKeysWithValues: reflectionDrafts.map { ($0.id, $0) }
        )

        guard textDrafts.count == 32, reflectionDrafts.count == 32 else {
            throw CatalogError.incompleteChapterSet
        }

        let completedDrafts = try textDrafts
            .sorted { $0.number < $1.number }
            .map { text -> ZhuangziEnglishChapterContent in
                guard let reflection = reflectionsByID[text.id],
                      reflection.number == text.number,
                      reflection.title == text.title
                else {
                    throw CatalogError.mismatchedEditorialLayers
                }
                return ZhuangziEnglishChapterContent(
                    id: text.id,
                    title: text.title,
                    overview: text.overview,
                    text: text.text,
                    plainText: "",
                    reflection: reflection.reflection,
                    themes: text.themes,
                    estimatedMinutes: text.estimatedMinutes
                )
            }

        let chapters = reviewed + completedDrafts
        guard chapters.count == 33 else {
            throw CatalogError.incompleteChapterSet
        }
        guard Set(chapters.map(\.id)).count == chapters.count else {
            throw CatalogError.duplicateChapterID
        }
        return chapters
    }

    public static let chapters: [ZhuangziEnglishChapterContent] = {
        do {
            return try load()
        } catch {
            assertionFailure("Unable to load the English review content: \(error)")
            return []
        }
    }()

    private static let chaptersByID = Dictionary(uniqueKeysWithValues: chapters.map { ($0.id, $0) })

    public static func content(for chapterID: String) -> ZhuangziEnglishChapterContent? {
        chaptersByID[chapterID]
    }

    public static func availableChapters(from chapters: [ZhuangziChapter]) -> [ZhuangziChapter] {
        chapters.filter { content(for: $0.id) != nil }
    }
}

public enum ZhuangziEnglishTextCatalog {
    public enum CatalogError: Error, Equatable {
        case resourceMissing
        case duplicateChapterID
        case duplicateChapterNumber
    }

    public static func load(bundle: Bundle? = nil) throws -> [ZhuangziEnglishTextContent] {
        let resourceBundle = bundle ?? Bundle(for: ZhuangziEnglishBundleToken.self)
        guard let url = resourceBundle.url(
            forResource: "zhuangzi-english-texts.en-US",
            withExtension: "json"
        ) else {
            throw CatalogError.resourceMissing
        }
        let document = try JSONDecoder().decode(
            ZhuangziEnglishTextReviewDocument.self,
            from: Data(contentsOf: url)
        )
        guard Set(document.chapters.map(\.id)).count == document.chapters.count else {
            throw CatalogError.duplicateChapterID
        }
        guard Set(document.chapters.map(\.number)).count == document.chapters.count else {
            throw CatalogError.duplicateChapterNumber
        }
        return document.chapters
    }
}

public enum ZhuangziEnglishReflectionCatalog {
    public enum CatalogError: Error, Equatable {
        case resourceMissing
        case duplicateChapterID
    }

    public static func load(bundle: Bundle? = nil) throws -> [ZhuangziEnglishReflectionContent] {
        let resourceBundle = bundle ?? Bundle(for: ZhuangziEnglishBundleToken.self)
        guard let url = resourceBundle.url(
            forResource: "zhuangzi-english-reflections.en-US",
            withExtension: "json"
        ) else {
            throw CatalogError.resourceMissing
        }
        let document = try JSONDecoder().decode(
            ZhuangziEnglishReflectionReviewDocument.self,
            from: Data(contentsOf: url)
        )
        guard Set(document.reflections.map(\.id)).count == document.reflections.count else {
            throw CatalogError.duplicateChapterID
        }
        return document.reflections
    }

    public static let reflections: [ZhuangziEnglishReflectionContent] = {
        do {
            return try load()
        } catch {
            assertionFailure("Unable to load the English reflection content: \(error)")
            return []
        }
    }()

    private static let reflectionsByID = Dictionary(
        uniqueKeysWithValues: reflections.map { ($0.id, $0) }
    )

    /// Returns the accepted chapter reflection first, then editorial copy for
    /// chapters whose other English reading layers are still being prepared.
    public static func reflection(for chapterID: String) -> String? {
        if let finished = ZhuangziEnglishReviewCatalog.content(for: chapterID) {
            return finished.reflection
        }
        return reflectionsByID[chapterID]?.reflection
    }
}

public extension ZhuangziChapter {
    var englishContent: ZhuangziEnglishChapterContent? {
        ZhuangziEnglishReviewCatalog.content(for: id)
    }

    func localizedTitle(for language: ZhuangziAppLanguage) -> String {
        language == .english ? englishContent?.title ?? title : title
    }

    func localizedOverview(for language: ZhuangziAppLanguage) -> String {
        language == .english ? englishContent?.overview ?? overview : overview
    }

    func localizedThemes(for language: ZhuangziAppLanguage) -> [String] {
        language == .english ? englishContent?.themes ?? themes : themes
    }

    func localizedEstimatedMinutes(for language: ZhuangziAppLanguage) -> Int {
        language == .english ? englishContent?.estimatedMinutes ?? estimatedMinutes : estimatedMinutes
    }
}

private final class ZhuangziEnglishBundleToken {}
