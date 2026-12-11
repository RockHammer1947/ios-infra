import Foundation
import Purchases
import StoreKit
import StoreKitTest
import Testing
@testable import DaodejingReader

/// The app's purchase flow, end to end against its own StoreKit configuration:
/// load → $5.99 price → purchase → entitlement.
///
/// Opt in via RUN_STOREKIT_FLOW_TESTS=1 in a configured local StoreKit test
/// environment. SKTestSession construction alone does not prove that StoreKit
/// requests use it: a CLI run returned an unexpected $2.99 catalog and an account
/// prompt. Require the fixture price and a verified .xcode transaction before
/// ever calling Product.purchase(). Do not enter an Apple account for this suite.
@Suite(
    "Purchase flow",
    .serialized,
    .enabled(if: ProcessInfo.processInfo.environment["RUN_STOREKIT_FLOW_TESTS"] == "1")
)
struct PurchaseFlowTests {
    private static let productID = "com.rockhammerlabs.daodejing.fullaccess"
    private static let routingProbeID = "com.rockhammerlabs.daodejing.qa.local-routing-probe"
    @MainActor private static var lastLocalCheckout: (id: UInt64, date: Date)?

    @MainActor
    private func recordLocalCheckout(_ transaction: Transaction, stage: String) throws {
        try #require(transaction.environment == .xcode)
        let reused = Self.lastLocalCheckout?.id == transaction.id
        let changedDate = Self.lastLocalCheckout.map { $0.date != transaction.purchaseDate } ?? false
        print("Local StoreKit identity diagnostic: stage=\(stage), reusedID=\(reused), changedPurchaseDate=\(changedDate)")
        Self.lastLocalCheckout = (transaction.id, transaction.purchaseDate)
    }

    /// StoreKit/Configuration.storekit, located relative to this source file
    /// (tests run on the simulator, which shares the host filesystem).
    private static var configurationURL: URL {
        if let fixture = ProcessInfo.processInfo.environment["CHANGDAO_STOREKIT_QA_CONFIG"] {
            // Test target only: enables a wrong-price negative fixture without
            // changing the registered configuration or any production price.
            return URL(fileURLWithPath: fixture)
        }
        return URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent() // Tests/
            .deletingLastPathComponent() // DaodejingReader/
            .appendingPathComponent("StoreKit/Configuration.storekit")
    }

    @MainActor
    private func session() throws -> (session: SKTestSession, configuration: URL) {
        try #require(Self.configurationURL.pathExtension == "storekit")
        let data = try Data(contentsOf: Self.configurationURL)
        var object = try #require(try JSONSerialization.jsonObject(with: data) as? [String: Any])
        var products = try #require(object["products"] as? [[String: Any]])
        try #require(products.count == 1 && products[0]["productID"] as? String == Self.productID)
        // A separate, unregistered consumable proves local routing without
        // creating/deleting a fake permanent customer purchase as calibration.
        products.append([
            "displayPrice": "0.01", "familyShareable": false,
            "internalID": UUID().uuidString, "referenceName": "Local routing probe only",
            "productID": Self.routingProbeID, "type": "Consumable",
            "localizations": [["locale": "en_US", "displayName": "Local routing probe",
                               "description": "StoreKitTest-only fixture; not a real offer."]],
        ])
        object["products"] = products
        let file = FileManager.default.temporaryDirectory.appendingPathComponent("storekit-\(UUID().uuidString).storekit")
        try JSONSerialization.data(withJSONObject: object).write(to: file, options: .atomic)
        do {
            let session = try SKTestSession(contentsOf: file)
            session.resetToDefaultState()
            session.disableDialogs = true
            session.storefront = "USA"
            session.locale = Locale(identifier: "en_US")
            session.clearTransactions()
            return (session, file)
        } catch {
            try? FileManager.default.removeItem(at: file)
            throw error
        }
    }

    /// The test-only API creates a local probe, not a Product.purchase request.
    /// Prove that the app receives that exact verified Xcode transaction, then
    /// finish the consumable probe before exercising the app's own checkout.
    @MainActor
    private func requireLocalRouting(_ session: SKTestSession) async throws {
        let probe = try await session.buyProduct(identifier: Self.routingProbeID)
        try #require(probe.environment == .xcode)
        let received = try #require(await Transaction.latest(for: Self.routingProbeID))
        let transaction: Transaction
        switch received {
        case let .verified(value): transaction = value
        case .unverified:
            Issue.record("The local StoreKit routing probe was not verified")
            throw LocalStoreKitFixtureError.unverifiedProbe
        }
        try #require(transaction.environment == .xcode)
        try #require(transaction.id == probe.id)
        try #require(transaction.productID == Self.routingProbeID)
        try #require(transaction.productType == .consumable)
        await transaction.finish()
    }

