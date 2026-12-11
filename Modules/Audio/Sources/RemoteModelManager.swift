import Foundation

/// Coordinates durable store scanning, one background Range transfer, and the
/// observable state consumed by playback and SwiftUI.
@MainActor
public final class RemoteModelManager: RemoteModelManaging {
    public static let shared: RemoteModelManager = {
        let driver = BackgroundRemoteModelTransferDriver()
        do {
            let manifest = try RemoteModelManifestLoader.load(bundle: .main)
            return try RemoteModelManager(
                manifest: manifest,
                root: defaultRootDirectory(),
                transferDriver: driver,
                applicationIsActive: true
            )
        } catch {
            return RemoteModelManager(initializationFailure: error, transferDriver: driver)
        }
    }()

    public let state: ModelDownloadState
    public private(set) var readyDirectory: URL?
    public private(set) var isApplicationActive: Bool

    let manifest: RemoteModelManifest?
    let store: RemoteModelStore?
    let transferDriver: any RemoteModelTransferDriving
    private let initializationFailure: (any Error)?
    private let availableCapacity: @MainActor () -> Int64?
    let sleepBeforeRetry: @MainActor (Duration) async -> Void
    private let performance: AudioPerformanceRecorder

    var activeTransfer: RemoteModelTransferDescriptor?
    var modelDownloadInterval: AudioPerformanceInterval?
    var activeVerifiedBytes: Int64 = 0
    private var bootstrapping = false
    private var isReconfiguringTransfer = false
    var isDownloadAuthorized = true
    private var installationInspection: Task<Void, Never>?
    var retryCounts: [RemoteModelTransferDescriptor: Int] = [:]
    var connectivityRetryCounts: [RemoteModelTransferDescriptor: Int] = [:]
    var validationFailureCounts: [String: Int] = [:]
    var retryGeneration = 0
    var bootstrapStartedAt: Date?
    var transferStartedAt: [RemoteModelTransferDescriptor: Date] = [:]
    var shouldLogResumeSuccess = false
    var backgroundCompletion: (() -> Void)?
    var pendingCompletedTransferCount = 0
    var didFinishBackgroundEvents = false

    init(
        manifest: RemoteModelManifest,
        root: URL,
        transferDriver: any RemoteModelTransferDriving,
        applicationIsActive: Bool,
        availableCapacity: (@MainActor () -> Int64?)? = nil,
        sleepBeforeRetry: (@MainActor (Duration) async -> Void)? = nil,
        performance: AudioPerformanceRecorder = .shared
    ) throws {
        let manifest = try manifest.validated()
        self.manifest = manifest
        store = try RemoteModelStore(root: root, manifest: manifest)
        self.transferDriver = transferDriver
        initializationFailure = nil
        self.availableCapacity = availableCapacity ?? {
            Self.availableCapacity(at: root.deletingLastPathComponent())
        }
        self.sleepBeforeRetry = sleepBeforeRetry ?? { delay in
            if delay > .zero { try? await Task.sleep(for: delay) }
        }
        self.performance = performance
        isApplicationActive = applicationIsActive
        state = ModelDownloadState(totalBytes: manifest.installedSize)
        transferDriver.eventHandler = { [weak self] event in self?.handle(event) }
    }

    private init(
        initializationFailure: any Error,
        transferDriver: any RemoteModelTransferDriving
    ) {
        manifest = nil
        store = nil
        self.transferDriver = transferDriver
        self.initializationFailure = initializationFailure
        availableCapacity = { nil }
        sleepBeforeRetry = { delay in
            if delay > .zero { try? await Task.sleep(for: delay) }
        }
        performance = .shared
        isApplicationActive = true
        state = ModelDownloadState()
        transferDriver.eventHandler = { [weak self] event in self?.handle(event) }
    }

    /// Lets a consent-gated app reuse files from an earlier launch or build
    /// without starting network work on a fresh install.
    public func recognizeInstalledModel() async {
        guard state.phase == .notInstalled, let store, let manifest,
              let directory = try? await store.existingInstallation(),
              state.phase == .notInstalled else { return }
        publishReady(directory, manifest: manifest)
    }

    public func startIfNeeded() {
        if case .ready = state.phase { return }
        guard isDownloadAuthorized else {
            Task { [weak self] in await self?.inspectLocalInstallation() }
            return
        }
        guard !bootstrapping, activeTransfer == nil else { return }
        guard initializationFailure == nil, manifest != nil, store != nil else {
            state.transition(to: .failed(.manifest))
            AudioDiagnostics.remoteModel(
                "model_manifest_failed",
                release: "unknown",
                object: "manifest",
                result: "unavailable",
                failure: true
            )
            return
        }
        if modelDownloadInterval == nil {
            modelDownloadInterval = performance.begin(.modelDownload)
        }
        bootstrapping = true
        bootstrapStartedAt = Date()
        state.transition(to: .queued)
        AudioDiagnostics.remoteModel(
            "model_queued",
            release: manifest?.release ?? "unknown",
            object: "manifest",
            bytes: state.bytes,
            result: "queued"
        )
        Task { [weak self] in await self?.bootstrap() }
    }

