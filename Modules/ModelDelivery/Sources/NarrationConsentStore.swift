import Foundation
import ProductContracts

@MainActor
public protocol NarrationConsentStoring: AnyObject {
    func state(for key: NarrationConsentKey) -> NarrationConsentState
    func set(_ state: NarrationConsentState, for key: NarrationConsentKey)
    func removeState(for key: NarrationConsentKey)
}

@MainActor
public final class UserDefaultsNarrationConsentStore: NarrationConsentStoring {
    private let defaults: UserDefaults
    private let namespace: String

    public init(defaults: UserDefaults = .standard, namespace: String) {
        self.defaults = defaults
        self.namespace = namespace
    }

    public func state(for key: NarrationConsentKey) -> NarrationConsentState {
        guard let rawValue = defaults.string(forKey: storageKey(for: key)) else {
            return .notDecided
        }
        return NarrationConsentState(rawValue: rawValue) ?? .notDecided
    }

    public func set(_ state: NarrationConsentState, for key: NarrationConsentKey) {
        defaults.set(state.rawValue, forKey: storageKey(for: key))
    }

    public func removeState(for key: NarrationConsentKey) {
        defaults.removeObject(forKey: storageKey(for: key))
    }

    private func storageKey(for key: NarrationConsentKey) -> String {
        [
            namespace,
            "narration-consent",
            key.resourcePackID.rawValue,
            key.modelRelease,
            String(key.installedSize),
        ].joined(separator: ".")
    }
}

@MainActor
public final class NarrationConsentController {
    public let key: NarrationConsentKey
    private let store: any NarrationConsentStoring

    public init(key: NarrationConsentKey, store: any NarrationConsentStoring) {
        self.key = key
        self.store = store
    }

    public var state: NarrationConsentState {
        store.state(for: key)
    }

    @discardableResult
    public func action(
        for trigger: NarrationPreparationTrigger,
        network: NarrationNetwork,
        isReady: Bool
    ) -> NarrationPreparationAction {
        NarrationPreparationPolicy.action(
            consent: state,
            trigger: trigger,
            network: network,
            isReady: isReady
        )
    }

    public func approveWiFi() {
        store.set(.wifiApproved, for: key)
    }

    public func approveCellular() {
        store.set(.cellularApproved, for: key)
    }

    public func deferPreparation() {
        store.set(.deferred, for: key)
    }

    public func reset() {
        store.removeState(for: key)
    }
}
