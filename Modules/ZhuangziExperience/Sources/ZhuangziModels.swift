import Foundation

public enum ZhuangziDivision: String, CaseIterable, Codable, Hashable, Sendable {
    case inner
    case outer
    case miscellaneous

    public var title: String {
        switch self {
        case .inner: "Inner Chapters"
        case .outer: "Outer Chapters"
        case .miscellaneous: "Miscellaneous Chapters"
        }
    }

    public var chineseTitle: String {
        switch self {
        case .inner: "内篇"
        case .outer: "外篇"
        case .miscellaneous: "杂篇"
        }
    }
}

public struct ParableSummary: Identifiable, Hashable, Sendable {
    public let id: String
    public let title: String
    public let chapterTitle: String
    public let division: ZhuangziDivision
    public let themes: Set<String>
    public let people: Set<String>
    public let aliases: Set<String>
    public let estimatedMinutes: Int
    public let isFree: Bool

    public init(
        id: String,
        title: String,
        chapterTitle: String,
        division: ZhuangziDivision,
        themes: Set<String>,
        people: Set<String>,
        aliases: Set<String> = [],
        estimatedMinutes: Int,
        isFree: Bool
    ) {
        self.id = id
        self.title = title
        self.chapterTitle = chapterTitle
        self.division = division
        self.themes = themes
        self.people = people
        self.aliases = aliases
        self.estimatedMinutes = estimatedMinutes
        self.isFree = isFree
    }
}

public struct ParableAtlasQuery: Equatable, Sendable {
    public var text: String
    public var theme: String?
    public var person: String?
    public var division: ZhuangziDivision?

    public init(
        text: String = "",
        theme: String? = nil,
        person: String? = nil,
        division: ZhuangziDivision? = nil
    ) {
        self.text = text
        self.theme = theme
        self.person = person
        self.division = division
    }
}

public enum ParableAtlas {
    public static func filter(
        _ parables: [ParableSummary],
        using query: ParableAtlasQuery
    ) -> [ParableSummary] {
        let needle = query.text.trimmingCharacters(in: .whitespacesAndNewlines)
        return parables.filter { parable in
            let searchableText = [
                parable.title,
                parable.chapterTitle,
            ] + Array(parable.aliases) + Array(parable.people)
            let textMatches = needle.isEmpty || searchableText.contains {
                $0.localizedCaseInsensitiveContains(needle)
            }
            let themeMatches = query.theme.map(parable.themes.contains) ?? true
            let personMatches = query.person.map(parable.people.contains) ?? true
            let divisionMatches = query.division.map { parable.division == $0 } ?? true
            return textMatches && themeMatches && personMatches && divisionMatches
        }
        .sorted { $0.title.localizedCaseInsensitiveCompare($1.title) == .orderedAscending }
    }
}

public struct OriginalTextDisclosure: Equatable, Sendable {
    public private(set) var isExpanded: Bool

    public init(isExpanded: Bool = false) {
        self.isExpanded = isExpanded
    }

    public mutating func toggle() {
        isExpanded.toggle()
    }
}

public enum ZhuangziPurchasePolicy {
    public static func canStartPurchase(
        isUnlocked: Bool,
        isLoading: Bool,
        isPurchasing: Bool
    ) -> Bool {
        !isUnlocked && !isLoading && !isPurchasing
    }
}

public enum ZhuangziDevelopmentCatalog {
    /// Product metadata only. English story content remains blocked on the
    /// approved Chinese-master and editorial transcreation workflow.
    public static let featured: [ParableSummary] = [
        ParableSummary(
            id: "zhuangzi.parable.butterfly-dream",
            title: "The Butterfly Dream",
            chapterTitle: "The Equality of Things",
            division: .inner,
            themes: ["Transformation", "Perspective"],
            people: ["Zhuangzi", "Zhuang Zhou"],
            aliases: ["Butterfly Dream", "Chuang Tzu butterfly"],
            estimatedMinutes: 4,
            isFree: true
        ),
        ParableSummary(
            id: "zhuangzi.parable.cook-ding",
            title: "Cook Ding",
            chapterTitle: "The Secret of Caring for Life",
            division: .inner,
            themes: ["Skill", "Freedom"],
            people: ["Cook Ding", "Lord Wenhui"],
            aliases: ["Butcher Ding", "The Dexterous Butcher"],
            estimatedMinutes: 7,
            isFree: true
        ),
        ParableSummary(
            id: "zhuangzi.parable.useless-tree",
            title: "The Useless Tree",
            chapterTitle: "Free and Easy Wandering",
            division: .inner,
            themes: ["Usefulness", "Freedom"],
            people: ["Huizi", "Zhuangzi"],
            aliases: ["The Useless Gourd"],
            estimatedMinutes: 5,
            isFree: true
        ),
        ParableSummary(
            id: "zhuangzi.parable.happy-fish",
            title: "The Happy Fish",
            chapterTitle: "Autumn Floods",
            division: .outer,
            themes: ["Perspective", "Knowledge"],
            people: ["Zhuangzi", "Huizi"],
            aliases: ["Joy of Fish", "Hao River"],
            estimatedMinutes: 4,
            isFree: true
        ),
        ParableSummary(
            id: "zhuangzi.parable.frog-in-the-well",
            title: "The Frog in the Well",
            chapterTitle: "Autumn Floods",
            division: .outer,
            themes: ["Perspective", "Knowledge"],
            people: ["Frog", "Turtle"],
            aliases: ["Well Frog"],
            estimatedMinutes: 6,
            isFree: true
        ),
    ]
}
