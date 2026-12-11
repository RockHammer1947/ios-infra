import CryptoKit
import Foundation
import Observation

public enum RecordedNarrationSessionPhase: Equatable, Sendable {
    case idle, checking, awaitingConsent, preparing, playing, paused, failed, finished
}

public enum RecordedNarrationIssue: Error, Equatable, Sendable {
    case unavailable, accessDenied, scriptMismatch, invalidAudio
    case download(NarrationDownloadFailure)
}

public struct NarrationPreparationConsent: Identifiable, Equatable, Sendable {
    public let id: UUID
    public let locale: String
    public let chapter: Int
    public let additionalBytes: Int64
    public let totalBytes: Int64
}

/// Owns one play intent. Download completion is not permission to start an old
/// chapter after the user stopped, changed language, or left the reader.
@MainActor
@Observable
public final class RecordedNarrationSession {
    public let downloads: RecordedNarrationDownloads
    public private(set) var phase: RecordedNarrationSessionPhase = .idle
    public private(set) var consent: NarrationPreparationConsent?
    public private(set) var issue: RecordedNarrationIssue?
    public private(set) var snapshot: NarrationPlaybackSnapshot?
    public var currentChapter: Int? { request?.chapter }
    public var currentMode: ReadingMode? { request?.mode }
    public var currentLocale: String? { request?.locale }
    public var segmentCount: Int { request?.segments.count ?? 0 }
    public var isWaiting: Bool {
        request != nil && [.checking, .awaitingConsent, .preparing, .failed].contains(phase)
    }
    @ObservationIgnored public var onChange: (@MainActor () -> Void)?

    private struct Request {
        let id = UUID()
        let locale: String
        let chapter: Int
        let mode: ReadingMode
        let lines: [String]
        let segments: [String]
        let scriptHash: String
        let startIndex: Int
        var accepted = false
    }
    @ObservationIgnored private let player: RecordedNarrationPlayer
    @ObservationIgnored private let defaults: UserDefaults
    @ObservationIgnored private var request: Request?
    @ObservationIgnored private var accessible = Set<Int>()
    @ObservationIgnored private var applicationActive = true
    @ObservationIgnored private var requestingDownload: UUID?
    @ObservationIgnored private var checkingRequest: UUID?
    @ObservationIgnored private var downloadObserver: UUID?
    @ObservationIgnored private var observedRevision = 0
    @ObservationIgnored private var checkpointedSegments: Int?

    public init(downloads: RecordedNarrationDownloads, player: RecordedNarrationPlayer? = nil,
                defaults: UserDefaults = .standard) {
        self.downloads = downloads
        self.player = player ?? RecordedNarrationPlayer()
        self.defaults = defaults
        downloadObserver = downloads.observe { [weak self] in self?.downloadChanged() }
        self.player.onProgress = { [weak self] value in
            guard let self else { return }
            self.snapshot = value
            // Background playback can advance after the last scene change.
            // Keep the resume point at a segment boundary even without Stop.
            if self.phase == .playing { self.persistProgress() }
            self.onChange?()
        }
        self.player.onStarted = { [weak self] in
            guard let self else { return }
            self.downloads.setPlaybackPriority(nil, applicationActive: self.applicationActive)
            self.persistProgress()
            self.setPhase(.playing)
        }
        self.player.onFinished = { [weak self] in
            guard let self else { return }
            self.persistProgress()
            self.request = nil
            self.snapshot = nil
            self.consent = nil
            self.setPhase(.finished)
        }
        self.player.onFailure = { [weak self] _ in self?.fail(.invalidAudio) }
    }

    public func start(locale: String, chapter: Int, mode: ReadingMode, lines: [String],
                      accessible: Set<Int>, startIndex: Int = 0, rateScale: Double = 1) {
        reset(persist: true)
        self.accessible = accessible
        let segments = SpeechScript.segments(from: lines)
        let hash = SHA256.hash(data: Data(NarrationScript.canonicalText(lines).utf8))
            .map { String(format: "%02x", $0) }.joined()
        request = Request(locale: locale, chapter: chapter, mode: mode, lines: lines, segments: segments,
            scriptHash: hash, startIndex: min(max(0, startIndex), max(0, segments.count - 1)))
        self.rateScale = rateScale
        guard accessible.contains(chapter) else { fail(.accessDenied); return }
        guard let asset = asset(locale: locale, chapter: chapter, mode: mode), !segments.isEmpty
        else { fail(.unavailable); return }
        guard asset.scriptSHA256 == hash else { fail(.scriptMismatch); return }
        setPhase(.checking)
        Task { [weak self] in await self?.checkReady() }
    }

