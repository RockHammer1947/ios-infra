import Foundation
import Observation

public enum NarrationDownloadPhase: Equatable, Sendable {
    case notRequested, preparing, downloading, paused, waitingForNetwork, verifying, ready, failed
}

public enum NarrationDownloadFailure: Error, Equatable, Sendable {
    case manifest, storage, integrity, network, busy, consentChanged
    case server(Int)
}

public struct PreparedNarrationReading: Sendable {
    public let asset: ChapterNarrationAsset
    public let audioURL: URL
    public let timelineURL: URL
}

public struct NarrationDownloadStatus: Equatable, Sendable {
    public let phase: NarrationDownloadPhase
    public let downloadedBytes: Int64
    public let totalBytes: Int64
    public let pendingFiles: Int
    public var progress: Double? { totalBytes > 0 ? min(1, Double(downloadedBytes) / Double(totalBytes)) : nil }
}

/// A separate background session for immutable, prerecorded narration assets.
/// Nothing downloads until a request is explicitly accepted; persisted accepted
/// requests can resume after relaunch, without spending a new trial allowance.
@MainActor
@Observable
public final class RecordedNarrationDownloads {
    public private(set) var phase: NarrationDownloadPhase = .notRequested
    public private(set) var failure: NarrationDownloadFailure?
    public private(set) var downloadedBytes: Int64 = 0
    public private(set) var totalBytes: Int64 = 0
    public private(set) var pendingFileCount = 0
    public private(set) var completedAssetRevision = 0
    public let backgroundSessionIdentifier: String
    public var progress: Double? {
        totalBytes > 0 ? min(1, Double(downloadedBytes) / Double(totalBytes)) : nil
    }

    struct RegisteredFile: Sendable {
        let file: NarrationAssetFile
        let baseURL: URL
    }
    struct PendingFile: Codable, Equatable {
        let hash: String
        var cellular: Bool
    }
    struct Journal: Codable {
        var schemaVersion = 1
        var paused = false
        var owners: [String: Set<String>] = [:]
        var pending: [PendingFile] = []
    }

    @ObservationIgnored let catalog: [String: RecordedNarrationManifest]
    @ObservationIgnored let files: [String: RegisteredFile]
    @ObservationIgnored let cache: RecordedNarrationAssetCache
    @ObservationIgnored let driver: any SuspendableRemoteModelTransferDriving
    @ObservationIgnored let root: URL
    @ObservationIgnored let availableCapacity: @MainActor () -> Int64?
    @ObservationIgnored let retryDelay: @MainActor (Double) async -> Void
    @ObservationIgnored var journal: Journal
    @ObservationIgnored var verified: [String: Int64] = [:]
    @ObservationIgnored var active: RemoteModelTransferDescriptor?
    @ObservationIgnored var activeIsForeground = false
    @ObservationIgnored var activeReceived: Int64 = 0
    @ObservationIgnored var restored = false
    @ObservationIgnored var restoring = false
    @ObservationIgnored var pumping = false
    @ObservationIgnored var needsPump = false
    @ObservationIgnored var processing: [RemoteModelTransferDescriptor: Task<Void, Never>] = [:]
    @ObservationIgnored var networkRetries: [String: Int] = [:]
    @ObservationIgnored var integrityRetries: [String: Int] = [:]
    @ObservationIgnored var retryTokens: [String: UUID] = [:]
    @ObservationIgnored var pendingDiskEvents = 0
    @ObservationIgnored var finishedBackgroundEvents = false
    @ObservationIgnored var backgroundCompletions: [() -> Void] = []
    @ObservationIgnored var observers: [UUID: @MainActor () -> Void] = [:]
    @ObservationIgnored var removing = Set<String>()
    @ObservationIgnored let requiresCurrentAccess: Bool
    @ObservationIgnored var currentAccess: Set<Int>?
    @ObservationIgnored private var allowedHashes: [String: Set<String>] = [:]
    @ObservationIgnored var cancellingTransfer = false
    @ObservationIgnored private var playbackPriority: [String] = []
    @ObservationIgnored private var playbackApplicationActive = true

