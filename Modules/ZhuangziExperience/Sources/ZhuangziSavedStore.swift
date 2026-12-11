import Foundation
import Observation
import Purchases

/// Stable chapter IDs, shared by reading layers, stories and language editions.
@MainActor @Observable
final class ZhuangziChapterAccess {
    static let freeLimit = 3
    static let productID = "com.rockhammerlabs.zhuangzi.fullaccess"
    @ObservationIgnored private let defaults: UserDefaults
    private(set) var selected: Set<String>
    private static let key = "zhuangzi.free.selectedChapters.v1"

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        selected = Set((defaults.stringArray(forKey: Self.key) ?? []).filter(Self.valid))
    }
    private static func valid(_ id: String) -> Bool {
        (1...33).contains { id == String(format: "zhuangzi.chapter.%02d", $0) }
    }
    var remaining: Int { max(0, Self.freeLimit - selected.count) }
    func canRead(_ chapter: String, purchased: Bool) -> Bool {
        Self.valid(chapter) && (purchased || selected.contains(chapter))
    }
    @discardableResult func select(_ chapter: String) -> Bool {
        guard Self.valid(chapter) else { return false }
        if selected.contains(chapter) { return true }
        guard remaining > 0 else { return false }
        selected.insert(chapter)
        defaults.set(selected.sorted(), forKey: Self.key)
        return true
    }
}

/// Bookmarks are deliberate keepsakes; reading a passage never creates one.
/// A story is keyed by editorial identity, not its translated title or row number.
enum ZhuangziReadUnit: Hashable {
    case layer(ChineseReaderSection)
    case story(Int)

    func key(chapter: String, language: ZhuangziAppLanguage) -> String? {
        let part: String
        switch self {
        case .story(let id) where id > 0: part = "story.\(id)"
        case .layer(let section) where section != .story && ChineseReaderSection.sections(for: language).contains(section):
            part = section.rawValue
        default: return nil // The list itself is never a completed story.
        }
        return "\(language.rawValue).\(chapter).\(part)"
    }
}

@MainActor @Observable
final class ZhuangziReadHistory {
    @ObservationIgnored private let defaults: UserDefaults
    private static let storageKey = "zhuangzi.read.units.v1"
    private(set) var keys: Set<String>

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        keys = Set(defaults.stringArray(forKey: Self.storageKey) ?? [])
    }

    func contains(_ unit: ZhuangziReadUnit, chapter: String, language: ZhuangziAppLanguage) -> Bool {
        unit.key(chapter: chapter, language: language).map(keys.contains) ?? false
    }

    func set(_ read: Bool, _ unit: ZhuangziReadUnit, chapter: String, language: ZhuangziAppLanguage) {
        guard let key = unit.key(chapter: chapter, language: language), keys.contains(key) != read else { return }
        if read { keys.insert(key) } else { keys.remove(key) }
        defaults.set(keys.sorted(), forKey: Self.storageKey)
    }

    func storyCount(_ stories: [ZhuangziStory], language: ZhuangziAppLanguage) -> Int {
        stories.filter { contains(.story($0.passageID), chapter: $0.chapterID, language: language) }.count
    }
}

@MainActor
@Observable
final class ZhuangziSavedStore {
    private(set) var savedIDs: Set<String>

    @ObservationIgnored private let defaults: UserDefaults
    @ObservationIgnored private let storageKey: String

    init(
        defaults: UserDefaults = .standard,
        storageKey: String = "zhuangzi.savedParableIDs"
    ) {
        self.defaults = defaults
        self.storageKey = storageKey
        savedIDs = Set(defaults.stringArray(forKey: storageKey) ?? [])
    }

    func contains(_ parable: ParableSummary) -> Bool {
        savedIDs.contains(parable.id)
    }

    func contains(_ chapter: ZhuangziChapter) -> Bool {
        savedIDs.contains(chapter.id)
    }

    func toggle(_ parable: ParableSummary) {
        if !savedIDs.insert(parable.id).inserted {
            savedIDs.remove(parable.id)
        }
        persist()
    }

    func toggle(_ chapter: ZhuangziChapter) {
        if !savedIDs.insert(chapter.id).inserted {
            savedIDs.remove(chapter.id)
        }
        persist()
    }

    func removeAll() {
        savedIDs.removeAll()
        persist()
    }

    func savedParables(in catalog: [ParableSummary]) -> [ParableSummary] {
        catalog.filter { savedIDs.contains($0.id) }
    }

    func savedChapters(in catalog: [ZhuangziChapter]) -> [ZhuangziChapter] {
        catalog.filter { savedIDs.contains($0.id) }
    }

    private func persist() {
        defaults.set(savedIDs.sorted(), forKey: storageKey)
    }
}
