import AVFoundation
import Observation

/// Reads chapter text aloud and exposes play, pause, resume, stop, and progress.
/// Whole chapters and individual passages keep separate caches and resume points.
/// Synthesis starts only after the signed remote model is atomically installed;
/// the provider is rebuilt when the content language or installed model changes.
/// Progress persists after each segment and clears on completion.
@MainActor
@Observable
public final class SpeechPlayer {
    /// True while audio is actively speaking (false when paused or stopped).
    public private(set) var isPlaying = false
    /// True after the user taps play but before the first synthesized audio
    /// buffer is ready. The UI uses this to acknowledge a potentially slow
    /// first inference instead of appearing unresponsive.
    public private(set) var isPreparing = false
    /// Which chapter/text is loaded, if any.
    public private(set) var chapterNumber: Int?
    public private(set) var mode: ReadingMode?
    public private(set) var passageID: Int?
    /// A final audio buffer actually played. Stop, pause and preparation never emit this.
    @ObservationIgnored public var onReadingFinished: ((Int, ReadingMode, Int?, TTSLanguage) -> Void)?
    /// Segments spoken so far, and the total queued — drives `progress`.
    public private(set) var spokenCount = 0
    public private(set) var totalCount = 0
    /// The sentence currently being heard. Reader surfaces use this to keep
    /// the visible text highlight in lockstep with segment playback.
    public private(set) var currentSegmentText: String?
    /// 0...1 position within `currentSegmentText`. It is intentionally kept
    /// when paused, and reset only when advancing or ending the reading.
    public private(set) var currentSegmentProgress: Double = 0

    /// The number of visible graphemes reached in the reader's current segment.
    public func highlightCharacterCount(for segment: String) -> Int {
        if usesRecordedNarration, let snapshot = recordedSession?.snapshot, snapshot.currentText == segment {
            // Cues have already resolved the decoder time to an integer. A
            // fraction round-trip can turn 15 of 44 into 14.999… on the reader.
            return snapshot.highlightedCharacters
        }
        return Int(floor(Double(segment.count) * currentSegmentProgress))
    }

    /// Speed multiplier applied at playback time (1.0 = normal). Settings
    /// drives this; synthesis itself is always 1.0× so caches stay valid.
    public var rateScale: Double = 1.0 {
        didSet { if usesRecordedNarration { recordedSession?.setRate(rateScale) } }
    }

    /// The resolved edition supplied by the reader, not an unchecked stored
    /// preference. A prerecorded edition must never fall back to English TTS.
    public private(set) var contentLocaleIdentifier = "en-US"
    public private(set) var narrationIssue: RecordedNarrationIssue?
    public var usesRecordedNarration: Bool {
        RecordedNarrationManifest.supportedLocales.contains(contentLocaleIdentifier)
    }
    public var narrationConsent: NarrationPreparationConsent? { recordedSession?.consent }
    public var narrationDownloads: RecordedNarrationDownloads? { recordedSession?.downloads }
    public var narrationPhase: RecordedNarrationSessionPhase? { recordedSession?.phase }
    public var isWaitingForNarration: Bool { usesRecordedNarration && recordedSession?.isWaiting == true }
    @ObservationIgnored private var recordedSession: RecordedNarrationSession?
    @ObservationIgnored private var accessibleNarrationChapters = Set<Int>()

    #if DEBUG
    public static var isPrivateListeningQA: Bool {
        Bundle.main.bundleIdentifier == "com.rockhammerlabs.daodejing.listeningqa"
    }
    public private(set) var listeningQASeekRevision = 0
    public var listeningQAPlayback: NarrationPlaybackSnapshot? {
        guard Self.isPrivateListeningQA, usesRecordedNarration else { return nil }
        return recordedSession?.snapshot
    }
    public func seekForListeningQA(to seconds: Double) {
        guard Self.isPrivateListeningQA, usesRecordedNarration,
              recordedSession?.seekForListeningQA(to: seconds) == true else { return }
        listeningQASeekRevision &+= 1
    }
    #endif