    @MainActor
    private func expectNoUnfinishedPurchase(_ session: SKTestSession) async {
        let pending = await unfinishedSnapshot(session)
        if pending > 0 {
            await Task.yield()
            let afterYield = await unfinishedSnapshot(session)
            try? await Task.sleep(for: .milliseconds(20))
            let afterDelay = await unfinishedSnapshot(session)
            print("Local StoreKit finish propagation: initial=\(pending), afterYield=\(afterYield), after20ms=\(afterDelay)")
        }
        #expect(pending == 0, "Checkout must finish the transaction, not merely show an unlocked UI")
    }

    @MainActor
    private func unfinishedSnapshot(_ session: SKTestSession) async -> Int {
        var pending = 0
        var activePending = 0
        let providerIDs = Set(session.allTransactions().filter { $0.productIdentifier == Self.productID }.map { UInt64($0.identifier) })
        for await result in Transaction.unfinished {
            switch result {
            case let .verified(transaction), let .unverified(transaction, _):
                if transaction.productID == Self.productID {
                    pending += 1
                    if providerIDs.contains(transaction.id) { activePending += 1 }
                }
            }
        }
        if pending > 0 {
            print("Local StoreKit finish diagnostic: pending=\(pending), activePending=\(activePending), activeRecords=\(providerIDs.count)")
        }
        return pending
    }

    @Test("Direct StoreKit checkout finishes the exact local transaction")
    @MainActor
    func directStoreKitFinishControl() async throws {
        let fixture = try session()
        let session = fixture.session
        defer { session.clearTransactions(); try? FileManager.default.removeItem(at: fixture.configuration) }
        try await requireLocalRouting(session)
        let offered = try #require(try await Product.products(for: [Self.productID]).first)
        try #require(offered.id == Self.productID && offered.price == 5.99)

        let result = try await offered.purchase()
        guard case let .success(.verified(transaction)) = result else {
            Issue.record("The direct local checkout must return a verified transaction")
            return
        }
        try #require(transaction.environment == .xcode)
        try #require(transaction.productID == Self.productID)
        let providerIDs = Set(session.allTransactions()
            .filter { $0.productIdentifier == Self.productID }.map { UInt64($0.identifier) })
        try #require(providerIDs == [transaction.id], "The purchased result must match the local provider's transaction")
        await transaction.finish()
        let immediate = await unfinishedSnapshot(session)
        if immediate > 0 {
            try await Task.sleep(for: .milliseconds(200))
            let after200ms = await unfinishedSnapshot(session)
            try await Task.sleep(for: .seconds(1))
            let after1200ms = await unfinishedSnapshot(session)
            print("Direct StoreKit finish control: immediate=\(immediate), after200ms=\(after200ms), after1200ms=\(after1200ms)")
        }
        #expect(immediate == 0, "Direct StoreKit finish must complete the purchased local transaction")
    }

    @Test("Product loads from the configuration at $5.99")
    @MainActor
    func productLoadsWithPrice() async throws {
        let fixture = try session()
        let session = fixture.session
        defer { session.clearTransactions(); try? FileManager.default.removeItem(at: fixture.configuration) }
        try await requireLocalRouting(session)

        let store = StoreModel(productIDs: [Self.productID])
        await store.loadProducts()

        try #require(store.products.count == 1)
        let product = try #require(store.products.first)
        try #require(product.id == Self.productID)
        try #require(product.price == 5.99, "The configured local catalog is not active; never continue to checkout")
        #expect(store.primaryDisplayPrice?.contains("5.99") == true)
        #expect(product.type == .nonConsumable)
        #expect(!product.isFamilyShareable)
    }