    public func retry() {
        guard isDownloadAuthorized else {
            Task { [weak self] in await self?.inspectLocalInstallation() }
            return
        }
        guard state.canRetry || state.phase == .waitingForNetwork else { return }
        retryGeneration += 1
        retryCounts.removeAll()
        connectivityRetryCounts.removeAll()
        validationFailureCounts.removeAll()
        transferStartedAt.removeAll()
        activeTransfer = nil
        bootstrapping = false
        state.transition(to: .queued)
        startIfNeeded()
    }

    public func setAllowsCellularAccess(_ allowed: Bool) {
        transferDriver.allowsCellularAccess = allowed
        enableCellularForWaitingTransfer()
    }

    func enableCellularForWaitingTransfer() {
        guard transferDriver.allowsCellularAccess, state.phase == .waitingForNetwork,
              let transfer = activeTransfer, !isReconfiguringTransfer else { return }
        isReconfiguringTransfer = true
        Task { [weak self] in
            guard let self else { return }
            defer { self.isReconfiguringTransfer = false }
            guard await self.transferDriver.cancelWaitingWiFiOnlyTask(for: transfer),
                  self.activeTransfer == transfer else { return }
            // Reissue only the unverified chunk, under the newly allowed network policy.
            self.state.transition(to: .downloading, downloadedBytes: self.activeVerifiedBytes)
            self.startTransfer(transfer, downloadedBytes: self.activeVerifiedBytes, result: "network_policy_updated")
        }
    }

    /// Product-scoped consent gates every network entry, not just its UI.
    /// Other products may keep their existing outer consent controller.
    public func setDownloadAuthorization(_ allowed: Bool) {
        isDownloadAuthorized = allowed
        if !allowed {
            retryGeneration += 1
            (transferDriver as? any SuspendableRemoteModelTransferDriving)?.setSuspended(true)
        }
    }

    /// Inspects existing files and completes an interrupted local installation
    /// without restoring, resuming or creating URLSession tasks.
    public func inspectLocalInstallation() async {
        guard readyDirectory == nil, !bootstrapping, activeTransfer == nil else { return }
        if let installationInspection { await installationInspection.value; return }
        let task = Task { @MainActor [weak self] in
            guard let self else { return }
            guard let manifest = self.manifest, let store = self.store else {
                self.state.transition(to: .failed(.manifest))
                return
            }
            do {
                let scan = try await store.scan()
                guard self.readyDirectory == nil, !self.bootstrapping, self.activeTransfer == nil else { return }
                if scan.isReady, let directory = scan.installedDirectory {
                    self.publishReady(directory, manifest: manifest)
                } else if scan.verifiedBytes == manifest.installedSize,
                          let directory = try await store.installIfComplete() {
                    guard self.readyDirectory == nil, !self.bootstrapping, self.activeTransfer == nil else { return }
                    self.publishReady(directory, manifest: manifest)
                } else {
                    self.state.transition(to: self.state.phase, downloadedBytes: scan.verifiedBytes,
                        totalBytes: manifest.installedSize)
                }
            } catch { self.fail(error) }
        }
        installationInspection = task
        await task.value
        installationInspection = nil
    }

    public func setApplicationActive(_ active: Bool) {
        isApplicationActive = active
        state.notifyObservers()
    }

    public func registerBackgroundCompletion(
        identifier: String,
        completion: @escaping () -> Void
    ) {
        guard identifier == RemoteModelBackgroundSession.identifier else {
            completion()
            return
        }
        backgroundCompletion = completion
        startIfNeeded()
        finishBackgroundEventsIfPossible()
    }

    private func bootstrap() async {
        guard let manifest, let store else {
            bootstrapping = false
            state.transition(to: .failed(.manifest))
            finishModelDownloadMeasurement()
            return
        }
        do {
            let scan = try await store.scan()
            shouldLogResumeSuccess = scan.verifiedBytes > 0
            AudioDiagnostics.remoteModel(
                "model_bootstrap_started",
                release: manifest.release,
                object: "manifest",
                bytes: scan.verifiedBytes,
                result: scan.verifiedBytes > 0 ? "resume_scan" : "fresh_scan"
            )
            try await continueBootstrap(scan: scan, manifest: manifest)
        } catch {
            bootstrapping = false
            fail(error)
        }
    }

    private func continueBootstrap(
        scan: RemoteModelStoreState,
        manifest: RemoteModelManifest
    ) async throws {
        if scan.isReady, let directory = scan.installedDirectory {
            bootstrapping = false
            publishReady(directory, manifest: manifest)
            return
        }

        let restored = await transferDriver.restoredTransfers()
        guard isDownloadAuthorized else {
            bootstrapping = false
            state.transition(to: .notInstalled, downloadedBytes: scan.verifiedBytes)
            finishModelDownloadMeasurement()
            return
        }
        guard hasCapacity(for: scan, manifest: manifest, restored: restored) else { return }
        (transferDriver as? any SuspendableRemoteModelTransferDriving)?.setSuspended(false)
        if restoreTransfer(from: restored, scan: scan, manifest: manifest) { return }

        cancelTransfers(restored)
        bootstrapping = false
        try await scheduleNext(from: scan)
    }