    @ObservationIgnored private var provider: NeuralSpeechProvider?
    /// Retained so a live voice change can restart at the current sentence.
    @ObservationIgnored private var loadedSegments: [String] = []
    @ObservationIgnored private var loadedVoiceID: String?
    /// The content language the current provider/engine was built for, so a
    /// language switch rebuilds it against the right model + voice.
    @ObservationIgnored private var providerLanguage: TTSLanguage
    @ObservationIgnored private let modelManager: (any RemoteModelManaging)?
    @ObservationIgnored private var modelObserver: UUID?
    @ObservationIgnored private var pendingPlayback: PendingPlayback?
    @ObservationIgnored private var audioInterruptionActive = false
    @ObservationIgnored private var resumeAfterInterruption = false
    #if os(iOS)
        @ObservationIgnored private var audioSessionObservation: SpeechAudioSessionObservation?
    #endif

    public let modelDownloadState: ModelDownloadState
    public private(set) var isWaitingForModel = false

    /// `engine` is injectable for tests; nil uses the real per-language engine.
    public init(
        engine: (any NeuralTTSEngine)? = nil,
        modelManager: (any RemoteModelManaging)? = nil,
        recordedSession: RecordedNarrationSession? = nil
    ) {
        providerLanguage = .current
        testEngine = engine
        #if os(iOS)
            let manager = modelManager ?? (engine == nil ? RemoteModelManager.shared : nil)
            self.modelManager = manager
            modelDownloadState = manager?.state ?? ModelDownloadState(phase: .ready)
            if let engine, manager == nil {
                provider = NeuralSpeechProvider(engine: engine)
            } else if let directory = manager?.readyDirectory {
                provider = engine.map(NeuralSpeechProvider.init(engine:))
                    ?? NeuralSpeechProvider(modelDirectory: directory)
            } else {
                provider = nil
            }
        #else
            self.modelManager = modelManager
            modelDownloadState = modelManager?.state ?? ModelDownloadState(phase: .ready)
            provider = engine.map(NeuralSpeechProvider.init(engine:)) ?? NeuralSpeechProvider()
        #endif
        if let provider { wire(provider) }
        modelObserver = modelDownloadState.observe { [weak self] in self?.modelStateChanged() }
        self.recordedSession = recordedSession
            ?? (engine == nil ? RecordedNarrationServices.downloads.map { RecordedNarrationSession(downloads: $0) } : nil)
        self.recordedSession?.onChange = { [weak self] in self?.recordedStateChanged() }
        #if os(iOS)
            audioSessionObservation = SpeechAudioSessionObservation { [weak self] event in
                switch event {
                case .interruptionBegan: self?.audioInterruptionBegan()
                case .interruptionEnded(let shouldResume): self?.audioInterruptionEnded(shouldResume: shouldResume)
                case .outputUnavailable: self?.audioOutputBecameUnavailable()
                }
            }
        #endif
    }

    @ObservationIgnored private let testEngine: (any NeuralTTSEngine)?

    /// 0…1 across the chapter's segments.
    public var progress: Double {
        if usesRecordedNarration, let snapshot = recordedSession?.snapshot { return snapshot.progress }
        return totalCount == 0 ? 0 : min(1, Double(spokenCount) / Double(totalCount))
    }

    public func isActive(chapter: Int) -> Bool { chapterNumber == chapter }
    public func isActive(chapter: Int, mode: ReadingMode, passageID: Int? = nil) -> Bool {
        chapterNumber == chapter && self.mode == mode && self.passageID == passageID
    }

    /// A saved part-way point for this reading, if any — the UI uses it to
    /// offer 继续播放 vs 从头开始 before calling `start`.
    public func savedProgress(chapter: Int, mode: ReadingMode, passageID: Int? = nil) -> (spoken: Int, total: Int)? {
        if usesRecordedNarration {
            return recordedSession?.savedProgress(locale: contentLocaleIdentifier, chapter: chapter, mode: mode)
        }
        return PlaybackProgress.saved(chapter: chapter, mode: mode, passageID: passageID)
    }

