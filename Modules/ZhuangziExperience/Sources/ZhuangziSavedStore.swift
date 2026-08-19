import Foundation
import Observation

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
