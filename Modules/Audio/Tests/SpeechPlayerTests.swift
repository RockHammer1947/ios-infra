import Foundation
import Testing
@testable import Audio

private struct FakeSpokenRequest {
    let chapter: Int
    let mode: ReadingMode
    let startIndex: Int
    let rate: Double
    let passageID: Int?
}

/// Scripted engine for `SpeechPlayer` tests: records speak calls; the test
/// fires playback callbacks by hand.
@MainActor
private final class FakeEngine: NeuralTTSEngine {
    var onSegmentFinished: (@MainActor () -> Void)?
    var onPlaybackStarted: (@MainActor () -> Void)?
    var onSegmentProgress: (@MainActor (Double) -> Void)?
    var isPaused = false
    var spoken: [FakeSpokenRequest] = []
    var stopCount = 0

    @discardableResult
    func speak(request: SpeechRequest, from startIndex: Int, rateScale: Double) -> Bool {
        spoken.append(FakeSpokenRequest(
            chapter: request.chapter,
            mode: request.mode,
            startIndex: startIndex,
            rate: rateScale,
            passageID: request.passageID
        ))
        isPaused = false
        return true
    }

    func pause() { isPaused = true }
    func resume() { isPaused = false }
    func stop() { stopCount += 1; isPaused = false }

    func finishSegment() { onSegmentFinished?() }
    func startPlayback() { onPlaybackStarted?() }
    func reportProgress(_ progress: Double) { onSegmentProgress?(progress) }
}

@MainActor
private final class FakeRemoteModelManager: RemoteModelManaging {
    let state: ModelDownloadState
    private(set) var startCount = 0
    private(set) var retryCount = 0
    var readyDirectory: URL?
    var isApplicationActive: Bool

    init(phase: ModelDownloadPhase = .downloading, isApplicationActive: Bool = true) {
        state = ModelDownloadState(totalBytes: 100)
        state.transition(to: phase, downloadedBytes: 20)
        self.isApplicationActive = isApplicationActive
    }

    func startIfNeeded() { startCount += 1 }
    func retry() { retryCount += 1 }
    func setAllowsCellularAccess(_: Bool) {}

    func markReady() {
        readyDirectory = FileManager.default.temporaryDirectory
        state.transition(to: .ready, downloadedBytes: 100)
    }

    func setApplicationActive(_ active: Bool) {
        isApplicationActive = active
        state.notifyObservers()
    }
}

@MainActor
private struct GatedPlayerFixture {
    let player: SpeechPlayer
    let engine: FakeEngine
    let model: FakeRemoteModelManager
}

@Suite("SpeechPlayer")
@MainActor
struct SpeechPlayerTests {
    private func makePlayer() -> (SpeechPlayer, FakeEngine) {
        let engine = FakeEngine()
        let player = SpeechPlayer(engine: engine)
        return (player, engine)
    }

    private func makeGatedPlayer(active: Bool = true) -> GatedPlayerFixture {
        let engine = FakeEngine()
        let model = FakeRemoteModelManager(isApplicationActive: active)
        let player = SpeechPlayer(engine: engine, modelManager: model)
        return GatedPlayerFixture(player: player, engine: engine, model: model)
    }

    @Test("Model download gates playback and a second tap cancels only the pending intent")
    func modelDownloadGateCanBeCancelled() {
        let fixture = makeGatedPlayer()

        fixture.player.toggle(chapter: 981, mode: .original, lines: ["One.", "Two."])

        #expect(fixture.player.isWaitingForModel)
        #expect(fixture.player.isActive(chapter: 981, mode: .original))
        #expect(fixture.engine.spoken.isEmpty)
        #expect(fixture.model.startCount == 1)

        fixture.player.toggle(chapter: 981, mode: .original, lines: ["One.", "Two."])
        #expect(!fixture.player.isWaitingForModel)
        #expect(fixture.player.chapterNumber == nil)
        #expect(fixture.engine.spoken.isEmpty)
        #expect(fixture.model.startCount == 1, "cancelling playback must not cancel or restart the download")
    }

    @Test("Only the latest pending reading starts once when the model becomes ready")
    func latestPendingAutoStartsOnce() {
        let fixture = makeGatedPlayer()

        fixture.player.start(chapter: 982, mode: .original, lines: ["Old."])
        fixture.player.start(chapter: 983, mode: .interpretation, lines: ["Latest."])
        fixture.model.markReady()
        fixture.model.state.notifyObservers()

        #expect(fixture.engine.spoken.count == 1)
        #expect(fixture.engine.spoken.last?.chapter == 983)
        #expect(fixture.engine.spoken.last?.mode == .interpretation)
        #expect(!fixture.player.isWaitingForModel)
    }