    /// Quietly prepare a short opening runway for the chapter currently on
    /// screen. This is deliberately bounded (three English segments, two
    /// Chinese) so an older phone gets faster first audio without spending
    /// minutes synthesizing an entire chapter and thermally throttling itself.
    public func prepare(chapter: Int, mode: ReadingMode, lines: [String], passageID: Int? = nil) {
        guard !usesRecordedNarration else { return }
        guard !isPlaying, !isPreparing else { return }
        let segments = SpeechScript.segments(from: lines)
        guard !segments.isEmpty else { return }
        guard resolveProvider() else {
            // Preparing a visible chapter is not a user request to download.
            Task { [weak self] in await self?.modelManager?.inspectLocalInstallation() }
            return
        }
        #if os(iOS)
            // Injected engines make unit tests deterministic and never touch
            // the production model/cache scheduler.
            guard testEngine == nil else { return }
            let request = SpeechRequest(
                chapter: chapter,
                mode: mode,
                language: providerLanguage,
                voice: .selected(for: providerLanguage),
                segments: segments,
                modelDirectory: modelManager?.readyDirectory, passageID: passageID
            )
            let count = providerLanguage == .en ? 3 : 2
            Task { await SynthesisScheduler.shared.prefetch(request, count: count) }
        #endif
    }

    /// Primary control: start this reading, or pause/resume if it's already loaded.
    public func toggle(chapter: Int, mode: ReadingMode, lines: [String], startIndex: Int = 0, passageID: Int? = nil) {
        if usesRecordedNarration, isActive(chapter: chapter, mode: mode, passageID: passageID) {
            switch recordedSession?.phase {
            case .playing: pause()
            case .paused: resume()
            case .failed: retryNarrationPreparation()
            case .awaitingConsent: break
            default: stop()
            }
            return
        }
        if isActive(chapter: chapter, mode: mode, passageID: passageID) {
            if isWaitingForModel {
                if modelDownloadState.phase == .ready {
                    _ = startPendingPlaybackIfReady(requiresApplicationActive: false)
                } else {
                    stop()
                }
                return
            }
            if isPlaying { pause(); return }
            if provider?.isPaused == true { resume(); return }
        }
        start(chapter: chapter, mode: mode, lines: lines, startIndex: startIndex, passageID: passageID)
    }

    public func start(chapter: Int, mode: ReadingMode, lines: [String], startIndex: Int = 0, passageID: Int? = nil) {
        let segments = SpeechScript.segments(from: lines)
        guard !segments.isEmpty else { return }
        if usesRecordedNarration {
            stop()
            chapterNumber = chapter
            self.mode = mode
            totalCount = segments.count
            spokenCount = min(max(0, startIndex), max(0, segments.count - 1))
            guard let recordedSession else { narrationIssue = .unavailable; return }
            recordedSession.start(locale: contentLocaleIdentifier, chapter: chapter, mode: mode,
                lines: lines, accessible: accessibleNarrationChapters, startIndex: startIndex, rateScale: rateScale)
            return
        }
        start(chapter: chapter, mode: mode, segments: segments, startIndex: startIndex, passageID: passageID)
    }

    /// Persist a new voice and apply it immediately when a reading is active.
    /// Playback restarts at the first sentence not yet completed.
    public func switchVoice(to voice: TTSVoice) {
        guard !usesRecordedNarration else { return }
        let language = TTSLanguage.current
        guard TTSVoice.all(for: language).contains(voice) else { return }
        TTSVoice.select(voice, for: language)
        guard isPlaying, let chapterNumber, let mode, !loadedSegments.isEmpty else { return }
        let segments = loadedSegments
        let startIndex = spokenCount
        start(chapter: chapterNumber, mode: mode, segments: segments, startIndex: startIndex, passageID: passageID)
    }

    private func start(
        chapter: Int, mode: ReadingMode, segments: [String], startIndex: Int, passageID: Int?
    ) {
        stop()
        chapterNumber = chapter
        self.mode = mode
        self.passageID = passageID
        loadedSegments = segments
        loadedVoiceID = TTSVoice.selected(for: providerLanguage).id
        totalCount = segments.count
        spokenCount = min(max(startIndex, 0), segments.count)
        currentSegmentText = segments.indices.contains(spokenCount) ? segments[spokenCount] : nil
        currentSegmentProgress = 0
        isPreparing = true
        guard resolveProvider() else {
            pendingPlayback = PendingPlayback(
                chapter: chapter,
                mode: mode,
                segments: segments,
                startIndex: spokenCount, passageID: passageID
            )
            isWaitingForModel = true
            isPlaying = false
            modelManager?.requestPreparation(for: .reading)
            return
        }
        beginPlayback(
            PendingPlayback(chapter: chapter, mode: mode, segments: segments, startIndex: spokenCount, passageID: passageID)
        )
    }

