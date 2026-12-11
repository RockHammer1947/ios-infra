import Foundation

struct ZhuangziStory: Decodable, Identifiable {
    let chapterID: String
    /// Editorial identity, independent of title, language and display order.
    let passageID: Int
    var id: String { "\(chapterID).story.\(passageID)" }
    let sourceAnchor: String
    /// A separate line in the original that supports this particular reading.
    /// Editorial evidence; not part of the displayed or narrated retelling.
    let wisdomAnchor: String
    let kind: Kind
    let zh: Edition
    let en: Edition

    enum Kind: String, Decodable {
        case tale, scene, image, portrait

        func note(in language: ZhuangziAppLanguage) -> String? {
            switch self {
            case .tale: nil
            case .scene: language.pick(zh: "篇中一幕", en: "Scene")
            case .image: language.pick(zh: "原文设喻", en: "Analogy")
            case .portrait: language.pick(zh: "人物小记", en: "Portrait")
            }
        }
    }

    struct Edition: Decodable {
        let title: String
        let paragraphs: [String]
        let wisdom: [String]

        /// The reader and narrator consume the same lines in the same order.
        func lines(in language: ZhuangziAppLanguage) -> [String] {
            [title] + paragraphs + [language.pick(zh: "蕴含的智慧", en: "The wisdom in the story")] + wisdom
        }

        var wisdomHeadingIndex: Int { 1 + paragraphs.count }
    }

    func edition(for language: ZhuangziAppLanguage) -> Edition {
        language == .chinese ? zh : en
    }
}

enum ZhuangziStoryCatalog {
    enum CatalogError: Error { case missingResource, invalidPassage(String) }

    static func load() throws -> [String: [ZhuangziStory]] {
        guard let url = Bundle(for: StoryBundleToken.self).url(
            forResource: "zhuangzi-stories", withExtension: "json"
        ) else { throw CatalogError.missingResource }
        return try decode(Data(contentsOf: url))
    }

    static func decode(_ data: Data) throws -> [String: [ZhuangziStory]] {
        let stories = try JSONDecoder().decode([ZhuangziStory].self, from: data)
        var ids = Set<String>()
        for story in stories {
            guard story.passageID > 0, ids.insert(story.id).inserted else {
                throw CatalogError.invalidPassage(story.id)
            }
        }
        // Grouping preserves the editorial (source) order inside each chapter.
        return Dictionary(grouping: stories, by: \.chapterID)
    }

    static let byChapter = (try? load()) ?? [:]
}

private final class StoryBundleToken {}
