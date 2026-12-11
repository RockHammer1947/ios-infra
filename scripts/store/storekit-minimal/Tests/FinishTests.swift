import Foundation
import StoreKit
import StoreKitTest
import XCTest

@MainActor
final class FinishTests: XCTestCase {
    private let productID = "org.example.minimal-storekit-qa.nonconsumable"
    private let probeID = "org.example.minimal-storekit-qa.local-probe"
    private enum PreconditionFailed: Error { case localRoute, catalog, checkout }
    private enum CheckoutPath: String {
        case direct, injected, returnedAfterLookup, latestAfterLookup
    }

    func testProductPurchaseFinish() async throws {
        try await checkFinish(path: .direct)
    }

    func testInjectedPurchaseFinish() async throws {
        try await checkFinish(path: .injected)
    }

    func testReturnedAfterLookupFinish() async throws {
        try await checkFinish(path: .returnedAfterLookup)
    }

    func testLatestAfterLookupFinish() async throws {
        try await checkFinish(path: .latestAfterLookup)
    }

    private func checkFinish(path: CheckoutPath) async throws {
        #if targetEnvironment(simulator)
        guard ProcessInfo.processInfo.environment["RUN_MINIMAL_LOCAL_STOREKIT"] == "1",
              Bundle.main.bundleIdentifier == "org.example.minimal-storekit-qa" else {
            throw PreconditionFailed.localRoute
        }
        let fixture = try XCTUnwrap(Bundle(for: Self.self).url(forResource: "Local", withExtension: "storekit"))
        let session = try SKTestSession(contentsOf: fixture)
        session.resetToDefaultState()
        session.disableDialogs = true
        session.storefront = "USA"
        session.locale = Locale(identifier: "en_US")
        session.clearTransactions()
        defer { session.clearTransactions(); session.resetToDefaultState() }

        // Drain StoreKit updates without granting, finishing, or storing any
        // transaction here. Only the explicit finish below may finish the SKU.
        let observer = Task {
            for await _ in Transaction.updates {
                if Task.isCancelled { return }
            }
        }
        defer { observer.cancel() }

        let probe = try await session.buyProduct(identifier: probeID)
        guard probe.environment == .xcode,
              case let .verified(localProbe)? = await Transaction.latest(for: probeID),
              localProbe.id == probe.id, localProbe.environment == .xcode,
              localProbe.productID == probeID, localProbe.productType == .consumable else {
            throw PreconditionFailed.localRoute
        }
        await localProbe.finish()
        let products = try await Product.products(for: [productID])
        guard products.count == 1, let product = products.first,
              product.id == productID, product.type == .nonConsumable, product.price == Decimal(string: "5.99"),
              session.allTransactions().allSatisfy({ $0.productIdentifier != productID }) else {
            throw PreconditionFailed.catalog
        }
        print("Minimal StoreKit local probe and catalog verified: path=\(path.rawValue)")
        let transaction: Transaction
        if path == .injected {
            let testPurchase = try await session.buyProduct(identifier: productID)
            guard testPurchase.environment == .xcode,
                  case let .verified(value)? = await Transaction.latest(for: productID),
                  value.id == testPurchase.id else { throw PreconditionFailed.checkout }
            transaction = value
        } else {
            guard case let .success(.verified(value)) = try await product.purchase() else {
                throw PreconditionFailed.checkout
            }
            transaction = value
        }
        let matches = session.allTransactions().filter { $0.productIdentifier == productID }.map { UInt64($0.identifier) }
        guard transaction.environment == .xcode, transaction.productID == productID,
              transaction.productType == .nonConsumable, matches == [transaction.id] else {
            throw PreconditionFailed.checkout
        }
        print("Minimal StoreKit verified .xcode exact local SKU and provider transaction: path=\(path.rawValue)")
        let finisher: Transaction
        if path == .returnedAfterLookup || path == .latestAfterLookup {
            // Do the same read and checks in both arms: this controls for time
            // or store-side effects of the read, not just the returned value.
            guard case let .verified(latest)? = await Transaction.latest(for: productID),
                  latest.environment == .xcode, latest.id == transaction.id,
                  latest.productID == transaction.productID, latest.productType == transaction.productType,
                  latest.originalID == transaction.originalID, latest.purchaseDate == transaction.purchaseDate else {
                throw PreconditionFailed.checkout
            }
            print("Minimal StoreKit exact same transaction reread before only finish: path=\(path.rawValue)")
            finisher = path == .latestAfterLookup ? latest : transaction
        } else {
            finisher = transaction
        }
        await finisher.finish()
        let immediate = await pending(transaction)
        try await Task.sleep(for: .milliseconds(200))
        let after200 = await pending(transaction)
        try await Task.sleep(for: .seconds(1))
        let after1200 = await pending(transaction)
        print("Minimal StoreKit pending: path=\(path.rawValue) immediate=\(immediate) after200ms=\(after200) after1200ms=\(after1200)")
        XCTAssertEqual(immediate, 0, "Direct finish must remove the exact verified local transaction")
        XCTAssertEqual(after200, 0, "Transaction must remain finished")
        XCTAssertEqual(after1200, 0, "Transaction must remain finished")
        #else
        XCTFail("This harness is Simulator-only.")
        #endif
    }

    private func pending(_ target: Transaction) async -> Int {
        var count = 0
        for await result in Transaction.unfinished {
            let value: Transaction
            switch result {
            case let .verified(transaction), let .unverified(transaction, _): value = transaction
            }
            if value.id == target.id && value.productID == target.productID { count += 1 }
        }
        return count
    }
}