    private func beginPlayback(_ pending: PendingPlayback) {
        guard let provider else { return }
        configureSession()
        let request = SpeechRequest(
            chapter: pending.chapter,
            mode: pending.mode,
            language: providerLanguage,
            voice: .selected(for: providerLanguage),
            segments: pending.segments,
            modelDirectory: modelManager?.readyDirectory, passageID: pending.passageID
        )
        chapterNumber = pending.chapter
        mode = pending.mode
        loadedSegments = pending.segments
        loadedVoiceID = request.voice.id
        totalCount = pending.segments.count
        spokenCount = min(max(pending.startIndex, 0), pending.segments.count)
        currentSegmentText = pending.segments.indices.contains(spokenCount)
            ? pending.segments[spokenCount]
            : nil
        currentSegmentProgress = 0
        isPreparing = true
        isWaitingForModel = false
        guard provider.speak(request: request, from: spokenCount, rateScale: rateScale) else {
            // The audio engine refused to start: reset instead of showing a
            // zombie "playing" bar that never advances.
            spokenCount = 0
            totalCount = 0
            loadedSegments = []
            loadedVoiceID = nil
            currentSegmentText = nil
            currentSegmentProgress = 0
            chapterNumber = nil
            self.mode = nil
            passageID = nil
            isPreparing = false
            return
        }
        isPlaying = true
    }

    public func pause() {
        resumeAfterInterruption = false
        if usesRecordedNarration { recordedSession?.pause(); return }
        if isWaitingForModel { stop(); return }
        provider?.pause()
        isPlaying = false
        isPreparing = false
        persistProgress()
    }

    public func resume() {
        // A manual resume must remain possible if the system never delivers a
        // matching legacy interruption-ended notification.
        audioInterruptionActive = false
        resumeAfterInterruption = false
        if usesRecordedNarration { recordedSession?.resume(); return }
        configureSession()
        guard chapterNumber != nil, mode != nil, !loadedSegments.isEmpty else { return }
        let voice = TTSVoice.selected(for: providerLanguage)
        if loadedVoiceID != voice.id,
           let chapterNumber, let mode, !loadedSegments.isEmpty {
            let segments = loadedSegments
            start(chapter: chapterNumber, mode: mode, segments: segments, startIndex: spokenCount, passageID: passageID)
            return
        }
        guard let provider else {
            modelManager?.requestPreparation(for: .reading)
            return
        }
        provider.resume()
        isPlaying = true
    }

    public func stop() {
        resumeAfterInterruption = false
        if !usesRecordedNarration, !isWaitingForModel { persistProgress() }
        recordedSession?.stop()
        narrationIssue = nil
        pendingPlayback = nil
        provider?.stop()
        isPlaying = false
        isPreparing = false
        isWaitingForModel = false
        spokenCount = 0
        totalCount = 0
        loadedSegments = []
        loadedVoiceID = nil
        currentSegmentText = nil
        currentSegmentProgress = 0
        chapterNumber = nil
        mode = nil
        passageID = nil
        modelManager?.cancelPreparationIntent(for: .reading)
    }

    /// Only an actually playing reading may resume after a system interruption.
    /// Waiting/download intents are cancelled; an accepted download is retained.
    func audioInterruptionBegan() {
        guard !audioInterruptionActive else { return }
        audioInterruptionActive = true
        let wasPlaying = isPlaying
        pause()
        resumeAfterInterruption = wasPlaying
    }

    func audioInterruptionEnded(shouldResume: Bool) {
        guard audioInterruptionActive else { return }
        audioInterruptionActive = false
        let canResume = shouldResume && resumeAfterInterruption
        resumeAfterInterruption = false
        if canResume { resume() }
    }