    private func hasCapacity(
        for scan: RemoteModelStoreState,
        manifest: RemoteModelManifest,
        restored: [RemoteModelRestoredTransfer]
    ) -> Bool {
        let requiredCapacity = Self.requiredCapacity(
            installedSize: manifest.installedSize,
            verifiedBytes: scan.verifiedBytes
        )
        let capacity = availableCapacity()
        guard let requiredCapacity,
              capacity.map({ $0 >= requiredCapacity }) != false
        else {
            cancelTransfers(restored)
            bootstrapping = false
            state.transition(to: .failed(.insufficientStorage))
            finishModelDownloadMeasurement()
            AudioDiagnostics.remoteModel(
                "model_storage_insufficient",
                release: manifest.release,
                object: "all",
                bytes: requiredCapacity ?? manifest.installedSize,
                availableBytes: capacity ?? -1,
                result: "insufficient_storage",
                failure: true
            )
            return false
        }
        return true
    }

    private func restoreTransfer(
        from restored: [RemoteModelRestoredTransfer],
        scan: RemoteModelStoreState,
        manifest: RemoteModelManifest
    ) -> Bool {
        let missing = allDescriptors(manifest: manifest).filter {
            !scan.completedChunks.contains(
                RemoteModelChunkID(fileName: $0.fileName, index: $0.chunkIndex)
            )
        }
        guard let first = restored.first(where: { missing.contains($0.descriptor) }) else {
            return false
        }
        cancelTransfers(
            restored.filter { $0.taskIdentifier != first.taskIdentifier }
        )
        activeTransfer = first.descriptor
        activeVerifiedBytes = scan.verifiedBytes
        transferStartedAt[first.descriptor] = Date()
        shouldLogResumeSuccess = true
        bootstrapping = false
        let downloadedBytes = scan.verifiedBytes + min(first.bytesReceived, first.descriptor.size)
        state.transition(
            to: .downloading,
            downloadedBytes: downloadedBytes,
            totalBytes: manifest.installedSize
        )
        AudioDiagnostics.remoteModel(
            "model_transfer_restored",
            release: manifest.release,
            object: objectName(for: first.descriptor),
            bytes: downloadedBytes,
            result: "reattached"
        )
        return true
    }

    private func cancelTransfers(_ transfers: [RemoteModelRestoredTransfer]) {
        for transfer in transfers {
            transferDriver.cancel(taskIdentifier: transfer.taskIdentifier)
        }
    }

    func scheduleNext(from knownState: RemoteModelStoreState? = nil) async throws {
        guard let manifest, let store else {
            throw RemoteModelManifestLoader.LoaderError.missingResource("manifest")
        }
        let scan: RemoteModelStoreState = if let knownState {
            knownState
        } else {
            try await store.scan()
        }
        if scan.isReady, let directory = scan.installedDirectory {
            publishReady(directory, manifest: manifest)
            return
        }
        guard isDownloadAuthorized else {
            activeTransfer = nil
            state.transition(to: .notInstalled, downloadedBytes: scan.verifiedBytes)
            finishModelDownloadMeasurement()
            return
        }
        (transferDriver as? any SuspendableRemoteModelTransferDriving)?.setSuspended(false)
        let descriptors = allDescriptors(manifest: manifest)
        if let next = descriptors.first(where: {
            !scan.completedChunks.contains(
                RemoteModelChunkID(fileName: $0.fileName, index: $0.chunkIndex)
            )
        }) {
            activeTransfer = next
            activeVerifiedBytes = scan.verifiedBytes
            state.transition(
                to: .downloading,
                downloadedBytes: scan.verifiedBytes,
                totalBytes: manifest.installedSize
            )
            startTransfer(next, downloadedBytes: scan.verifiedBytes, result: "started")
            return
        }

        state.transition(
            to: .verifying,
            downloadedBytes: manifest.installedSize,
            totalBytes: manifest.installedSize
        )
        guard let directory = try await store.installIfComplete() else {
            throw RemoteModelStore.StoreError.fileSizeMismatch(
                fileName: "installation",
                expected: manifest.installedSize,
                actual: scan.verifiedBytes
            )
        }
        for file in manifest.files {
            AudioDiagnostics.remoteModel(
                "model_file_verified",
                release: manifest.release,
                object: file.object,
                bytes: file.size,
                result: "hash_passed"
            )
        }
        publishReady(directory, manifest: manifest)
    }

    private func publishReady(_ directory: URL, manifest: RemoteModelManifest) {
        finishModelDownloadMeasurement()
        readyDirectory = directory
        activeTransfer = nil
        state.transition(
            to: .ready,
            downloadedBytes: manifest.installedSize,
            totalBytes: manifest.installedSize
        )
        AudioDiagnostics.remoteModel(
            "model_ready",
            release: manifest.release,
            object: "all",
            bytes: manifest.installedSize,
            durationMilliseconds: elapsedMilliseconds(since: bootstrapStartedAt),
            result: "ready"
        )
    }
}
