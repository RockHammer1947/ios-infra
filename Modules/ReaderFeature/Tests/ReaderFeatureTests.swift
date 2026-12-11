import Audio
import DaodejingContent
import Foundation
import Testing
import UserNotifications
@testable import ReaderFeature

@Suite("ReaderFeature")
struct ReaderFeatureTests {
    @Test("Tabs cover the four destinations in order")
    func tabs() {
        #expect(ReaderTab.allCases.count == 4)
        #expect(ReaderTab.allCases.map { $0.label(.zh) } == ["今日", "经文", "书签", "我的"])
        #expect(ReaderTab.allCases.map { $0.label(.en) } == ["Today", "Text", "Bookmarks", "Me"])
    }

    @Test("Each tab has a symbol")
    func symbols() {
        for tab in ReaderTab.allCases {
            #expect(!tab.symbol.isEmpty)
        }
    }

    @Test("Today shares the chapter reader's Text narration in every public edition",
          arguments: ContentLanguage.allCases.filter { $0 != .zh })
    func publicTodayNarration(language: ContentLanguage) {
        let chapter = Chapter(number: 1, title: "The Nameless Source",
            original: ["The main reading text."], vernacular: ["The inline plain meaning."])
        let narration = TodayNarration.resolve(chapter: chapter, language: language)
        #expect(narration.mode == .original)
        #expect(narration.lines == chapter.original)
    }

    @Test("The hidden Chinese editorial edition keeps its plain-language narration")
    func chineseTodayNarration() {
        let chapter = Chapter(number: 1, title: "众妙之门",
            original: ["道可道，非常道。"], vernacular: ["可以说出来的道，就不是恒常不变的道。"])
        let narration = TodayNarration.resolve(chapter: chapter, language: .zh)
        #expect(narration.mode == .vernacular)
        #expect(narration.lines == chapter.vernacular)
    }
}

@MainActor
@Suite("Editorial review is not a purchase")
struct PrivateBookReviewAccessTests {
    @Test("The private bundle and marker are both required")
    func activation() {
        #expect(!TrialAccess.activatesPrivateBookReview(bundleID: "com.rockhammerlabs.daodejing", hasMarker: true))
        #expect(!TrialAccess.activatesPrivateBookReview(bundleID: "com.rockhammerlabs.daodejing.listeningqa", hasMarker: false))
        #if DEBUG
        #expect(TrialAccess.activatesPrivateBookReview(bundleID: "com.rockhammerlabs.daodejing.listeningqa", hasMarker: true))
        #endif
    }

    @Test("Late chapters are readable in the six QA editions without consuming a trial or granting English access")
    func separateEntitlement() throws {
        let suite = "private-book-review-\(UUID())"
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let regular = TrialAccess(defaults: defaults)
        #expect(regular.needsGate(74, purchased: false, language: .de))
        let review = TrialAccess(defaults: defaults, isPrivateBookReview: true)
        #if DEBUG
        #expect(!review.needsGate(74, purchased: false, language: .de))
        #expect(review.accessibleChapters(purchased: false, language: .ptPortugal).count == 81)
        #endif
        #expect(review.needsGate(74, purchased: false, language: .en))
        #expect(review.needsGate(82, purchased: false, language: .de))
        #expect(review.remaining == 5)
        #expect(defaults.object(forKey: "trial.unlockedChapters") == nil)
    }
}

@MainActor
@Suite("French first release uses existing access")
struct FrenchReleaseAccessTests {
    @Test("One permanent unlock applies to English and French without rewriting the shared trial")
    func sharedTrialAndFullAccess() throws {
        let suite = "french-access-\(UUID())"
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let trial = TrialAccess(defaults: defaults)
        for chapter in [1, 8, 38, 66, 81] { #expect(trial.unlock(chapter)) }
        #expect(!trial.unlock(2))
        for language in [ContentLanguage.en, .fr] {
            #expect(trial.accessibleChapters(purchased: false, language: language) == [1, 8, 38, 66, 81])
            #expect(trial.needsGate(2, purchased: false, language: language))
            #expect(trial.accessibleChapters(purchased: true, language: language) == Set(1...81))
            #expect(!trial.needsGate(2, purchased: true, language: language))
        }
        let reopened = TrialAccess(defaults: defaults)
        #expect(reopened.unlocked == [1, 8, 38, 66, 81])
        #expect(reopened.remaining == 0)
    }
}

@MainActor
@Suite("Daily reminder ordering", .timeLimit(.minutes(1)))
struct ReminderOrderingTests {
    @Test("A late authorization cannot restore an obsolete hour or language")
    func replacesObsoleteRequest() async {
        let center = ReminderCenterDouble()
        let scheduler = center.scheduler()
        let first = scheduler.schedule(hour: 21, minute: 0, localeIdentifier: "en-US")
        await center.authorizationStarted()
        let latest = scheduler.schedule(hour: 7, minute: 15, localeIdentifier: "de-DE")
        center.resolveAuthorization()
        await first.value
        await latest.value

        #expect(center.added.count == 1)
        #expect(center.pending?.content.body == ReaderCopy.text(
            "A chapter for today. Take a quiet moment to read.", locale: "de-DE"))
        let trigger = center.pending?.trigger as? UNCalendarNotificationTrigger
        #expect(trigger?.dateComponents.hour == 7)
        #expect(trigger?.dateComponents.minute == 15)
        #expect(trigger?.repeats == true)
    }

    @Test("A permission response cannot enable a reminder after Off")
    func dropsAuthorizationAfterOff() async {
        let center = ReminderCenterDouble()
        let scheduler = center.scheduler()
        let first = scheduler.schedule(hour: 21, minute: 0, localeIdentifier: "fr-FR")
        await center.authorizationStarted()
        let off = scheduler.cancel()
        center.resolveAuthorization()
        await first.value
        await off.value
        #expect(center.added.isEmpty)
        #expect(center.pending == nil)
    }

    @Test("Disabling waits out an in-flight system add and removes its result")
    func removesInFlightAdd() async {
        let center = ReminderCenterDouble()
        center.holdAdd = true
        let scheduler = center.scheduler()
        let first = scheduler.schedule(hour: 21, minute: 0, localeIdentifier: "fr-FR")
        await center.authorizationStarted()
        center.resolveAuthorization()
        await center.addStarted()
        let off = scheduler.cancel()
        center.resolveAdd()
        await first.value
        await off.value
        #expect(center.pending == nil)
    }
}

@MainActor
private final class ReminderCenterDouble {
    private var authorization: CheckedContinuation<Bool, Never>?
    private var add: CheckedContinuation<Void, Never>?
    private var authorized = false
    var holdAdd = false
    var added: [UNNotificationRequest] = []
    var pending: UNNotificationRequest?

    func scheduler() -> ReminderScheduler {
        ReminderScheduler(authorize: {
            if self.authorized { return true }
            return await withCheckedContinuation { self.authorization = $0 }
        }, add: { request in
            self.added.append(request)
            if self.holdAdd { await withCheckedContinuation { self.add = $0 } }
            self.pending = request
        }, remove: { self.pending = nil })
    }

    func authorizationStarted() async {
        while authorization == nil { await Task.yield() }
    }

    func resolveAuthorization() {
        authorized = true
        authorization?.resume(returning: true)
        authorization = nil
    }

    func addStarted() async {
        while add == nil { await Task.yield() }
    }

    func resolveAdd() {
        add?.resume()
        add = nil
    }
}
