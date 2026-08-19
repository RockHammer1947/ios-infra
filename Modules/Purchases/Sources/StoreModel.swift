import Foundation
import Observation
import StoreKit

/// The lifecycle of the App Store product catalog request.
public enum ProductLoadState: Equatable, Sendable {
    case idle
    case loading
    case loaded
    /// The request succeeded, but App Store returned none of the configured IDs.
    case unavailable
    /// The request itself failed (for example, because the network was offline).
    case failed
}

/// Stable failure categories that UI can turn into actionable user feedback.
public enum StoreIssue: Equatable, Sendable {
    case productUnavailable
    case productRequestFailed
    case purchaseFailed
    case verificationFailed
    case restoreFailed
}

/// Result of a purchase attempt, including non-error StoreKit outcomes.
public enum PurchaseOutcome: Equatable, Sendable {
    case purchased
    case cancelled
    case pending
    case productUnavailable
    case verificationFailed
    case failed
}

/// Reusable StoreKit 2 store: loads products, runs purchases/restore, and tracks
/// entitlements. `isUnlocked` is true once any of the configured products is owned.
@MainActor
@Observable
public final class StoreModel {
    public private(set) var products: [Product] = []
    public private(set) var purchasedIDs: Set<String> = []
    public private(set) var isLoading = false
    public private(set) var isPurchasing = false
    public private(set) var isRestoring = false
    public private(set) var productLoadState: ProductLoadState = .idle
    public private(set) var lastIssue: StoreIssue?
    /// The underlying StoreKit error for diagnostics. UI should present
    /// `lastIssue` as localized copy instead of exposing this string verbatim.
    public private(set) var diagnosticMessage: String?

    private let productIDs: [String]
    @ObservationIgnored private let productLoader: @MainActor ([String]) async throws -> [Product]
    private var updatesTask: Task<Void, Never>?

    public convenience init(productIDs: [String]) {
        self.init(
            productIDs: productIDs,
            productLoader: { try await Product.products(for: $0) },
            listensForTransactions: true
        )
    }

    /// Injection point used by deterministic tests. Production uses the public
    /// convenience initializer above and always listens for transaction updates.
    init(
        productIDs: [String],
        productLoader: @escaping @MainActor ([String]) async throws -> [Product],
        listensForTransactions: Bool
    ) {
        self.productIDs = productIDs
        self.productLoader = productLoader
        if listensForTransactions {
            updatesTask = Task { [weak self] in
                for await update in Transaction.updates {
                    if case let .verified(transaction) = update {
                        await transaction.finish()
                    }
                    await self?.refresh()
                }
            }
        }
    }

    #if DEBUG
        /// Debug-only unlock switch, OFF by default: the real trial + paywall +
        /// StoreKit purchase flow is what development builds exercise. Opt in with
        /// `DAODEJING_UNLOCK_ALL=1` (scheme ▸ Run ▸ Environment) when a task needs
        /// all chapters reachable (e.g. screenshot capture). Compiled out of
        /// Release, so it can never ship unlocked.
        public static var debugUnlockAll: Bool =
            ProcessInfo.processInfo.environment["DAODEJING_UNLOCK_ALL"] == "1"
    #endif

    /// True when at least one configured product is entitled.
    public var isUnlocked: Bool {
        #if DEBUG
            if Self.debugUnlockAll { return true }
        #endif
        return !purchasedIDs.isDisjoint(with: Set(productIDs))
    }

    /// Localized price of the primary product (e.g. "$6.00" / "¥6.00").
    public var primaryDisplayPrice: String? {
        primaryProduct?.displayPrice
    }

    public var primaryProduct: Product? {
        products.first
    }

    /// Whether the purchase action can accept a tap. This deliberately stays
    /// true after an empty catalog response so a later tap can retry loading.
    public var canPurchase: Bool {
        !isLoading && !isPurchasing
    }

    /// Loads the product catalog and preserves why it could not be loaded.
    /// Returns `true` only when at least one configured product is available.
    @discardableResult
    public func loadProducts() async -> Bool {
        isLoading = true
        productLoadState = .loading
        lastIssue = nil
        diagnosticMessage = nil
        defer { isLoading = false }

        do {
            let loaded = try await productLoader(productIDs)
            let configuredIDs = Set(productIDs)
            let order = Dictionary(uniqueKeysWithValues: productIDs.enumerated().map { ($1, $0) })
            products = loaded
                .filter { configuredIDs.contains($0.id) }
                .sorted { order[$0.id, default: .max] < order[$1.id, default: .max] }
            await refresh()

            guard !products.isEmpty else {
                productLoadState = .unavailable
                lastIssue = .productUnavailable
                return false
            }

            productLoadState = .loaded
            return true
        } catch {
            products = []
            productLoadState = .failed
            lastIssue = .productRequestFailed
            diagnosticMessage = String(describing: error)
            await refresh()
            return false
        }
    }

    /// Purchase the primary configured product. If the launch-time catalog
    /// request returned nothing, a tap performs a fresh request instead of
    /// becoming a silent no-op.
    @discardableResult
    public func purchasePrimary() async -> PurchaseOutcome {
        if primaryProduct == nil {
            let loaded = await loadProducts()
            if !loaded, lastIssue == .productRequestFailed {
                return .failed
            }
        }
        guard let product = primaryProduct else {
            // `loadProducts()` has already classified an empty response as
            // unavailable. Do not replace a more specific request error here.
            if lastIssue == nil {
                lastIssue = .productUnavailable
            }
            return .productUnavailable
        }
        return await purchaseWithOutcome(product)
    }

    @discardableResult
    public func purchase(_ product: Product) async -> Bool {
        await purchaseWithOutcome(product) == .purchased
    }

    private func purchaseWithOutcome(_ product: Product) async -> PurchaseOutcome {
        isPurchasing = true
        lastIssue = nil
        diagnosticMessage = nil
        defer { isPurchasing = false }

        let result: Product.PurchaseResult
        do {
            result = try await product.purchase()
        } catch {
            lastIssue = .purchaseFailed
            diagnosticMessage = String(describing: error)
            return .failed
        }

        switch result {
        case let .success(verification):
            if case let .verified(transaction) = verification {
                await transaction.finish()
                await refresh()
                // Make the verified purchase visible immediately even if the
                // current-entitlements sequence lags behind the purchase result.
                purchasedIDs.insert(transaction.productID)
                return .purchased
            }
            lastIssue = .verificationFailed
            return .verificationFailed
        case .userCancelled:
            return .cancelled
        case .pending:
            return .pending
        @unknown default:
            lastIssue = .purchaseFailed
            return .failed
        }
    }

    @discardableResult
    public func restore() async -> Bool {
        isRestoring = true
        lastIssue = nil
        diagnosticMessage = nil
        defer { isRestoring = false }

        do {
            try await AppStore.sync()
            await refresh()
            return isUnlocked
        } catch {
            lastIssue = .restoreFailed
            diagnosticMessage = String(describing: error)
            await refresh()
            return false
        }
    }

    public func refresh() async {
        var ids = Set<String>()
        for await entitlement in Transaction.currentEntitlements {
            if case let .verified(transaction) = entitlement {
                ids.insert(transaction.productID)
            }
        }
        purchasedIDs = ids
    }
}
