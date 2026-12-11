import Testing
@testable import Purchases

@Suite("Purchases")
struct PurchasesTests {
    @Test("A verified checkout unlocks before acknowledgement; an unknown SKU is not acknowledged")
    @MainActor
    func unlockBeforeFinish() async {
        let sku = "com.example.fullaccess"
        let store = StoreModel(productIDs: [sku], productLoader: { _ in [] },
            listensForTransactions: false, entitlementLoader: { [] })
        #expect(!store.isUnlocked)
        let unknown = await store.deliverVerifiedPurchase(productID: "other") {
            Issue.record("Never acknowledge another product")
        }
        #expect(!unknown)
        var finished = 0
        let delivered = await store.deliverVerifiedPurchase(productID: sku) {
            #expect(store.isUnlocked)
            #expect(store.purchasedIDs == [sku])
            finished += 1
        }
        #expect(delivered)
        #expect(finished == 1)
    }

    @Test("An older entitlement response cannot overwrite checkout; a fresh read can revoke it")
    @MainActor
    func staleReadCannotUndoCheckout() async {
        let sku = "com.example.fullaccess"
        let started = AsyncStream<Void>.makeStream()
        var waiting: CheckedContinuation<Set<String>, Never>?
        var first = true
        let store = StoreModel(productIDs: [sku], productLoader: { _ in [] },
            listensForTransactions: false, entitlementLoader: {
                guard first else { return [] }
                first = false
                return await withCheckedContinuation { continuation in
                    waiting = continuation
                    started.continuation.yield(())
                }
            })
        let refreshing = Task { await store.refresh() }
        var notifications = started.stream.makeAsyncIterator()
        _ = await notifications.next()
        started.continuation.finish()
        _ = await store.deliverVerifiedPurchase(productID: sku) { #expect(store.isUnlocked) }
        waiting?.resume(returning: [])
        await refreshing.value
        #expect(store.isUnlocked)
        await store.refresh()
        #expect(!store.isUnlocked)
    }

    @Test("Verified updates reconcile current rights before finishing and defer unseen purchases")
    @MainActor
    func updateAcknowledgementFollowsDelivery() async {
        let sku = "com.example.fullaccess"
        var current = Set<String>()
        let store = StoreModel(productIDs: [sku], productLoader: { _ in [] },
            listensForTransactions: false, entitlementLoader: { current })
        await store.settleVerifiedUpdate(productID: sku, requiresEntitlement: true) {
            Issue.record("Do not acknowledge a purchase that is not deliverable")
        }
        #expect(!store.isUnlocked)
        current = [sku, "other"]
        var finished = 0
        await store.settleVerifiedUpdate(productID: sku, requiresEntitlement: true) {
            #expect(store.isUnlocked)
            #expect(store.purchasedIDs == [sku])
            finished += 1
        }
        current = []
        await store.settleVerifiedUpdate(productID: sku, requiresEntitlement: false) {
            #expect(!store.isUnlocked)
            finished += 1
        }
        #expect(finished == 2)
    }

    @Test("Releasing a store cancels the transaction listener it owns")
    @MainActor
    func releaseCancelsTransactionListener() throws {
        var store: StoreModel? = StoreModel(
            productIDs: ["com.example.listener-lifecycle"],
            productLoader: { _ in [] },
            listensForTransactions: true
        )
        let listener = try #require(store?.updatesTask)
        defer { listener.cancel() }
        weak var released = store
        store = nil
        #expect(released == nil)
        #expect(listener.isCancelled, "A discarded view model must not keep finishing future transactions")
    }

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