    @Test("Ready in the background waits for foreground and never restores intent after relaunch")
    func foregroundAndRelaunchGate() {
        let fixture = makeGatedPlayer(active: false)
        fixture.player.start(chapter: 984, mode: .original, lines: ["Wait."])

        fixture.model.markReady()
        #expect(fixture.engine.spoken.isEmpty)
        fixture.model.setApplicationActive(true)
        #expect(fixture.engine.spoken.count == 1)
        fixture.model.state.notifyObservers()
        #expect(fixture.engine.spoken.count == 1, "ready notifications must not replay a consumed intent")

        let relaunchedEngine = FakeEngine()
        _ = SpeechPlayer(engine: relaunchedEngine, modelManager: fixture.model)
        fixture.model.state.notifyObservers()
        #expect(relaunchedEngine.spoken.isEmpty, "a new process/player has no persisted playback intent")
    }

    @Test("A tap starts ready pending narration when the foreground callback was missed")
    func readyPendingTapStartsPlayback() {
        let fixture = makeGatedPlayer(active: false)
        fixture.player.start(chapter: 986, mode: .original, lines: ["Begin when ready."])

        fixture.model.markReady()
        #expect(fixture.player.isWaitingForModel)
        #expect(fixture.engine.spoken.isEmpty)

        fixture.player.toggle(chapter: 986, mode: .original, lines: ["Begin when ready."])

        #expect(fixture.engine.spoken.count == 1)
        #expect(!fixture.player.isWaitingForModel)
        #expect(fixture.player.isPlaying)
    }

    @Test("Stop or context change cancels pending playback while download continues")
    func pendingContextCancellation() {
        let fixture = makeGatedPlayer()
        fixture.player.start(chapter: 985, mode: .original, lines: ["Old."])
        fixture.player.stop()
        fixture.model.markReady()

        #expect(fixture.engine.spoken.isEmpty)
        #expect(fixture.model.startCount == 1)
    }

