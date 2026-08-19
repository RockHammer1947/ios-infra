import Foundation
import ProductContracts
import Testing
@testable import ModelDelivery

@MainActor
@Suite("Narration consent persistence")
struct NarrationConsentStoreTests {
    @Test("Consent is scoped to exact pack, release, and installed size")
    func consentIsVersionScoped() throws {
        let suite = "NarrationConsentStoreTests.\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let store = UserDefaultsNarrationConsentStore(defaults: defaults, namespace: "zhuangzi")
        let first = try key(release: "v1", bytes: 100)
        let replacement = try key(release: "v2", bytes: 120)

        store.set(.wifiApproved, for: first)

        #expect(store.state(for: first) == .wifiApproved)
        #expect(store.state(for: replacement) == .notDecided)
    }

    @Test("Controller persists defer and explicit cellular approval")
    func controllerTransitions() throws {
        let suite = "NarrationConsentStoreTests.\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let store = UserDefaultsNarrationConsentStore(defaults: defaults, namespace: "zhuangzi")
        let controller = try NarrationConsentController(key: key(), store: store)

        controller.deferPreparation()
        #expect(controller.state == .deferred)
        #expect(controller.action(for: .appLaunch, network: .wifi, isReady: false) == .idle)
        #expect(controller.action(for: .listenIntent, network: .wifi, isReady: false) == .showInitialDisclosure)

        controller.approveCellular()
        #expect(controller.action(for: .resume, network: .cellular, isReady: false) == .startOrResume)
    }

    private func key(release: String = "v1", bytes: Int64 = 100) throws -> NarrationConsentKey {
        try NarrationConsentKey(
            resourcePackID: ResourcePackID(validating: "base-narration"),
            modelRelease: release,
            installedSize: bytes
        )
    }
}