    func audioOutputBecameUnavailable() {
        // Disconnecting headphones must never make private audio start on the
        // speaker, including an interruption-end delivered a moment later.
        pause()
    }

    public func configureContent(localeIdentifier: String, accessibleChapters: Set<Int>) {
        if contentLocaleIdentifier != localeIdentifier { stop() }
        contentLocaleIdentifier = localeIdentifier
        accessibleNarrationChapters = accessibleChapters
        recordedSession?.updateAccessibleChapters(accessibleChapters)
    }

    public func setApplicationActive(_ active: Bool) { recordedSession?.setApplicationActive(active) }
    public func confirmNarrationPreparation(allowsCellularAccess: Bool) {
        recordedSession?.confirmPreparation(allowsCellularAccess: allowsCellularAccess)
    }
    public func retryNarrationPreparation() { recordedSession?.resume() }

    private func recordedStateChanged() {
        guard usesRecordedNarration, let recordedSession else { return }
        narrationIssue = recordedSession.issue
        isWaitingForModel = false
        isPlaying = recordedSession.phase == .playing
        isPreparing = [.checking, .awaitingConsent, .preparing].contains(recordedSession.phase)
        if [.idle, .finished].contains(recordedSession.phase) {
            chapterNumber = nil
            mode = nil
            totalCount = 0
            spokenCount = 0
            currentSegmentText = nil
            currentSegmentProgress = 0
        } else {
            chapterNumber = recordedSession.currentChapter
            mode = recordedSession.currentMode
            totalCount = recordedSession.segmentCount
            if let snapshot = recordedSession.snapshot {
                spokenCount = snapshot.segmentIndex
                currentSegmentText = snapshot.currentText
                currentSegmentProgress = snapshot.characterProgress
            }
        }
    }

    /// Rebuild the provider when the content language changed, so the engine
    /// runs that language's model and selected voice.
    @discardableResult
    private func resolveProvider() -> Bool {
        let language = TTSLanguage.current
        if let modelManager,
           modelManager.state.phase != .ready || modelManager.readyDirectory == nil {
            provider = nil
            return false
        }
        if provider != nil, language == providerLanguage { return true }
        provider?.onSegmentFinished = nil
        provider?.onPlaybackStarted = nil
        provider?.onSegmentProgress = nil
        #if os(iOS)
            if let testEngine {
                provider = NeuralSpeechProvider(engine: testEngine)
            } else {
                guard let directory = modelManager?.readyDirectory else {
                    provider = nil
                    return false
                }
                provider = NeuralSpeechProvider(modelDirectory: directory)
            }
        #else
            provider = testEngine.map(NeuralSpeechProvider.init(engine:)) ?? NeuralSpeechProvider()
        #endif
        providerLanguage = language
        if let provider { wire(provider) }
        return provider != nil
    }

    private func wire(_ provider: NeuralSpeechProvider) {
        provider.onSegmentFinished = { [weak self] in self?.advance() }
        provider.onPlaybackStarted = { [weak self] in self?.isPreparing = false }
        provider.onSegmentProgress = { [weak self] progress in self?.updateProgress(progress) }
    }

    public func retryModelDownload() {
        modelManager?.retry()
    }

    /// Consume a ready pending request from an explicit foreground tap. This
    /// is the fallback for a scene-activation callback that arrives late after
    /// the model finished while the phone was locked.
    @discardableResult
    public func startPendingPlaybackIfReady() -> Bool {
        startPendingPlaybackIfReady(requiresApplicationActive: false)
    }

    private func modelStateChanged() {
        guard isWaitingForModel else { return }
        if modelManager?.isPreparationDeferred(for: .reading) == true { stop(); return }
        if case .failed = modelDownloadState.phase {
            isPreparing = false
            return
        }
        _ = startPendingPlaybackIfReady(requiresApplicationActive: true)
    }

    @discardableResult
    private func startPendingPlaybackIfReady(requiresApplicationActive: Bool) -> Bool {
        guard isWaitingForModel,
              modelDownloadState.phase == .ready,
              !requiresApplicationActive || modelManager?.isApplicationActive != false,
              let pending = pendingPlayback,
              resolveProvider()
        else { return false }
        // Consume only after the verified model can actually create a
        // provider. A transient directory/publication race must not lose the
        // user's original play intent.
        pendingPlayback = nil
        beginPlayback(pending)
        return true
    }

