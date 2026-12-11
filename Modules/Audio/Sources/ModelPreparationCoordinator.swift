import Foundation
import ModelDelivery
import Observation
import ProductContracts

public struct ModelPreparationConsent: Identifiable, Equatable, Sendable {
    public let id: UUID
    public let additionalBytes: Int64
    public let totalBytes: Int64
    public let purpose: ModelPreparationPurpose
}

/// Adds durable, version/size-scoped user approval around the on-device voice
/// downloader. Inspecting installed files is separate from permission to fetch.
/// Cancelling a play intent never cancels a previously approved transfer.
@MainActor
@Observable
public final class ModelPreparationCoordinator: RemoteModelManaging {
    public private(set) var consent: ModelPreparationConsent?
    public var isPreparationDeferred: Bool { deferredPurposes.contains(requestPurpose) }
    public var state: ModelDownloadState { manager.state }
    public var readyDirectory: URL? { manager.readyDirectory }
    public var isApplicationActive: Bool { manager.isApplicationActive }
    public var isPreparationApproved: Bool {
        [.wifiApproved, .cellularApproved].contains(approval.state)
    }

    @ObservationIgnored private let manager: any RemoteModelManaging
    @ObservationIgnored private let approval: NarrationConsentController
    @ObservationIgnored private let installedSize: Int64
    @ObservationIgnored private var generation = 0
    @ObservationIgnored private var checkingIntent = false
    @ObservationIgnored private var requestPurpose: ModelPreparationPurpose = .reading
    @ObservationIgnored private var deferredPurposes = Set<ModelPreparationPurpose>()

    public init(manager: any RemoteModelManaging, defaults: UserDefaults = .standard,
                namespace: String, resourcePackID: String, release: String, installedSize: Int64) {
        guard let resource = try? ResourcePackID(validating: resourcePackID), installedSize >= 0 else {
            preconditionFailure("Invalid signed narration resource identity")
        }
        self.manager = manager
        self.installedSize = installedSize
        approval = NarrationConsentController(key: .init(resourcePackID: resource,
            modelRelease: release, installedSize: installedSize),
            store: UserDefaultsNarrationConsentStore(defaults: defaults, namespace: namespace))
        // Hold restored tasks until the persisted network choice has been read
        // and the existing local installation inspected.
        manager.setDownloadAuthorization(false)
    }

    public func inspectLocalInstallation() async { await manager.inspectLocalInstallation() }

    /// Startup never shows a prompt or infers consent from Wi-Fi connectivity.
    public func restoreIfAuthorized() async {
        await manager.inspectLocalInstallation()
        guard state.phase != .ready, isPreparationApproved else { return }
        beginAuthorizedPreparation()
    }

    /// The facade invokes this only after an explicit listen/preview intent.
    public func startIfNeeded() {
        requestPreparation(for: requestPurpose)
    }

    public func requestPreparation(for purpose: ModelPreparationPurpose) {
        if requestPurpose != purpose { deferredPurposes.insert(requestPurpose) }
        requestPurpose = purpose
        deferredPurposes.remove(purpose)
        generation += 1
        let token = generation
        checkingIntent = true
        consent = nil
        state.notifyObservers()
        Task { @MainActor [weak self] in
            guard let self else { return }
            await self.manager.inspectLocalInstallation()
            guard token == self.generation else { return }
            self.checkingIntent = false
            if self.state.phase == .ready { self.consent = nil; return }
            guard self.installedSize > 0 else { return }
            if self.isPreparationApproved { self.beginAuthorizedPreparation() }
            else {
                // Only the local inspection's bytes are known to be
                // verified. A stale in-flight progress value cannot shrink a
                // fresh size disclosure.
                let verified = self.state.phase == .notInstalled ? self.state.bytes : 0
                self.consent = ModelPreparationConsent(id: UUID(),
                    additionalBytes: max(0, self.installedSize - verified), totalBytes: self.installedSize,
                    purpose: purpose)
            }
        }
    }

    @discardableResult
    public func confirmPreparation(id: UUID, allowsCellularAccess: Bool) -> Bool {
        guard consent?.id == id else { return false }
        if allowsCellularAccess { approval.approveCellular() }
        else { approval.approveWiFi() }
        consent = nil
        deferredPurposes.remove(requestPurpose)
        beginAuthorizedPreparation()
        return true
    }

    public func deferPreparation() {
        guard consent != nil || checkingIntent else { return }
        if !isPreparationApproved { approval.deferPreparation() }
        cancelPreparationIntent()
    }

    public func deferPreparation(id: UUID) {
        guard consent?.id == id else { return }
        deferPreparation()
    }

    public func cancelPreparationIntent() {
        guard consent != nil || checkingIntent else { return }
        generation += 1
        checkingIntent = false
        consent = nil
        deferredPurposes.insert(requestPurpose)
        state.notifyObservers()
    }

    public func cancelPreparationIntent(for purpose: ModelPreparationPurpose) {
        guard requestPurpose == purpose else { return }
        cancelPreparationIntent()
    }

    public func isPreparationDeferred(for purpose: ModelPreparationPurpose) -> Bool {
        deferredPurposes.contains(purpose)
    }

    public func retry() { startIfNeeded() }

    public func setAllowsCellularAccess(_ allowed: Bool) {
        // A transport preference setter is not a new grant of consent.
        manager.setAllowsCellularAccess(allowed && approval.state == .cellularApproved)
    }

    public func setDownloadAuthorization(_ allowed: Bool) {
        // Lower layers may hold transfers, but cannot grant themselves a
        // permission the reader has not recorded for this resource version.
        manager.setDownloadAuthorization(allowed && isPreparationApproved)
    }

    private func beginAuthorizedPreparation() {
        guard isPreparationApproved else { return }
        manager.setAllowsCellularAccess(approval.state == .cellularApproved)
        manager.setDownloadAuthorization(true)
        if state.canRetry { manager.retry() }
        else { manager.startIfNeeded() }
    }
}
