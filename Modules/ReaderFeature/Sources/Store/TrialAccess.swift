import DaodejingContent
import Foundation
import Observation

/// The reader's free-choice trial state: the set of chapters they've spent a
/// free read on (up to `ReaderProducts.freeReadLimit`). Persisted in
/// UserDefaults and observed by the reader + contents list so lock state and
/// the remaining count update live.
@MainActor
@Observable
final class TrialAccess {
    let limit: Int
    private(set) var unlocked: Set<Int>
    private let isPrivateBookReview: Bool

    @ObservationIgnored private let defaults: UserDefaults
    @ObservationIgnored private let key = "trial.unlockedChapters"

    init(limit: Int = ReaderProducts.freeReadLimit, defaults: UserDefaults = .standard,
         isPrivateBookReview: Bool = false) {
        self.limit = limit
        self.defaults = defaults
        #if DEBUG
        self.isPrivateBookReview = isPrivateBookReview
        #else
        self.isPrivateBookReview = false
        #endif
        let stored = defaults.array(forKey: key) as? [Int] ?? []
        unlocked = Set(stored)
    }

    static func activatesPrivateBookReview(bundleID: String?, hasMarker: Bool) -> Bool {
        #if DEBUG
        bundleID == "com.rockhammerlabs.daodejing.listeningqa" && hasMarker
        #else
        false
        #endif
    }

    func allowsFullReview(for language: ContentLanguage) -> Bool {
        isPrivateBookReview && language.usesRecordedNarration
    }

    func accessibleChapters(purchased: Bool, language: ContentLanguage) -> Set<Int> {
        let book = Set(1...81)
        return purchased || allowsFullReview(for: language) ? book : unlocked.intersection(book)
    }

    /// Free reads still available.
    var remaining: Int { max(0, limit - unlocked.count) }

    /// The chapter isn't accessible yet — show the gate (a free-read offer while
    /// reads remain, otherwise the paywall). Purchase clears all gates.
    func needsGate(_ chapter: Int, purchased: Bool, language: ContentLanguage = .en) -> Bool {
        if purchased || (allowsFullReview(for: language) && (1...81).contains(chapter)) { return false }
        return !unlocked.contains(chapter)
    }

    /// A hard paywall: gated with no free reads left.
    func isLocked(_ chapter: Int, purchased: Bool, language: ContentLanguage = .en) -> Bool {
        if allowsFullReview(for: language), (1...81).contains(chapter) { return false }
        return ReaderProducts.access.isLocked(chapter, unlocked: purchased, trialUnlocked: unlocked)
    }

    /// Spend a free read on this chapter. No-op once already spent or full.
    @discardableResult
    func unlock(_ chapter: Int) -> Bool {
        guard !unlocked.contains(chapter), unlocked.count < limit else { return false }
        unlocked.insert(chapter)
        defaults.set(unlocked.sorted(), forKey: key)
        return true
    }
}
