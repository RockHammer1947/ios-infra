import Testing
@testable import ReaderFeature

@Suite("Unlock purchase presentation")
struct UnlockPurchasePresentationTests {
    @Test("Free-read count never blocks the purchase action", arguments: [0, 1, 5])
    func freeReadsNeverBlockPurchase(remainingFreeReads: Int) {
        let presentation = UnlockPurchasePresentation()

        #expect(presentation.canTriggerPurchase(
            remainingFreeReads: remainingFreeReads,
            storeCanPurchase: true,
            requestInFlight: false
        ))
    }

    @Test("Store activity and an in-flight tap prevent duplicate purchases")
    func duplicatePurchaseIsBlocked() {
        let presentation = UnlockPurchasePresentation()

        #expect(!presentation.canTriggerPurchase(
            remainingFreeReads: 5,
            storeCanPurchase: false,
            requestInFlight: false
        ))
        #expect(!presentation.canTriggerPurchase(
            remainingFreeReads: 0,
            storeCanPurchase: true,
            requestInFlight: true
        ))
    }

    @Test("Restore stays available before and after free previews are spent", arguments: [0, 1, 5])
    func restoreIsAlwaysOffered(remainingFreeReads: Int) {
        let presentation = UnlockPurchasePresentation()

        #expect(presentation.canTriggerRestore(
            remainingFreeReads: remainingFreeReads,
            storeIsPurchasing: false,
            storeIsRestoring: false,
            requestInFlight: false
        ))
    }

    @Test("Restore prevents duplicate or competing StoreKit requests")
    func duplicateRestoreIsBlocked() {
        let presentation = UnlockPurchasePresentation()

        #expect(!presentation.canTriggerRestore(
            remainingFreeReads: 5,
            storeIsPurchasing: true,
            storeIsRestoring: false,
            requestInFlight: false
        ))
        #expect(!presentation.canTriggerRestore(
            remainingFreeReads: 5,
            storeIsPurchasing: false,
            storeIsRestoring: true,
            requestInFlight: false
        ))
        #expect(!presentation.canTriggerRestore(
            remainingFreeReads: 5,
            storeIsPurchasing: false,
            storeIsRestoring: false,
            requestInFlight: true
        ))
    }

    @Test("An unavailable product gives feedback but keeps retry available")
    func unavailableProductCanBeRetried() {
        var presentation = UnlockPurchasePresentation()

        presentation.record(outcome: .productUnavailable, issue: .productUnavailable)

        #expect(presentation.feedback == .productUnavailable)
        #expect(presentation.canTriggerPurchase(
            remainingFreeReads: 0,
            storeCanPurchase: true,
            requestInFlight: false
        ))
    }

    @Test("Store request failures retain their actionable reason")
    func requestFailureIsSpecific() {
        var presentation = UnlockPurchasePresentation()

        presentation.record(outcome: .productUnavailable, issue: .productRequestFailed)

        #expect(presentation.feedback == .productRequestFailed)
    }

    @Test("Pending and cancelled purchases are distinguishable")
    func nonErrorOutcomesAreDistinguishable() {
        var presentation = UnlockPurchasePresentation()

        presentation.record(outcome: .pending, issue: nil)
        #expect(presentation.feedback == .pending)

        presentation.record(outcome: .cancelled, issue: nil)
        #expect(presentation.feedback == .cancelled)
    }

    @Test("A successful retry clears old feedback")
    func successfulRetryClearsFeedback() {
        var presentation = UnlockPurchasePresentation()
        presentation.record(outcome: .failed, issue: .purchaseFailed)

        presentation.record(outcome: .purchased, issue: nil)

        #expect(presentation.feedback == nil)
    }
}
