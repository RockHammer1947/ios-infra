import CryptoKit
import Foundation
import ReaderFeature
import StoreKit

/// Device operator diagnostics only. No checkout, sync, transaction finish, or network upload.
enum SandboxStoreKitQA {
    private static let flag = "--changdao-sandbox-qa="
    static let bundleID = "com.rockhammerlabs.daodejing"

    struct Entry {
        let productID: String
        let verifiedSandbox: Bool
        let originalID: UInt64
    }

    struct Snapshot: Encodable, Equatable {
        let bundleID: String
        let version: String
        let build: String
        let productID: String
        let status: String
        let activeEntitlementCount: Int?
        let unfinishedCount: Int?
        let entitlementProof: String?
    }

    static func operatorKey(arguments: [String]) -> String? {
        let requests = arguments.filter { $0.hasPrefix(flag) }
        guard requests.count == 1, let argument = requests.first else { return nil }
        let key = argument.dropFirst(flag.count)
        guard key.utf8.count == 32,
              key.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
              key.contains(where: { $0 != "0" })
        else { return nil }
        return String(key)
    }

    static func project(
        appVerifiedSandbox: Bool,
        version: String,
        build: String,
        key: String,
        active: [Entry],
        unfinished: [Entry]
    ) -> Snapshot {
        let sku = ReaderProducts.fullAccess
        let owned = active.filter { $0.productID == sku }
        let pending = unfinished.filter { $0.productID == sku }
        let trusted = appVerifiedSandbox && (owned + pending).allSatisfy(\.verifiedSandbox)
        let proof: String?
        if trusted, owned.count == 1, let id = owned.first?.originalID {
            let secret = SymmetricKey(data: Data(key.utf8))
            let message = Data("changdao-storekit-qa-v1:\(sku):\(id)".utf8)
            proof = HMAC<SHA256>.authenticationCode(for: message, using: secret)
                .map { String(format: "%02x", $0) }.joined()
        } else {
            proof = nil
        }
        return Snapshot(bundleID: bundleID, version: version, build: build, productID: sku,
                        status: trusted ? "sandbox-verified" : "environment-or-verification-not-proven",
                        activeEntitlementCount: trusted ? owned.count : nil,
                        unfinishedCount: trusted ? pending.count : nil, entitlementProof: proof)
    }

    @MainActor
    static func onActivation() {
        #if os(iOS) && !targetEnvironment(simulator)
        guard let key = operatorKey(arguments: ProcessInfo.processInfo.arguments),
              Bundle.main.bundleIdentifier == bundleID,
              let version = Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String,
              let build = Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String,
              !running
        else { return }
        running = true
        Task { @MainActor in
            defer { running = false }
            var active: [Entry] = []
            var unfinished: [Entry] = []
            var verifiedSandbox = false
            if let result = try? await AppTransaction.shared, case let .verified(transaction) = result,
               transaction.bundleID == bundleID, transaction.environment == .sandbox {
                verifiedSandbox = true
                for await transaction in Transaction.currentEntitlements {
                    if let entry = entry(transaction) { active.append(entry) }
                }
                for await transaction in Transaction.unfinished {
                    if let entry = entry(transaction) { unfinished.append(entry) }
                }
            }
            let snapshot = project(appVerifiedSandbox: verifiedSandbox, version: version, build: build,
                                   key: key, active: active, unfinished: unfinished)
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys]
            if let bytes = try? encoder.encode(snapshot), let line = String(data: bytes, encoding: .utf8) {
                print("CHANGDAO_STOREKIT_QA \(line)")
            }
        }
        #endif
    }

    #if os(iOS) && !targetEnvironment(simulator)
    @MainActor private static var running = false

    private static func entry(_ result: VerificationResult<Transaction>) -> Entry? {
        switch result {
        case let .verified(value) where value.productID == ReaderProducts.fullAccess:
            return Entry(productID: value.productID, verifiedSandbox: value.environment == .sandbox,
                         originalID: value.originalID)
        case let .unverified(value, _) where value.productID == ReaderProducts.fullAccess:
            return Entry(productID: value.productID, verifiedSandbox: false, originalID: 0)
        default:
            return nil
        }
    }
    #endif
}