    @Test("Start sets identity; finished segments persist then clear progress")
    func progressLifecycle() {
        let chapter = 971
        defer { PlaybackProgress.clear(chapter: chapter, mode: .original) }
        let (player, engine) = makePlayer()

        player.start(chapter: chapter, mode: .original, lines: ["一。二。三。"])
        #expect(player.isActive(chapter: chapter, mode: .original))
        #expect(player.totalCount == 3)
        #expect(player.isPlaying)
        #expect(player.isPreparing)
        #expect(player.currentSegmentText == "一。")
        #expect(engine.spoken.last?.startIndex == 0)

        engine.startPlayback()
        #expect(!player.isPreparing)
        engine.reportProgress(0.5)
        #expect(player.currentSegmentProgress == 0.5)

        engine.finishSegment()
        #expect(player.spokenCount == 1)
        #expect(player.currentSegmentText == "二。")
        #expect(player.currentSegmentProgress == 0)
        let saved = player.savedProgress(chapter: chapter, mode: .original)
        #expect(saved?.spoken == 1)
        #expect(saved?.total == 3)

        engine.finishSegment()
        engine.finishSegment()
        #expect(!player.isPlaying, "completing all segments ends playback")
        #expect(
            player.savedProgress(chapter: chapter, mode: .original) == nil,
            "completion must clear the resume point"
        )
        #expect(engine.stopCount >= 1, "completion must stop the engine")
        #expect(player.chapterNumber == nil)
        #expect(player.currentSegmentText == nil)
        #expect(player.currentSegmentProgress == 0)
    }

    @Test("Resume from a saved index: progress starts there, engine told to skip")
    func resumeFromIndex() {
        let chapter = 972
        defer { PlaybackProgress.clear(chapter: chapter, mode: .interpretation) }
        let (player, engine) = makePlayer()

        player.start(chapter: chapter, mode: .interpretation, lines: ["一。二。三。四。"], startIndex: 2)
        #expect(player.spokenCount == 2)
        #expect(engine.spoken.last?.startIndex == 2)
        #expect(engine.spoken.last?.mode == .interpretation)

        engine.finishSegment()
        engine.finishSegment()
        #expect(!player.isPlaying)
        #expect(player.savedProgress(chapter: chapter, mode: .interpretation) == nil)
        #expect(engine.stopCount >= 1, "completion must stop the engine")
    }

    @Test("Toggle: same reading pauses/resumes; different mode restarts")
    func toggleSemantics() {
        let chapter = 973
        defer {
            PlaybackProgress.clear(chapter: chapter, mode: .original)
            PlaybackProgress.clear(chapter: chapter, mode: .interpretation)
        }
        let (player, engine) = makePlayer()

        player.toggle(chapter: chapter, mode: .original, lines: ["一。二。"])
        #expect(engine.spoken.count == 1)

        player.toggle(chapter: chapter, mode: .original, lines: ["一。二。"])
        #expect(!player.isPlaying, "second toggle pauses")
        #expect(engine.isPaused)

        player.toggle(chapter: chapter, mode: .original, lines: ["一。二。"])
        #expect(player.isPlaying, "third toggle resumes")
        #expect(engine.spoken.count == 1, "pause/resume must not restart")

        player.toggle(chapter: chapter, mode: .interpretation, lines: ["解。读。"])
        #expect(engine.spoken.count == 2)
        #expect(engine.spoken.last?.mode == .interpretation)
    }

    @Test("Changing voice during playback restarts at the current sentence")
    func liveVoiceSwitch() {
        let chapter = 975
        UserDefaults.standard.set("en", forKey: "contentLanguage")
        defer {
            PlaybackProgress.clear(chapter: chapter, mode: .original, language: .en)
            UserDefaults.standard.removeObject(forKey: "contentLanguage")
            UserDefaults.standard.removeObject(forKey: TTSVoice.defaultsKey(.en))
        }
        let (player, engine) = makePlayer()

        player.start(chapter: chapter, mode: .original, lines: ["One.", "Two.", "Three."])
        engine.startPlayback()
        engine.finishSegment()
        player.switchVoice(to: TTSVoice.english[1])

        #expect(TTSVoice.selected(for: .en).id == "en-br")
        #expect(engine.spoken.last?.startIndex == 1)
        #expect(player.isPreparing)
        #expect(player.isPlaying)
        #expect(player.chapterNumber == chapter)
    }

    @Test("Stop mid-way keeps the resume point")
    func stopKeepsResumePoint() {
        let chapter = 974
        defer { PlaybackProgress.clear(chapter: chapter, mode: .original) }
        let (player, engine) = makePlayer()

        player.start(chapter: chapter, mode: .original, lines: ["一。二。三。"])
        engine.finishSegment()
        player.stop()

        #expect(player.chapterNumber == nil)
        let saved = player.savedProgress(chapter: chapter, mode: .original)
        #expect(saved?.spoken == 1)
        #expect(saved?.total == 3)
    }

    @Test("A pending story retains its passage identity and independent resume point")
    func pendingStoryRetainsPassage() {
        let chapter = 975
        defer { PlaybackProgress.clear(chapter: chapter, mode: .story, passageID: 2) }
        let fixture = makeGatedPlayer()
        fixture.player.start(chapter: chapter, mode: .story, lines: ["First.", "Second."], passageID: 2)
        #expect(fixture.player.isWaitingForModel)
        fixture.model.markReady()
        #expect(fixture.engine.spoken.last?.passageID == 2)
        #expect(fixture.player.isActive(chapter: chapter, mode: .story, passageID: 2))
        #expect(!fixture.player.isActive(chapter: chapter, mode: .story))
        fixture.engine.finishSegment()
        fixture.player.stop()
        #expect(fixture.player.savedProgress(chapter: chapter, mode: .story, passageID: 2)?.spoken == 1)
        #expect(fixture.player.savedProgress(chapter: chapter, mode: .story, passageID: 1) == nil)
        #expect(fixture.player.passageID == nil)
    }
}

@Suite("Voice audition model gate")
@MainActor
struct VoiceAuditionModelGateTests {
    @Test("Audition waits on the shared model state and a second tap cancels its intent")
    func waitingAuditionCanBeCancelled() {
        let model = FakeRemoteModelManager()
        let audition = VoiceAudition(modelManager: model)
        let voice = TTSVoice.fallback(for: .en)

        audition.toggle(voice, language: .en)
        #expect(audition.isWaitingForModel)
        #expect(audition.playingVoiceID == voice.id)
        #expect(model.startCount == 1)

        audition.toggle(voice, language: .en)
        #expect(!audition.isWaitingForModel)
        #expect(audition.playingVoiceID == nil)
        #expect(model.startCount == 1, "cancelling preview leaves the shared download running")
    }

    @Test("A failed audition download exposes the same Retry action")
    func auditionRetry() {
        let model = FakeRemoteModelManager(phase: .failed(.network))
        let audition = VoiceAudition(modelManager: model)

        audition.toggle(TTSVoice.fallback(for: .en), language: .en)
        audition.retryModelDownload()

        #expect(audition.isWaitingForModel)
        #expect(audition.modelDownloadState.canRetry)
        #expect(model.retryCount == 1)
    }
}