    public func confirmPreparation(allowsCellularAccess: Bool) {
        guard phase == .awaitingConsent, let current = request, let approved = consent,
              approved.id == current.id, approved.locale == current.locale,
              approved.chapter == current.chapter else { return }
        guard accessible.contains(current.chapter) else { fail(.accessDenied); return }
        consent = nil
        request?.accepted = true
        beginRequest(current, maximumAdditionalBytes: approved.additionalBytes,
            allowsCellularAccess: allowsCellularAccess)
    }

    private func beginRequest(_ current: Request, maximumAdditionalBytes: Int64, allowsCellularAccess: Bool) {
        requestingDownload = current.id
        setPhase(.preparing)
        updatePlaybackPriority()
        Task { @MainActor [weak self] in
            guard let self else { return }
            do {
                try await self.downloads.request(locale: current.locale, chapters: [current.chapter],
                    accessible: self.accessible, allowsCellularAccess: allowsCellularAccess, prioritize: true,
                    maximumAdditionalBytes: maximumAdditionalBytes)
                if self.requestingDownload == current.id { self.requestingDownload = nil }
                guard self.request?.id == current.id else { return }
                await self.checkReady()
            } catch NarrationDownloadFailure.consentChanged {
                guard self.request?.id == current.id else { return }
                self.requestingDownload = nil
                self.request?.accepted = false
                self.updatePlaybackPriority()
                self.issue = nil
                self.setPhase(.checking)
                await self.checkReady()
            } catch let error as NarrationDownloadFailure {
                guard self.request?.id == current.id else { return }
                self.requestingDownload = nil
                self.fail(.download(error))
            } catch {
                guard self.request?.id == current.id else { return }
                self.requestingDownload = nil
                self.fail(.unavailable)
            }
        }
    }

    private func checkReady() async {
        guard let current = request, requestingDownload != current.id,
              checkingRequest != current.id, ![.playing, .paused].contains(phase) else { return }
        checkingRequest = current.id
        let revision = downloads.completedAssetRevision
        defer {
            if checkingRequest == current.id { checkingRequest = nil }
            if request?.id == current.id, revision != downloads.completedAssetRevision {
                Task { [weak self] in await self?.checkReady() }
            }
        }
        do {
            if let prepared = try await downloads.readyReading(locale: current.locale, chapter: current.chapter, mode: current.mode) {
                guard request?.id == current.id, accessible.contains(current.chapter) else { return }
                guard applicationActive else { setPhase(.preparing); return }
                let cues = try JSONDecoder().decode(NarrationCueSheet.self, from: Data(contentsOf: prepared.timelineURL))
                try cues.validate(scriptSHA256: current.scriptHash, spokenSegments: current.segments)
                // Reader highlights use the app's exact sentence/line layout.
                // The production packager retimes ASR to these Swift segments.
                guard cues.segments.map(\.text) == current.segments else { throw NarrationAssetError.scriptMismatch }
                try player.play(fileURL: prepared.audioURL, cues: cues, scriptSHA256: current.scriptHash,
                    spokenSegments: current.segments, startIndex: current.startIndex, rateScale: rateScale)
                return
            }
            guard request?.id == current.id else { return }
            if current.accepted {
                if downloads.hasPendingFiles(locale: current.locale, chapter: current.chapter, mode: current.mode) {
                    if downloads.phase == .failed { fail(.download(downloads.failure ?? .network)) }
                    else { setPhase(.preparing) }
                    return
                }
                // The accepted transfer finished, but its cache is no longer
                // usable. Re-estimate and ask again rather than waiting forever
                // or silently spending another download's worth of data.
                request?.accepted = false
                updatePlaybackPriority()
            }
            let plan = try await downloads.plan(locale: current.locale, chapters: [current.chapter], accessible: accessible)
            guard request?.id == current.id else { return }
            if plan.additionalBytes == 0 {
                request?.accepted = true
                beginRequest(current, maximumAdditionalBytes: 0, allowsCellularAccess: false)
            } else {
                consent = NarrationPreparationConsent(id: current.id, locale: current.locale, chapter: current.chapter,
                    additionalBytes: plan.additionalBytes, totalBytes: plan.totalBytes)
                setPhase(.awaitingConsent)
            }
        } catch NarrationAssetError.scriptMismatch {
            if request?.id == current.id { fail(.scriptMismatch) }
        } catch {
            if request?.id == current.id { fail(.invalidAudio) }
        }
    }

