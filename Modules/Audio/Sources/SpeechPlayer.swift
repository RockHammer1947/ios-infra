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

    /// Speed multiplier applied at playback time (1.0 = normal). Settings
    /// drives this; synthesis itself is always 1.0× so caches stay valid.
    public var rateScale: Double = 1.0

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

    public let modelDownloadState: ModelDownloadState
    public private(set) var isWaitingForModel = false

    /// `engine` is injectable for tests; nil uses the real per-language engine.
    public init(
        engine: (any NeuralTTSEngine)? = nil,
        modelManager: (any RemoteModelManaging)? = nil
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
    }

    @ObservationIgnored private let testEngine: (any NeuralTTSEngine)?

    /// 0…1 across the chapter's segments.
    public var progress: Double {
        totalCount == 0 ? 0 : min(1, Double(spokenCount) / Double(totalCount))
    }

    public func isActive(chapter: Int) -> Bool { chapterNumber == chapter }
    public func isActive(chapter: Int, mode: ReadingMode, passageID: Int? = nil) -> Bool {
        chapterNumber == chapter && self.mode == mode && self.passageID == passageID
    }

    /// A saved part-way point for this reading, if any — the UI uses it to
    /// offer 继续播放 vs 从头开始 before calling `start`.
    public func savedProgress(chapter: Int, mode: ReadingMode, passageID: Int? = nil) -> (spoken: Int, total: Int)? {
        PlaybackProgress.saved(chapter: chapter, mode: mode, passageID: passageID)
    }

    /// Quietly prepare a short opening runway for the chapter currently on
    /// screen. This is deliberately bounded (three English segments, two
    /// Chinese) so an older phone gets faster first audio without spending
    /// minutes synthesizing an entire chapter and thermally throttling itself.
    public func prepare(chapter: Int, mode: ReadingMode, lines: [String], passageID: Int? = nil) {
        guard !isPlaying, !isPreparing else { return }
        let segments = SpeechScript.segments(from: lines)
        guard !segments.isEmpty else { return }
        guard resolveProvider() else {
            modelManager?.startIfNeeded()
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
        start(chapter: chapter, mode: mode, segments: segments, startIndex: startIndex, passageID: passageID)
    }

    /// Persist a new voice and apply it immediately when a reading is active.
    /// Playback restarts at the first sentence not yet completed.
    public func switchVoice(to voice: TTSVoice) {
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
            modelManager?.startIfNeeded()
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
        if isWaitingForModel { stop(); return }
        provider?.pause()
        isPlaying = false
        isPreparing = false
        persistProgress()
    }

    public func resume() {
        let voice = TTSVoice.selected(for: providerLanguage)
        if loadedVoiceID != voice.id,
           let chapterNumber, let mode, !loadedSegments.isEmpty {
            let segments = loadedSegments
            start(chapter: chapterNumber, mode: mode, segments: segments, startIndex: spokenCount, passageID: passageID)
            return
        }
        guard let provider else {
            modelManager?.startIfNeeded()
            return
        }
        provider.resume()
        isPlaying = true
    }

    public func stop() {
        if !isWaitingForModel { persistProgress() }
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
    }

    /// Rebuild the provider when the content language changed, so the engine
    /// runs that language's model and selected voice.
    @discardableResult
    private func resolveProvider() -> Bool {
        let language = TTSLanguage.current
        #if os(iOS)
            if let modelManager,
               modelManager.state.phase != .ready || modelManager.readyDirectory == nil {
                provider = nil
                return false
            }
        #endif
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
