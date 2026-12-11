import Foundation
import Testing
@testable import DaodejingReader

@Suite("Read-only sandbox StoreKit evidence")
struct SandboxStoreKitQATests {
    private let key = String(repeating: "a", count: 32)
    private let sku = "com.rockhammerlabs.daodejing.fullaccess"

    @Test("Only an explicit well-formed QA launch argument opts in")
    func argumentIsOptIn() {
        let flag = "--changdao-sandbox-qa="
        #expect(SandboxStoreKitQA.operatorKey(arguments: ["App", flag + key]) == key)
        for args in [[], [flag], [flag + key.uppercased()], [flag + key, flag + key],
                     [flag + String(repeating: "0", count: 32)], [flag + "secret"]] {
            #expect(SandboxStoreKitQA.operatorKey(arguments: args) == nil)
        }
    }

    @Test("A sandbox snapshot scopes to the exact SKU and counts unfinished separately")
    func countsScoped() throws {
        let target = SandboxStoreKitQA.Entry(productID: sku, verifiedSandbox: true, originalID: 123456789)
        let unrelated = SandboxStoreKitQA.Entry(productID: "com.example.other", verifiedSandbox: false, originalID: 1)
        let snapshot = SandboxStoreKitQA.project(appVerifiedSandbox: true, version: "1.1.0", build: "7",
                                                 key: key, active: [target, unrelated], unfinished: [unrelated])
        #expect(snapshot.status == "sandbox-verified")
        #expect(snapshot.productID == sku)
        #expect(snapshot.activeEntitlementCount == 1)
        #expect(snapshot.unfinishedCount == 0)
        let proof = try #require(snapshot.entitlementProof)
        #expect(proof.count == 64)
        let serialized = try String(decoding: JSONEncoder().encode(snapshot), as: UTF8.self)
        #expect(!serialized.contains("123456789"))
        #expect(!serialized.contains(key))
        #expect(!serialized.contains("com.example.other"))
        let unfinished = SandboxStoreKitQA.project(appVerifiedSandbox: true, version: "1.1.0", build: "7",
                                                   key: key, active: [target], unfinished: [target])
        #expect(unfinished.unfinishedCount == 1)
        #expect(unfinished.entitlementProof == proof)
    }

    @Test("Unverified or non-sandbox entries cannot be reported as zero unfinished")
    func blocksMixedEnvironment() {
        let target = SandboxStoreKitQA.Entry(productID: sku, verifiedSandbox: false, originalID: 123456789)
        for snapshot in [
            SandboxStoreKitQA.project(appVerifiedSandbox: false, version: "1.1.0", build: "7",
                                       key: key, active: [], unfinished: []),
            SandboxStoreKitQA.project(appVerifiedSandbox: true, version: "1.1.0", build: "7",
                                       key: key, active: [], unfinished: [target]),
        ] {
            #expect(snapshot.status == "environment-or-verification-not-proven")
            #expect(snapshot.activeEntitlementCount == nil)
            #expect(snapshot.unfinishedCount == nil)
            #expect(snapshot.entitlementProof == nil)
        }
    }

    @Test("The evidence fingerprint links the same entitlement only within one operator run")
    func fingerprintScoped() {
        func sample(_ id: UInt64, _ key: String) -> SandboxStoreKitQA.Snapshot {
            SandboxStoreKitQA.project(appVerifiedSandbox: true, version: "1.1.0", build: "7", key: key,
                                      active: [.init(productID: sku, verifiedSandbox: true, originalID: id)], unfinished: [])
        }
        #expect(sample(42, key).entitlementProof == sample(42, key).entitlementProof)
        #expect(sample(42, key).entitlementProof != sample(43, key).entitlementProof)
        #expect(sample(42, key).entitlementProof != sample(42, String(repeating: "b", count: 32)).entitlementProof)
    }
}