    @Test("Purchasing unlocks; entitlement survives a fresh store")
    @MainActor
    func purchaseUnlocks() async throws {
        let fixture = try session()
        let session = fixture.session
        defer { session.clearTransactions(); try? FileManager.default.removeItem(at: fixture.configuration) }
        try await requireLocalRouting(session)

        // A price mismatch is a failed fixture, not permission to buy a live SKU.
        let catalog = try await Product.products(for: [Self.productID])
        let offered = try #require(catalog.first)
        try #require(offered.id == Self.productID && offered.price == 5.99)

        let store = StoreModel(productIDs: [Self.productID])
        await store.loadProducts()
        let product = try #require(store.products.first)
        try #require(product.price == 5.99)

        try #require(!store.isUnlocked)
        let bought = await store.purchase(product)
        #expect(bought)
        #expect(store.isUnlocked)
        let afterCheckout = await unfinishedSnapshot(session)

        // A fresh model (new launch) sees the entitlement after refresh.
        let fresh = StoreModel(productIDs: [Self.productID])
        await fresh.refresh()
        #expect(fresh.isUnlocked)
        let afterFreshStore = await unfinishedSnapshot(session)
        let result = try #require(await Transaction.latest(for: Self.productID))
        if case let .verified(transaction) = result {
            #expect(transaction.environment == .xcode)
            #expect(transaction.productID == Self.productID)
            try recordLocalCheckout(transaction, stage: "purchase")
        } else {
            Issue.record("The app purchase did not return a verified local transaction")
        }
        let afterLatest = await unfinishedSnapshot(session)
        print("Local StoreKit checkout checkpoints: afterCheckout=\(afterCheckout), afterFreshStore=\(afterFreshStore), afterLatest=\(afterLatest)")
        await expectNoUnfinishedPurchase(session)
    }

    @Test("Restore uses the existing local purchase without creating another transaction")
    @MainActor
    func restoreDoesNotRepurchase() async throws {
        let fixture = try session()
        let session = fixture.session
        defer { session.clearTransactions(); try? FileManager.default.removeItem(at: fixture.configuration) }
        try await requireLocalRouting(session)
        let catalog = try await Product.products(for: [Self.productID])
        let offered = try #require(catalog.first)
        try #require(offered.id == Self.productID && offered.price == 5.99)

        // A past customer purchase must use the app's fulfilled checkout path,
        // not an externally injected transaction that may still be unfinished.
        let originalStore = StoreModel(productIDs: [Self.productID])
        await originalStore.loadProducts()
        let product = try #require(originalStore.products.first)
        try #require(product.price == 5.99)
        print("Local StoreKit restore setup: preexistingEntitlement=\(originalStore.isUnlocked), existingFullRecords=\(session.allTransactions().filter { $0.productIdentifier == Self.productID }.count)")
        try #require(!originalStore.isUnlocked)
        try #require(await originalStore.purchase(product))
        await expectNoUnfinishedPurchase(session)
        if case let .verified(transaction) = await Transaction.latest(for: Self.productID) {
            try recordLocalCheckout(transaction, stage: "restore-setup")
            let afterLatest = await unfinishedSnapshot(session)
            print("Local StoreKit finish diagnostic after latest lookup: pending=\(afterLatest)")
        }
        let before = session.allTransactions().filter { $0.productIdentifier == Self.productID }.map(\.identifier)
        try #require(before.count == 1)
        let restored = StoreModel(productIDs: [Self.productID])
        #expect(await restored.restore())
        #expect(restored.purchasedIDs == [Self.productID])
        #expect(await restored.restore())
        #expect(session.allTransactions().filter { $0.productIdentifier == Self.productID }.map(\.identifier) == before)
    }
}

private enum LocalStoreKitFixtureError: Error {
    case unverifiedProbe
}

/// Pins the shape of the app's StoreKit configuration file itself.
@Suite("StoreKit configuration")
struct StoreKitConfigurationTests {
    @Test("Full-access product is a $5.99 non-consumable with the registered id")
    func configurationMatchesProduct() throws {
        let url = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("StoreKit/Configuration.storekit")
        let data = try Data(contentsOf: url)
        let json = try #require(try JSONSerialization.jsonObject(with: data) as? [String: Any])
        let products = try #require(json["products"] as? [[String: Any]])
        #expect(products.count == 1)

        let product = try #require(products.first)
        #expect(product["productID"] as? String == "com.rockhammerlabs.daodejing.fullaccess")
        #expect(product["displayPrice"] as? String == "5.99")
        #expect(product["type"] as? String == "NonConsumable")
    }
}
