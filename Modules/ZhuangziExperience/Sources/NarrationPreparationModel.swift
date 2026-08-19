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
        let manifest = try? RemoteModelManifestLoader.load(bundle: bundle)
        consent = NarrationConsentController(
            key: NarrationConsentKey(
                resourcePackID: Self.resourcePackID,
                modelRelease: manifest?.release ?? "manifest-unavailable",
                installedSize: manifest?.installedSize ?? 0
            ),
            store: UserDefaultsNarrationConsentStore(defaults: defaults, namespace: "zhuangzi")
        )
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
        if consent.state == .notDecided || consent.state == .deferred {
            return "Not prepared"
        }
        return manager.state.statusText
    }

    var isReady: Bool {
        if case .ready = manager.state.phase { return true }
        return false
    }

    var downloadSizeText: String {
        ByteCountFormatter.string(
            fromByteCount: consent.key.installedSize,
            countStyle: .file
        )
    }

    func requestPreparation(trigger: NarrationPreparationTrigger) {
        isPreparationRequested = true
        message = nil
        apply(consent.action(for: trigger, network: network, isReady: isReady))
    }

    func approveWiFiOnly() {
        consent.approveWiFi()
        manager.setAllowsCellularAccess(false)
        prompt = nil
        if network == .wifi {
            manager.startIfNeeded()
        } else {
            message = "Narration will begin preparing when Wi-Fi is available."
        }
    }

    func approveCellular() {
        consent.approveCellular()
        manager.setAllowsCellularAccess(true)
        prompt = nil
        if network == .offline {
            message = "Narration will begin preparing when a network is available."
        } else {
            manager.startIfNeeded()
        }
    }

    func deferPreparation() {
        consent.deferPreparation()
        prompt = nil
        isPreparationRequested = false
        message = nil
    }

    func retry() {
        manager.retry()
    }

    private func networkDidChange(_ nextNetwork: NarrationNetwork) {
        network = nextNetwork
        guard isPreparationRequested else { return }
        apply(consent.action(for: .resume, network: nextNetwork, isReady: isReady))
    }

    private func apply(_ action: NarrationPreparationAction) {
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
            manager.setAllowsCellularAccess(consent.state == .cellularApproved)
            manager.startIfNeeded()
        case .pauseForCellularConsent:
            prompt = .cellularUpgrade
        case .waitForNetwork:
            message = "Waiting for a network connection."
        }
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