    private func advance() {
        spokenCount += 1
        currentSegmentText = loadedSegments.indices.contains(spokenCount)
            ? loadedSegments[spokenCount]
            : nil
        currentSegmentProgress = 0
        persistProgress()
        if spokenCount >= totalCount, totalCount > 0 {
            if provider?.skippedAudioInThisRequest == false, let chapterNumber, let mode {
                onReadingFinished?(chapterNumber, mode, passageID, providerLanguage)
            }
            // Natural completion: fully stop — halts the audio engine (battery),
            // clears the resume point, and frees the scheduler's active slot so
            // the idle-time filler can run. The bar disappears with it.
            stop()
        }
    }

    private func updateProgress(_ progress: Double) {
        guard let currentSegmentText else { return }
        let clamped = min(1, max(0, progress))
        // Publishing only when another visible character has been reached
        // avoids redrawing the full reading page for inaudible sub-frame
        // changes while retaining character-level motion.
        let characterCount = max(currentSegmentText.count, 1)
        let oldStep = Int(currentSegmentProgress * Double(characterCount))
        let newStep = Int(clamped * Double(characterCount))
        guard oldStep != newStep || clamped == 0 || clamped == 1 else { return }
        currentSegmentProgress = clamped
    }

    /// Record (or clear, on completion) the resume point for this reading.
    private func persistProgress() {
        guard let chapterNumber, let mode, totalCount > 0 else { return }
        PlaybackProgress.update(
            chapter: chapterNumber, mode: mode, language: providerLanguage,
            spoken: spokenCount, total: totalCount, passageID: passageID
        )
    }

    private func configureSession() {
        #if os(iOS)
            let session = AVAudioSession.sharedInstance()
            try? session.setCategory(.playback, mode: .spokenAudio)
            try? session.setActive(true)
        #endif
    }

    private struct PendingPlayback {
        let chapter: Int
        let mode: ReadingMode
        let segments: [String]
        let startIndex: Int
        let passageID: Int?
    }
}

#if os(iOS)
    private enum SpeechAudioSessionEvent: Sendable {
        case interruptionBegan
        case interruptionEnded(shouldResume: Bool)
        case outputUnavailable
    }

    /// Owns and removes the notification tokens even when a test or reader
    /// releases its SpeechPlayer. Callbacks are delivered on the main queue.
    private final class SpeechAudioSessionObservation {
        private let tokens: [any NSObjectProtocol]

        @MainActor
        init(onEvent: @escaping @MainActor @Sendable (SpeechAudioSessionEvent) -> Void) {
            let center = NotificationCenter.default
            let interruption = center.addObserver(forName: AVAudioSession.interruptionNotification,
                object: AVAudioSession.sharedInstance(), queue: .main) { notification in
                guard let value = notification.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
                      let type = AVAudioSession.InterruptionType(rawValue: value) else { return }
                let event: SpeechAudioSessionEvent
                switch type {
                case .began: event = .interruptionBegan
                case .ended:
                    let value = notification.userInfo?[AVAudioSessionInterruptionOptionKey] as? UInt ?? 0
                    event = .interruptionEnded(shouldResume: AVAudioSession.InterruptionOptions(rawValue: value).contains(.shouldResume))
                @unknown default: return
                }
                MainActor.assumeIsolated { onEvent(event) }
            }
            let route = center.addObserver(forName: AVAudioSession.routeChangeNotification,
                object: AVAudioSession.sharedInstance(), queue: .main) { notification in
                guard let value = notification.userInfo?[AVAudioSessionRouteChangeReasonKey] as? UInt,
                      AVAudioSession.RouteChangeReason(rawValue: value) == .oldDeviceUnavailable else { return }
                MainActor.assumeIsolated { onEvent(.outputUnavailable) }
            }
            tokens = [interruption, route]
        }

        deinit { for token in tokens { NotificationCenter.default.removeObserver(token) } }
    }
#endif
