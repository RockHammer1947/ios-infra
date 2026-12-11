import Foundation
import Testing
@testable import Audio

@Suite("Recorded narration preparation selection")
struct RecordedNarrationPreparationTests {
    let german = NarrationPreparationSelection(locale: "de-DE", chapters: [7, 42])
    let french = NarrationPreparationSelection(locale: "fr-FR", chapters: [7, 42])

    func plan(_ locale: String = "de-DE", additional: Int64 = 11) -> NarrationDownloadPlan {
        NarrationDownloadPlan(locale: locale, totalBytes: 100, additionalBytes: additional, files: [])
    }

    func expectCompletion(_ state: inout RecordedNarrationPreparationState,
                          _ request: NarrationPreparationPlanRequest,
                          plan: NarrationDownloadPlan, accepted: Bool = true) {
        let result = state.complete(request, plan: plan)
        #expect(result == accepted)
    }

    func offer(_ state: inout RecordedNarrationPreparationState,
               for selection: NarrationPreparationSelection) throws -> NarrationStorageConsent {
        let consent = state.presentConsent(for: selection)
        return try #require(consent)
    }

    @Test("Identical chapter grants in different languages are different preparation selections")
    func selectionIncludesLocale() {
        #expect(german != french)
        #expect(Set([german, french]).count == 2)
    }

    @Test("All six recorded editions retain five chosen canonical IDs and their own consent scope",
          arguments: ["de-DE", "fr-FR", "es-ES", "it-IT", "pt-PT", "pt-BR"])
    func everyEditionScope(locale: String) throws {
        let selected = NarrationPreparationSelection(locale: locale, chapters: [7, 24, 42, 69, 81])
        var state = RecordedNarrationPreparationState()
        let request = state.begin(selected)
        expectCompletion(&state, request, plan: plan(locale))
        let offered = try offer(&state, for: selected)
        #expect(offered.selection.locale == locale)
        #expect(offered.selection.chapters == [7, 24, 42, 69, 81])
        let otherLocale = locale == "pt-PT" ? "pt-BR" : "pt-PT"
        let changed = NarrationPreparationSelection(locale: otherLocale, chapters: selected.chapters)
        _ = state.begin(changed)
        let rejected = state.acceptConsent(offered.id, currentSelection: changed)
        #expect(rejected == nil)
    }

    @Test("A late plan for the previous language cannot display its bytes in the new language")
    func stalePlanCannotCrossLocale() {
        var state = RecordedNarrationPreparationState()
        let old = state.begin(german)
        let current = state.begin(french)
        expectCompletion(&state, old, plan: plan(), accepted: false)
        #expect(state.plan(for: german) == nil)
        #expect(state.plan(for: french) == nil)
        expectCompletion(&state, current, plan: plan("fr-FR", additional: 27))
        #expect(state.plan(for: french)?.additionalBytes == 27)
    }

    @Test("Returning to the same language does not make an older asynchronous completion current")
    func sameLocaleOlderCompletion() {
        var state = RecordedNarrationPreparationState()
        let first = state.begin(german)
        _ = state.begin(french)
        let latest = state.begin(german)
        #expect(!state.isCurrent(first))
        expectCompletion(&state, first, plan: plan(additional: 90), accepted: false)
        expectCompletion(&state, latest, plan: plan(additional: 5))
        #expect(state.plan(for: german)?.additionalBytes == 5)
    }

    @Test("A purchase or changed chapter selection invalidates the old consent instead of expanding it")
    func chapterChangeRevokesConsent() throws {
        var state = RecordedNarrationPreparationState()
        let request = state.begin(german)
        expectCompletion(&state, request, plan: plan())
        let old = try offer(&state, for: german)
        let unlocked = NarrationPreparationSelection(locale: "de-DE", chapters: Set(1...81))
        _ = state.begin(unlocked)
        #expect(state.consent(for: unlocked) == nil)
        let rejected = state.acceptConsent(old.id, currentSelection: unlocked)
        #expect(rejected == nil)
    }

    @Test("A visible consent retains its displayed byte limit during a same-selection refresh")
    func frozenPromptDuringRefresh() throws {
        var state = RecordedNarrationPreparationState()
        let first = state.begin(german)
        expectCompletion(&state, first, plan: plan(additional: 11))
        let frozen = try offer(&state, for: german)
        let refreshed = state.begin(german)
        expectCompletion(&state, refreshed, plan: plan(additional: 27))
        #expect(state.consent(for: german)?.additionalBytes == 11)
        let consumed = state.acceptConsent(frozen.id, currentSelection: german)
        let accepted = try #require(consumed)
        #expect(accepted.additionalBytes == 11)
        #expect(accepted.selection == german)
        let repeated = state.acceptConsent(frozen.id, currentSelection: german)
        #expect(repeated == nil)
    }

    @Test("Confirming a sheet after the language changed cannot authorize the new language")
    func lateConfirmationDifferentLocale() throws {
        var state = RecordedNarrationPreparationState()
        let request = state.begin(german)
        expectCompletion(&state, request, plan: plan())
        let old = try offer(&state, for: german)
        // The new view can appear before its asynchronous planning task begins.
        #expect(state.consent(for: french) == nil)
        let rejected = state.acceptConsent(old.id, currentSelection: french)
        #expect(rejected == nil)
        #expect(state.consent(for: german) == nil)
    }

    @Test("Leaving settings invalidates plans and consent before a late result arrives")
    func invalidation() throws {
        var state = RecordedNarrationPreparationState()
        let request = state.begin(german)
        expectCompletion(&state, request, plan: plan())
        let old = try offer(&state, for: german)
        state.invalidate()
        expectCompletion(&state, request, plan: plan(), accepted: false)
        #expect(state.plan(for: german) == nil)
        let rejected = state.acceptConsent(old.id, currentSelection: german)
        #expect(rejected == nil)
    }

    @Test("Wrong-locale and invalid byte plans never become consent")
    func invalidPlanRejected() {
        for invalid in [plan("fr-FR"), plan(additional: -1), plan(additional: 101)] {
            var state = RecordedNarrationPreparationState()
            let request = state.begin(german)
            expectCompletion(&state, request, plan: invalid, accepted: false)
            let offered = state.presentConsent(for: german)
            #expect(offered == nil)
        }
    }

    @Test("Already prepared or empty trial selections do not create a download prompt")
    func noAdditionalDownload() {
        var state = RecordedNarrationPreparationState()
        let request = state.begin(german)
        expectCompletion(&state, request, plan: plan(additional: 0))
        let offered = state.presentConsent(for: german)
        #expect(offered == nil)
        let empty = NarrationPreparationSelection(locale: "de-DE", chapters: [])
        let next = state.begin(empty)
        expectCompletion(&state, next, plan: plan())
        let emptyOffer = state.presentConsent(for: empty)
        #expect(emptyOffer == nil)
    }
}