    public func setApplicationActive(_ active: Bool) {
        applicationActive = active
        updatePlaybackPriority()
        if active, isWaiting { Task { [weak self] in await self?.checkReady() } }
    }

    private func updatePlaybackPriority() {
        let preferred: ChapterNarrationAsset?
        if applicationActive, phase == .preparing, let request, request.accepted {
            preferred = asset(locale: request.locale, chapter: request.chapter, mode: request.mode)
        } else {
            preferred = nil
        }
        downloads.setPlaybackPriority(preferred, applicationActive: applicationActive)
    }

    public func updateAccessibleChapters(_ chapters: Set<Int>) {
        accessible = chapters
        downloads.updateCurrentAccess(chapters)
        if let current = request, !chapters.contains(current.chapter) { stop() }
    }

    public func pause() {
        guard phase != .paused else { return }
        guard phase == .playing else { stop(); return }
        player.pause()
        persistProgress()
        setPhase(.paused)
    }

    #if DEBUG
    func seekForListeningQA(to seconds: Double) -> Bool {
        guard phase == .paused, let request, accessible.contains(request.chapter) else { return false }
        return player.seekWhilePaused(to: seconds)
    }
    #endif

    public func resume() {
        if phase == .paused {
            do { try player.resume() } catch { fail(.invalidAudio) }
        } else if request?.accepted == true, [.preparing, .failed].contains(phase) {
            // A generic playback control is not consent to download. Only
            // retry an already accepted preparation, never a source/access
            // error or the size/network confirmation that preceded it.
            if phase == .failed {
                guard case .download = issue else { return }
            }
            do { try downloads.retry(); issue = nil; setPhase(.preparing); updatePlaybackPriority() }
            catch { fail(.download(.storage)); return }
            Task { [weak self] in await self?.checkReady() }
        }
    }

    @ObservationIgnored private var rateScale = 1.0
    public func setRate(_ rate: Double) { rateScale = rate; player.setRate(rate) }

    public func stop() {
        reset(persist: true)
        setPhase(.idle)
    }

    private func reset(persist: Bool) {
        if persist { persistProgress() }
        player.stop()
        request = nil
        consent = nil
        issue = nil
        snapshot = nil
        requestingDownload = nil
        checkingRequest = nil
        checkpointedSegments = nil
        downloads.setPlaybackPriority(nil, applicationActive: applicationActive)
    }

    public func savedProgress(locale: String, chapter: Int, mode: ReadingMode) -> (spoken: Int, total: Int)? {
        guard let asset = asset(locale: locale, chapter: chapter, mode: mode),
              let value = defaults.array(forKey: progressKey(locale: locale, chapter: chapter, mode: mode, asset: asset)) as? [Int],
              value.count == 2, value[0] > 0, value[0] < value[1] else { return nil }
        return (value[0], value[1])
    }

    private func persistProgress() {
        guard let current = request, let snapshot, snapshot.completedSegments != checkpointedSegments,
              let asset = asset(locale: current.locale, chapter: current.chapter, mode: current.mode) else { return }
        checkpointedSegments = snapshot.completedSegments
        let key = progressKey(locale: current.locale, chapter: current.chapter, mode: current.mode, asset: asset)
        if snapshot.completedSegments <= 0 || snapshot.completedSegments >= snapshot.totalSegments {
            defaults.removeObject(forKey: key)
        } else {
            defaults.set([snapshot.completedSegments, snapshot.totalSegments], forKey: key)
        }
    }
    private func progressKey(locale: String, chapter: Int, mode: ReadingMode, asset: ChapterNarrationAsset) -> String {
        "narration.progress.\(locale).\(chapter).\(mode.rawValue).\(asset.timeline.sha256)"
    }
    private func asset(locale: String, chapter: Int, mode: ReadingMode) -> ChapterNarrationAsset? {
        downloads.catalog[locale]?.assets.first { $0.chapter == chapter && $0.mode == mode }
    }
    private func downloadChanged() {
        onChange?()
        guard isWaiting, phase != .awaitingConsent else { return }
        if observedRevision != downloads.completedAssetRevision || downloads.phase == .failed {
            observedRevision = downloads.completedAssetRevision
            Task { [weak self] in await self?.checkReady() }
        }
    }
    private func setPhase(_ value: RecordedNarrationSessionPhase) { phase = value; onChange?() }
    private func fail(_ error: RecordedNarrationIssue) {
        issue = error; consent = nil; setPhase(.failed)
        downloads.setPlaybackPriority(nil, applicationActive: applicationActive)
    }
}
