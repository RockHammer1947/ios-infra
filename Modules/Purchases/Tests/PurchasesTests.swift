import Testing
@testable import Purchases

@Suite("Purchases")
struct PurchasesTests {
    @Test("Free-choice trial: N free reads, then a purchase is required")
    func gating() {
        let policy = AccessPolicy(freeLimit: 5)
        // Purchasing unlocks everything, regardless of trial state.
        #expect(policy.isLocked(8, unlocked: true, trialUnlocked: []) == false)
        #expect(policy.isLocked(81, unlocked: true, trialUnlocked: [1, 2, 3, 4, 5]) == false)
        // Free reads still available → nothing is locked (any chapter is openable).
        #expect(policy.isLocked(8, unlocked: false, trialUnlocked: []) == false)
        #expect(policy.isLocked(8, unlocked: false, trialUnlocked: [1, 2, 3, 4]) == false)
        // Free reads used up: a chapter already spent on stays open…
        #expect(policy.isLocked(3, unlocked: false, trialUnlocked: [3, 7, 9, 20, 42]) == false)
        // …but a new chapter is now locked.
        #expect(policy.isLocked(8, unlocked: false, trialUnlocked: [3, 7, 9, 20, 42]) == true)
    }

    @Test("An empty App Store catalog is reported instead of failing silently")
    @MainActor
    func emptyCatalogIsObservable() async {
        let store = StoreModel(
            productIDs: ["com.example.fullaccess"],
            productLoader: { _ in [] },
            listensForTransactions: false
        )

        let loaded = await store.loadProducts()

        #expect(!loaded)
        #expect(store.productLoadState == .unavailable)
        #expect(store.lastIssue == .productUnavailable)
        // Keep the action enabled so the customer can trigger a retry.
        #expect(store.canPurchase)
    }

    @Test("A purchase tap retries product loading when launch-time loading was empty")
    @MainActor
    func purchaseRetriesEmptyCatalog() async {
        var loadCount = 0
        let store = StoreModel(
            productIDs: ["com.example.fullaccess"],
            productLoader: { _ in
                loadCount += 1
                return []
            },
            listensForTransactions: false
        )

        _ = await store.loadProducts()
        let outcome = await store.purchasePrimary()

        #expect(loadCount == 2)
        #expect(outcome == .productUnavailable)
        #expect(store.lastIssue == .productUnavailable)
    }

    @Test("A thrown product request is distinct from an empty catalog")
    @MainActor
    func productRequestFailureIsObservable() async {
        struct Offline: Error {}
        let store = StoreModel(
            productIDs: ["com.example.fullaccess"],
            productLoader: { _ in throw Offline() },
            listensForTransactions: false
        )

        let loaded = await store.loadProducts()

        #expect(!loaded)
        #expect(store.productLoadState == .failed)
        #expect(store.lastIssue == .productRequestFailed)
    }

    @Test("A purchase retry preserves a product request failure")
    @MainActor
    func purchasePreservesProductRequestFailure() async {
        struct Offline: Error {}
        let store = StoreModel(
            productIDs: ["com.example.fullaccess"],
            productLoader: { _ in throw Offline() },
            listensForTransactions: false
        )

        let outcome = await store.purchasePrimary()

        #expect(outcome == .failed)
        #expect(store.productLoadState == .failed)
        #expect(store.lastIssue == .productRequestFailed)
    }
}