    public convenience init(catalog: [RecordedNarrationManifest], root: URL) throws {
        try self.init(catalog: catalog, root: root, bundledAssets: [:])
    }

    convenience init(catalog: [RecordedNarrationManifest], root: URL, bundledAssets: [String: URL]) throws {
        let identifier = "\(Bundle.main.bundleIdentifier ?? "com.rockhammerlabs.classics").recorded-narration-download"
        try self.init(catalog: catalog, root: root,
            driver: BackgroundRemoteModelTransferDriver(sessionIdentifier: identifier),
            sessionIdentifier: identifier, requiresCurrentAccess: true, bundledAssets: bundledAssets, availableCapacity: {
                let values = try? root.resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey, .volumeAvailableCapacityKey])
                return values?.volumeAvailableCapacityForImportantUsage
                    ?? values?.volumeAvailableCapacity.map(Int64.init)
            })
    }

    init(catalog: [RecordedNarrationManifest], root: URL,
         driver: any SuspendableRemoteModelTransferDriving,
         sessionIdentifier: String = "com.rockhammerlabs.tests.recorded-narration-download",
         requiresCurrentAccess: Bool = false,
         bundledAssets: [String: URL] = [:],
         availableCapacity: @escaping @MainActor () -> Int64?,
         retryDelay: @escaping @MainActor (Double) async -> Void = { seconds in
             do { try await Task.sleep(for: .seconds(seconds)) } catch { }
         }) throws {
        var editions: [String: RecordedNarrationManifest] = [:]
        var registered: [String: RegisteredFile] = [:]
        for manifest in catalog {
            try manifest.validate()
            guard editions[manifest.locale] == nil else { throw NarrationAssetError.invalidManifest }
            editions[manifest.locale] = manifest
            for file in manifest.assets.flatMap({ [$0.audio, $0.timeline] }) {
                if let existing = registered[file.sha256] {
                    guard existing.file.bytes == file.bytes else { throw NarrationAssetError.invalidFile }
                } else {
                    registered[file.sha256] = RegisteredFile(file: file, baseURL: manifest.baseURL)
                }
            }
        }
        var catalogBytes: Int64 = 0
        for registered in registered.values {
            let next = catalogBytes.addingReportingOverflow(registered.file.bytes)
            guard !next.overflow else { throw NarrationAssetError.invalidFile }
            catalogBytes = next.partialValue
        }
        self.catalog = editions
        files = registered
        self.root = root
        cache = try RecordedNarrationAssetCache(root: root, bundledAssets: bundledAssets)
        self.driver = driver
        self.requiresCurrentAccess = requiresCurrentAccess
        self.availableCapacity = availableCapacity
        self.retryDelay = retryDelay
        backgroundSessionIdentifier = sessionIdentifier
        let journalURL = root.appendingPathComponent("narration-downloads-v1.json")
        if FileManager.default.fileExists(atPath: journalURL.path) {
            var saved = try JSONDecoder().decode(Journal.self, from: Data(contentsOf: journalURL))
            guard saved.schemaVersion == 1 else { throw NarrationDownloadFailure.manifest }
            saved.owners = saved.owners.reduce(into: [:]) { result, entry in
                guard let edition = editions[entry.key] else { return }
                let allowed = Set(edition.assets.flatMap { [$0.audio.sha256, $0.timeline.sha256] })
                result[entry.key] = entry.value.intersection(allowed)
            }
            let owned = Set(saved.owners.values.flatMap(Array.init))
            var seen = Set<String>()
            saved.pending = saved.pending.filter { owned.contains($0.hash) && seen.insert($0.hash).inserted }
            journal = saved
        } else {
            journal = Journal()
        }
        if journal.paused { phase = .paused }
        // Freeze restored tasks until the journal and the signed catalog have
        // been reconciled. A constructor must not resume unknown old tasks.
        driver.setSuspended(true)
        driver.eventHandler = { [weak self] event in self?.handle(event) }
        refreshProgress()
    }

    /// Persisted consent is not proof of access after a relaunch or refund.
    /// Keep the journal and verified bytes, but only schedule eligible files.
    func updateCurrentAccess(_ chapters: Set<Int>) {
        guard requiresCurrentAccess, currentAccess != chapters else { return }
        currentAccess = chapters
        allowedHashes = catalog.mapValues { manifest in
            Set(manifest.assets.filter { chapters.contains($0.chapter) }.flatMap { [$0.audio.sha256, $0.timeline.sha256] })
        }
        if let descriptor = active, !canTransfer(hash: String(descriptor.release.dropFirst(6))) {
            replaceActiveTransfer()
        }
        pump()
    }

    func canTransfer(hash: String) -> Bool {
        !requiresCurrentAccess || journal.owners.contains { locale, owned in
            owned.contains(hash) && allowedHashes[locale]?.contains(hash) == true
        }
    }

    var firstAccessiblePending: PendingFile? {
        for hash in playbackPriority where canTransfer(hash: hash) {
            if let pending = journal.pending.first(where: { $0.hash == hash }) { return pending }
        }
        return journal.pending.first { canTransfer(hash: $0.hash) }
    }

    func isPlaybackPriority(_ hash: String) -> Bool { playbackPriority.contains(hash) }

    /// Only changes scheduling. The durable journal still controls which
    /// files may be fetched and whether each may use cellular data.
    func setPlaybackPriority(_ asset: ChapterNarrationAsset?, applicationActive: Bool) {
        let preferred = asset.map { [$0.audio.sha256, $0.timeline.sha256] } ?? []
        guard playbackPriority != preferred || playbackApplicationActive != applicationActive else { return }
        playbackPriority = preferred
        playbackApplicationActive = applicationActive
        reconcileActiveTransfer()
        pump()
    }

    private func reconcileActiveTransfer() {
        guard let active else { return }
        let next = firstAccessiblePending?.hash
        if let next, isPlaybackPriority(next) {
            if !activeIsForeground || active.release != "asset-\(next)" { replaceActiveTransfer() }
        } else if activeIsForeground, !playbackApplicationActive {
            // Stopping playback leaves an accepted range alone while the app
            // is active. Only a real background handoff has to restart it.
            replaceActiveTransfer()
        }
    }

    private func replaceActiveTransfer() {
        guard let descriptor = active else { return }
        // Drop only the in-flight range. A fresh request ID fences off late
        // callbacks and the store resumes from already verified chunks.
        active = nil
        activeIsForeground = false
        activeReceived = 0
        cancellingTransfer = true
        driver.setSuspended(true)
        refreshProgress()
        Task { @MainActor [weak self] in
            guard let self else { return }
            for task in await self.driver.restoredTransfers() where task.descriptor == descriptor {
                self.driver.cancel(taskIdentifier: task.taskIdentifier)
            }
            self.cancellingTransfer = false
            self.driver.setSuspended(self.journal.paused)
            self.pump()
        }
    }

    /// Read-only presence check for the sparse private review catalog.
    public func includesReading(locale: String, chapter: Int, mode: ReadingMode) -> Bool {
        catalog[locale]?.assets.contains { $0.chapter == chapter && $0.mode == mode } == true
    }

    /// Inspect cache integrity and reconcile observed progress, without granting
    /// ownership, persisting a repair request, or starting a network transfer.
    public func plan(locale: String, chapters: Set<Int>, accessible: Set<Int>) async throws -> NarrationDownloadPlan {
        guard let manifest = catalog[locale] else { throw NarrationAssetError.invalidManifest }
        let selected = try manifest.filesToPrepare(chapters: chapters, accessible: accessible)
        let previousVerified = verified
        let installed = try await cache.installedHashes(in: selected, baseURL: manifest.baseURL)
        let plan = try manifest.downloadPlan(chapters: chapters, accessible: accessible, installedHashes: installed)
        var inspected: [String: Int64] = [:]
        // Several readings can share the same content-addressed file.
        for file in selected where installed.contains(file.sha256) {
            inspected[file.sha256] = file.bytes
        }
        var remaining = plan.additionalBytes
        for file in plan.files {
            let store = try await cache.store(for: file, baseURL: manifest.baseURL)
            let bytes = min(file.bytes, max(0, try await store.scan().verifiedBytes))
            inspected[file.sha256] = bytes
            remaining -= bytes
        }
        for (hash, bytes) in inspected where verified[hash] == previousVerified[hash] {
            // Cache actor calls can interleave transfer completion or removal.
            // Do not overwrite a newer observation made during this scan.
            verified[hash] = bytes
        }
        refreshProgress()
        if phase == .ready, downloadedBytes < totalBytes {
            setPhase(.notRequested)
        }
        return NarrationDownloadPlan(locale: plan.locale, totalBytes: plan.totalBytes,
            additionalBytes: max(0, remaining), files: plan.files)
    }

    /// The caller must disclose size/network policy and obtain consent before
    /// invoking this method. Pin the displayed additional-byte estimate so a
    /// lost/corrupt cache cannot silently expand it. A plan never grants consent.
    public func request(locale: String, chapters: Set<Int>, accessible: Set<Int>,
                        allowsCellularAccess: Bool = false, prioritize: Bool = false,
                        maximumAdditionalBytes: Int64) async throws {
        guard let manifest = catalog[locale] else { throw NarrationAssetError.invalidManifest }
        let selected = try manifest.filesToPrepare(chapters: chapters, accessible: accessible)
        let plan = try await plan(locale: locale, chapters: chapters, accessible: accessible)
        try Task.checkCancellation()
        guard !requiresCurrentAccess || currentAccess.map({ chapters.isSubset(of: $0) }) == true else {
            throw NarrationAssetError.chapterNotAccessible
        }
        guard maximumAdditionalBytes >= 0, plan.additionalBytes <= maximumAdditionalBytes else {
            throw NarrationDownloadFailure.consentChanged
        }
        let selectedHashes = Set(selected.map(\.sha256))
        guard selectedHashes.isDisjoint(with: removing) else { throw NarrationDownloadFailure.busy }
        var candidate = journal
        candidate.owners[locale, default: []].formUnion(selectedHashes)
        for file in plan.files {
            if let index = candidate.pending.firstIndex(where: { $0.hash == file.sha256 }) {
                candidate.pending[index].cellular = candidate.pending[index].cellular || allowsCellularAccess
            } else {
                candidate.pending.append(PendingFile(hash: file.sha256, cellular: allowsCellularAccess))
            }
        }
        if prioritize {
            let requested = Set(plan.files.map(\.sha256))
            candidate.pending = candidate.pending.filter { requested.contains($0.hash) }
                + candidate.pending.filter { !requested.contains($0.hash) }
        }
        try persist(candidate)
        let shouldReplace = active.map { descriptor in
            let hash = String(descriptor.release.dropFirst(6))
            return allowsCellularAccess && selectedHashes.contains(hash)
                && journal.pending.first(where: { $0.hash == hash })?.cellular == false
        } ?? false
        journal = candidate
        failure = nil
        if phase == .failed { setPhase(journal.paused ? .paused : .preparing) }
        if shouldReplace { replaceActiveTransfer() }
        else { reconcileActiveTransfer() }
        await restore()
        refreshProgress()
        pump()
    }

    public func restore() async {
        guard !restored, !restoring, !requiresCurrentAccess || currentAccess != nil else { return }
        restoring = true
        setPhase(journal.paused ? .paused : .preparing)
        do {
            let transfers = await driver.restoredTransfers()
            for hash in Set(journal.owners.values.flatMap(Array.init)) {
                guard let registered = files[hash] else { continue }
                if try await cache.readyURL(for: registered.file, baseURL: registered.baseURL) != nil {
                    verified[hash] = registered.file.bytes
                } else {
                    let store = try await cache.store(for: registered.file, baseURL: registered.baseURL)
                    verified[hash] = try await store.scan().verifiedBytes
                }
            }
            for transfer in transfers {
                if active == nil, let registered = registeredFile(for: transfer.descriptor),
                   verified[registered.file.sha256] != registered.file.bytes,
                   !(processing.keys.contains { $0.release == transfer.descriptor.release && $0.chunkIndex == transfer.descriptor.chunkIndex }) {
                    active = transfer.descriptor
                    activeReceived = min(transfer.descriptor.size, max(0, transfer.bytesReceived))
                } else {
                    driver.cancel(taskIdentifier: transfer.taskIdentifier)
                }
            }
            restored = true
            restoring = false
            reconcileActiveTransfer()
            if !cancellingTransfer { driver.setSuspended(journal.paused) }
            refreshProgress()
            if journal.paused { setPhase(.paused) }
            else if active != nil { setPhase(.downloading) }
            else { pump() }
        } catch {
            restoring = false
            fail(.storage)
        }
    }

    public func pause() throws {
        var candidate = journal
        candidate.paused = true
        try persist(candidate)
        journal = candidate
        driver.setSuspended(true)
        setPhase(.paused)
    }

    public func resume() throws {
        var candidate = journal
        candidate.paused = false
        try persist(candidate)
        journal = candidate
        failure = nil
        if restored && !cancellingTransfer { driver.setSuspended(false) }
        if active != nil { setPhase(.downloading) }
        else {
            setPhase(.preparing)
            pump()
        }
    }

    public func retry() throws {
        networkRetries.removeAll()
        integrityRetries.removeAll()
        retryTokens.removeAll()
        try resume()
    }

    public func readyReading(locale: String, chapter: Int, mode: ReadingMode) async throws -> PreparedNarrationReading? {
        guard !requiresCurrentAccess || currentAccess?.contains(chapter) == true else {
            throw NarrationAssetError.chapterNotAccessible
        }
        guard let manifest = catalog[locale],
              let asset = manifest.assets.first(where: { $0.chapter == chapter && $0.mode == mode })
        else { throw NarrationAssetError.missingReading }
        guard let audio = try await cache.readyURL(for: asset.audio, baseURL: manifest.baseURL),
              let timeline = try await cache.readyURL(for: asset.timeline, baseURL: manifest.baseURL)
        else { return nil }
        guard !requiresCurrentAccess || currentAccess?.contains(chapter) == true else {
            throw NarrationAssetError.chapterNotAccessible
        }
        return PreparedNarrationReading(asset: asset, audioURL: audio, timelineURL: timeline)
    }

    /// Whether an accepted, durable request still covers a file needed by this
    /// reading. Other chapters in the same edition must not keep it waiting.
    func hasPendingFiles(locale: String, chapter: Int, mode: ReadingMode) -> Bool {
        guard let asset = catalog[locale]?.assets.first(where: { $0.chapter == chapter && $0.mode == mode })
        else { return false }
        let required = Set([asset.audio.sha256, asset.timeline.sha256])
        return journal.pending.contains { required.contains($0.hash) }
    }

    public func narratorName(locale: String) -> String? { catalog[locale]?.voiceName }
    public var availableLocales: Set<String> { Set(catalog.keys) }

    /// A language-specific view of storage/progress. A French download must
    /// not make a ready German chapter appear to be preparing again.
    public func status(locale: String) -> NarrationDownloadStatus {
        let owned = journal.owners[locale] ?? []
        let total = owned.reduce(Int64(0)) { $0 + (files[$1]?.file.bytes ?? 0) }
        var downloaded = owned.reduce(Int64(0)) { $0 + min(files[$1]?.file.bytes ?? 0, verified[$1] ?? 0) }
        if let active, owned.contains(String(active.release.dropFirst(6))) {
            downloaded = min(total, downloaded + activeReceived)
        }
        let pending = journal.pending.filter { owned.contains($0.hash) }.count
        let scopedPhase: NarrationDownloadPhase = pending > 0 ? phase
            : total > 0 && downloaded == total ? .ready : .notRequested
        return NarrationDownloadStatus(phase: scopedPhase, downloadedBytes: downloaded, totalBytes: total, pendingFiles: pending)
    }

    public func remove(locale: String) async throws {
        var candidate = journal
        let previous = candidate.owners.removeValue(forKey: locale) ?? []
        let retained = Set(candidate.owners.values.flatMap(Array.init))
        let orphaned = previous.subtracting(retained)
        candidate.pending.removeAll { orphaned.contains($0.hash) }
        try persist(candidate)
        journal = candidate
        removing.formUnion(orphaned)
        defer { removing.subtract(orphaned); refreshProgress(); pump() }
        if let descriptor = active, orphaned.contains(String(descriptor.release.dropFirst(6))) {
            active = nil
            activeReceived = 0
            for task in await driver.restoredTransfers() where task.descriptor == descriptor {
                driver.cancel(taskIdentifier: task.taskIdentifier)
            }
        }
        let writes = processing.filter { orphaned.contains(String($0.key.release.dropFirst(6))) }.map(\.value)
        for task in writes { await task.value }
        for hash in orphaned {
            if let registered = files[hash] { try await cache.remove(registered.file) }
            verified[hash] = nil
            retryTokens[hash] = nil
        }
    }

    public func registerBackgroundCompletion(identifier: String, completion: @escaping () -> Void) {
        guard identifier == backgroundSessionIdentifier else { completion(); return }
        backgroundCompletions.append(completion)
        Task { [weak self] in await self?.restore() }
        finishBackgroundEventsIfPossible()
    }

    @discardableResult
    public func observe(_ observer: @escaping @MainActor () -> Void) -> UUID {
        let token = UUID(); observers[token] = observer; return token
    }
    public func removeObserver(_ token: UUID) { observers[token] = nil }

    func assetWasCompleted() { completedAssetRevision += 1 }

    func persist(_ value: Journal) throws {
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        var excluded = root
        var values = URLResourceValues(); values.isExcludedFromBackup = true
        try excluded.setResourceValues(values)
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        try encoder.encode(value).write(to: root.appendingPathComponent("narration-downloads-v1.json"), options: .atomic)
    }

    func refreshProgress() {
        let owned = Set(journal.owners.values.flatMap(Array.init))
        totalBytes = owned.reduce(0) { $0 + (files[$1]?.file.bytes ?? 0) }
        downloadedBytes = owned.reduce(0) { $0 + min(files[$1]?.file.bytes ?? 0, verified[$1] ?? 0) }
        if active != nil { downloadedBytes = min(totalBytes, downloadedBytes + activeReceived) }
        pendingFileCount = journal.pending.count
        notify()
    }
    func setPhase(_ value: NarrationDownloadPhase) { phase = value; notify() }
    func fail(_ error: NarrationDownloadFailure) {
        failure = error
        refreshProgress()
        setPhase(.failed)
    }
    func notify() { for observer in Array(observers.values) { observer() } }
    func finishBackgroundEventsIfPossible() {
        guard finishedBackgroundEvents, pendingDiskEvents == 0, !backgroundCompletions.isEmpty else { return }
        let completions = backgroundCompletions
        backgroundCompletions.removeAll()
        finishedBackgroundEvents = false
        completions.forEach { $0() }
    }
}
