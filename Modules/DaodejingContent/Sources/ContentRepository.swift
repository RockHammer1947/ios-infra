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
    case de = "de-DE"
    case fr = "fr-FR"
    case es = "es-ES"
    case it = "it-IT"
    case ptPortugal = "pt-PT"
    case ptBrazil = "pt-BR"

    public var id: String { rawValue }

    /// The bundled JSON resource for this edition.
    var resourceName: String {
        switch self {
        case .zh: "chapters"
        case .en: "chapters-en"
        default: "chapters-\(localeIdentifier)"
        }
    }

    public var localeIdentifier: String {
        switch self {
        case .zh: "zh-Hans"
        case .en: "en-US"
        default: rawValue
        }
    }

    public var usesRecordedNarration: Bool { self != .en && self != .zh }

    var fallbackQuoteSpeechPrefix: String {
        switch self {
        case .zh: "原文是："
        case .en: "The original passage reads: "
        case .de: "Im Text heißt es: "
        case .fr: "Le texte dit : "
        case .es: "El texto dice: "
        case .it: "Il testo dice: "
        case .ptPortugal, .ptBrazil: "O texto diz: "
        }
    }

    /// Native name for a language picker.
    public var displayName: String {
        switch self {
        case .zh: "中文"
        case .en: "English"
        case .de: "Deutsch"
        case .fr: "Français"
        case .es: "Español"
        case .it: "Italiano"
        case .ptPortugal: "Português (Portugal)"
        case .ptBrazil: "Português (Brasil)"
        }
    }

    /// Only audited editions included in this binary's release manifest are
    /// selectable. The Chinese editorial source remains available to tests.
    public static var availableEditions: [Self] {
        guard let url = Bundle.module.url(forResource: "content-manifest", withExtension: "json"),
              let data = try? Data(contentsOf: url),
              let manifest = try? JSONDecoder().decode(ContentManifest.self, from: data)
        else { return [.en] }
        let locales = Set(manifest.editions.map(\.locale))
        return allCases.filter { language in
            language != .zh && locales.contains(language.localeIdentifier)
                && Bundle.module.url(forResource: language.resourceName, withExtension: "json") != nil
        }
    }

    public static var deviceDefault: ContentLanguage {
        preferredEdition(for: Locale.preferredLanguages, available: availableEditions)
    }

    public static func preferredEdition(for preferences: [String], available: [Self]) -> Self {
        for preference in preferences {
            let normalized = preference.replacingOccurrences(of: "_", with: "-").lowercased()
            if let exact = available.first(where: { $0.localeIdentifier.lowercased() == normalized }) {
                return exact
            }
            let base = normalized.split(separator: "-").first.map(String.init)
            if base == "pt" {
                let regional: Self = normalized.contains("br") ? .ptBrazil : .ptPortugal
                if available.contains(regional) { return regional }
                // Do not silently substitute the other Portuguese regional edition.
                continue
            }
            if let generic = available.first(where: { $0.localeIdentifier.lowercased().split(separator: "-").first.map(String.init) == base }) {
                return generic
            }
        }
        return .en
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
