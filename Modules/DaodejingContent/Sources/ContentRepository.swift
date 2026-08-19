import Foundation

private struct ChaptersFile: Codable {
    let chapters: [Chapter]
}

private struct ContentManifestSpeech: Decodable {
    let quotePrefix: String
}

private struct ContentManifestEdition: Decodable {
    let locale: String
    let speech: ContentManifestSpeech
}

private struct ContentManifest: Decodable {
    let editions: [ContentManifestEdition]
}

/// Which language edition of the text to load.
public enum ContentLanguage: String, Sendable, CaseIterable, Identifiable {
    case zh
    case en

    public var id: String { rawValue }

    /// The bundled JSON resource for this edition.
    var resourceName: String { self == .zh ? "chapters" : "chapters-en" }

    var localeIdentifier: String { self == .zh ? "zh-Hans" : "en-US" }

    var fallbackQuoteSpeechPrefix: String {
        self == .zh ? "原文是：" : "The original passage reads: "
    }

    /// Native name for a language picker.
    public var displayName: String { self == .zh ? "中文" : "English" }

    /// Version 1 ships as an English-only edition. Keep the language enum and
    /// Chinese source data so a later bilingual release can restore the picker.
    public static var deviceDefault: ContentLanguage {
        .en
    }
}

/// Read-only access to the 道德经 chapters.
public protocol ContentRepository: Sendable {
    /// Editorial speech copy from the same localized release manifest as the chapters.
    var speechQuotePrefix: String { get }
    func allChapters() -> [Chapter]
    func chapter(_ number: Int) -> Chapter?
    /// Chapters in a given volume (道经 / 德经).
    func chapters(in book: Book) -> [Chapter]
    /// Full-text search over title / 原文 / 白话.
    func search(_ query: String) -> [Chapter]
}

public extension ContentRepository {
    var speechQuotePrefix: String { "The original passage reads: " }

    func chapters(in book: Book) -> [Chapter] {
        allChapters().filter { $0.book == book }
    }

    func search(_ query: String) -> [Chapter] {
        let needle = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !needle.isEmpty else { return allChapters() }
        return allChapters().filter { chapter in
            chapter.title.contains(needle)
                || chapter.original.contains { $0.contains(needle) }
                || chapter.vernacular.contains { $0.contains(needle) }
        }
    }
}

/// Loads chapters from the bundled `chapters.json` (中文) or `chapters-en.json`.
public struct BundledContentRepository: ContentRepository {
    private let chapters: [Chapter]
    public let language: ContentLanguage
    public let speechQuotePrefix: String

    public init(language: ContentLanguage = .zh) {
        self.language = language
        chapters = Self.load(language)
        speechQuotePrefix = Self.loadQuoteSpeechPrefix(language)
    }

    public func allChapters() -> [Chapter] { chapters }

    public func chapter(_ number: Int) -> Chapter? {
        chapters.first { $0.number == number }
    }

    private static func load(_ language: ContentLanguage) -> [Chapter] {
        guard
            let url = Bundle.module.url(forResource: language.resourceName, withExtension: "json"),
            let data = try? Data(contentsOf: url),
            let file = try? JSONDecoder().decode(ChaptersFile.self, from: data)
        else {
            assertionFailure("\(language.resourceName).json missing or invalid")
            return []
        }
        return file.chapters.sorted { $0.number < $1.number }
    }

    private static func loadQuoteSpeechPrefix(_ language: ContentLanguage) -> String {
        guard
            let url = Bundle.module.url(forResource: "content-manifest", withExtension: "json"),
            let data = try? Data(contentsOf: url),
            let manifest = try? JSONDecoder().decode(ContentManifest.self, from: data),
            let edition = manifest.editions.first(where: { $0.locale == language.localeIdentifier })
        else {
            return language.fallbackQuoteSpeechPrefix
        }
        return edition.speech.quotePrefix
    }
}
