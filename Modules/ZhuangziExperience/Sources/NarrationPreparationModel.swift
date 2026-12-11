import Audio
import Foundation
import ModelDelivery
import Network
import Observation
import ProductContracts

enum NarrationPreparationPrompt: String, Identifiable {
    case initialWiFi
    case initialCellular
    case initialOffline
    case cellularUpgrade

    var id: String { rawValue }
}

@MainActor
@Observable
final class NarrationPreparationModel {
    private(set) var network: NarrationNetwork = .offline
    var prompt: NarrationPreparationPrompt?
    private(set) var isPreparationRequested = false
    private(set) var message: String?
    private(set) var consentState: NarrationConsentState

    @ObservationIgnored private let manager: any RemoteModelManaging
    @ObservationIgnored private let consent: NarrationConsentController
    @ObservationIgnored private let monitor: NWPathMonitor
    @ObservationIgnored private let monitorQueue = DispatchQueue(
        label: "com.rockhammerlabs.zhuangzi.narration-network"
    )

    init(
        manager: any RemoteModelManaging = RemoteModelManager.shared,
        defaults: UserDefaults = .standard,
        bundle: Bundle = .main,
        monitor: NWPathMonitor = NWPathMonitor()
    ) {
        self.manager = manager
        self.monitor = monitor
        let consent = Self.makeConsent(defaults: defaults, bundle: bundle)
        self.consent = consent
        consentState = consent.state
        monitor.pathUpdateHandler = { [weak self] path in
            let nextNetwork = Self.network(from: path)
            Task { @MainActor [weak self] in
                self?.networkDidChange(nextNetwork)
            }
        }
        monitor.start(queue: monitorQueue)
    }

    deinit {
        monitor.cancel()
    }

    var downloadState: ModelDownloadState { manager.state }

    var statusText: String {
        if isReady { return "Narration ready" }
        if !hasApproval {
            return "Not prepared"
        }
        if manager.state.canRetry { return manager.state.statusText }
        if isWaitingForWiFi { return "Waiting for Wi-Fi" }
        if !isPreparationRequested, manager.state.phase == .notInstalled { return "Ready to download" }
        return message ?? manager.state.statusText
    }

    var hasApproval: Bool { consentState == .wifiApproved || consentState == .cellularApproved }

    var isWaitingForWiFi: Bool {
        !isReady && consentState == .wifiApproved && network != .wifi
    }

    var isReady: Bool {
        if case .ready = manager.state.phase { return true }
        return false
    }

    var downloadSizeText: String {
        guard consent.key.installedSize > 0 else { return "" }
        // The approved edition transfers an asset pack once, before it can be used offline.
        return ByteCountFormatter.string(
            fromByteCount: consent.key.installedSize,
            countStyle: .file
        )
    }

    func recognizeInstalledModel() async {
        await (manager as? RemoteModelManager)?.recognizeInstalledModel()
    }

    static func configureTransfer(_ manager: any RemoteModelManaging) {
        let consent = makeConsent(defaults: .standard, bundle: .main)
        manager.setAllowsCellularAccess(consent.state == .cellularApproved)
    }

    func requestPreparation(trigger: NarrationPreparationTrigger) {
        isPreparationRequested = true
        message = nil
        apply(consent.action(for: trigger, network: network, isReady: isReady), mayPrompt: true)
    }

    func approveWiFiOnly() {
        consent.approveWiFi()
        consentState = consent.state
        manager.setAllowsCellularAccess(false)
        prompt = nil
        resumeIfAllowed()
    }

    func approveCellular() {
        consent.approveCellular()
        consentState = consent.state
        manager.setAllowsCellularAccess(true)
        prompt = nil
        resumeIfAllowed()
    }

    func deferPreparation() {
        if prompt != .cellularUpgrade { consent.deferPreparation() }
        consentState = consent.state
        prompt = nil
        isPreparationRequested = false
        message = nil
    }

    private func networkDidChange(_ nextNetwork: NarrationNetwork) {
        guard network != nextNetwork else { return }
        network = nextNetwork
        guard hasApproval, isPreparationRequested, prompt == nil else { return }
        resumeIfAllowed()
    }

    private func resumeIfAllowed() {
        message = nil
        apply(consent.action(for: .resume, network: network, isReady: isReady), mayPrompt: false)
    }

    private func apply(_ action: NarrationPreparationAction, mayPrompt: Bool) {
        switch action {
        case .idle:
            break
        case .ready:
            message = "Narration is ready."
        case .showInitialDisclosure:
            prompt = switch network {
            case .wifi: .initialWiFi
            case .cellular: .initialCellular
            case .offline: .initialOffline
            }
        case .startOrResume:
            manager.setAllowsCellularAccess(consentState == .cellularApproved)
            if manager.state.canRetry {
                if mayPrompt { manager.retry() }
            } else {
                manager.startIfNeeded()
            }
        case .pauseForCellularConsent:
            message = "Waiting for Wi-Fi"
            if mayPrompt { prompt = .cellularUpgrade }
        case .waitForNetwork:
            message = isWaitingForWiFi ? "Waiting for Wi-Fi" : "Waiting for a connection"
        }
    }

    private static func makeConsent(defaults: UserDefaults, bundle: Bundle) -> NarrationConsentController {
        let manifest = try? RemoteModelManifestLoader.load(bundle: bundle)
        return NarrationConsentController(
            key: NarrationConsentKey(
                resourcePackID: resourcePackID,
                modelRelease: manifest?.release ?? "manifest-unavailable",
                installedSize: manifest?.installedSize ?? 0
            ),
            store: UserDefaultsNarrationConsentStore(defaults: defaults, namespace: "zhuangzi")
        )
    }

    private static var resourcePackID: ResourcePackID {
        do {
            return try ResourcePackID(validating: "base-narration")
        } catch {
            preconditionFailure("The signed product resource pack identifier is invalid.")
        }
    }

    private nonisolated static func network(from path: NWPath) -> NarrationNetwork {
        guard path.status == .satisfied else { return .offline }
        return path.isExpensive || path.usesInterfaceType(.cellular) ? .cellular : .wifi
    }
}
