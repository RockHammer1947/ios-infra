import AVFoundation

/// Synthesis engine behind the speech provider. On iOS this is
/// `SherpaOnnxEngine`, pulling cached-or-synthesized MeloTTS segments through
/// the `SynthesisScheduler`. On macOS (no xcframework) and in tests,
/// `PlaceholderNeuralEngine` keeps the pipeline — playback control and
/// progress — exercisable.
@MainActor
public protocol NeuralTTSEngine: AnyObject {
    var onSegmentFinished: (@MainActor () -> Void)? { get set }
    /// Called when the first audio buffer is ready to be heard. Neural models
    /// can take noticeable time to synthesize that buffer after `speak`.
    var onPlaybackStarted: (@MainActor () -> Void)? { get set }
    /// 0...1 playback position inside the sentence currently being heard.
    /// This drives the reader's progressive text highlight.
    var onSegmentProgress: (@MainActor (Double) -> Void)? { get set }
    var isPaused: Bool { get }
    /// A failed sentence may advance the progress bar, but is not evidence of a full listen.
    var skippedAudioInThisRequest: Bool { get }
    /// False when playback could not start (e.g. the audio engine failed) —
    /// the caller must reset its state instead of showing a zombie "playing".
    @discardableResult
    func speak(request: SpeechRequest, from startIndex: Int, rateScale: Double) -> Bool
    func pause()
    func resume()
    func stop()
}

extension NeuralTTSEngine {
    public var skippedAudioInThisRequest: Bool { false }
}

/// Fallback engine for destinations without the sherpa-onnx xcframework
/// (currently macOS) and for tests: Apple's synthesizer in the content
/// language, no caching. iOS always uses the real `SherpaOnnxEngine`.
@MainActor
public final class PlaceholderNeuralEngine: NSObject, NeuralTTSEngine {
    public var onSegmentFinished: (@MainActor () -> Void)?
    public var onPlaybackStarted: (@MainActor () -> Void)?
    public var onSegmentProgress: (@MainActor (Double) -> Void)?
    private let synthesizer = AVSpeechSynthesizer()

    override public init() {
        super.init()
        synthesizer.delegate = self
    }

    public var isPaused: Bool { synthesizer.isPaused }

    @discardableResult
    public func speak(request: SpeechRequest, from startIndex: Int, rateScale: Double) -> Bool {
        let scale = Float(min(max(rateScale, 0.5), 1.5))
        for segment in request.segments.dropFirst(startIndex) {
            let utterance = AVSpeechUtterance(string: segment)
            utterance.voice = AVSpeechSynthesisVoice(language: SpeechLanguage.current)
            utterance.rate = AVSpeechUtteranceDefaultSpeechRate * 0.92 * scale
            utterance.postUtteranceDelay = 0.15
            synthesizer.speak(utterance)
        }
        return true
    }

    public func pause() { synthesizer.pauseSpeaking(at: .word) }
    public func resume() { synthesizer.continueSpeaking() }
    public func stop() { synthesizer.stopSpeaking(at: .immediate) }
}

extension PlaceholderNeuralEngine: AVSpeechSynthesizerDelegate {
    public nonisolated func speechSynthesizer(
        _: AVSpeechSynthesizer,
        didStart _: AVSpeechUtterance
    ) {
        Task { @MainActor in
            self.onSegmentProgress?(0)
            self.onPlaybackStarted?()
        }
    }

    public nonisolated func speechSynthesizer(
        _: AVSpeechSynthesizer,
        willSpeakRangeOfSpeechString characterRange: NSRange,
        utterance: AVSpeechUtterance
    ) {
        let length = max(utterance.speechString.utf16.count, 1)
        let progress = min(1, Double(NSMaxRange(characterRange)) / Double(length))
        Task { @MainActor in self.onSegmentProgress?(progress) }
    }

    public nonisolated func speechSynthesizer(
        _: AVSpeechSynthesizer,
        didFinish _: AVSpeechUtterance
    ) {
        Task { @MainActor in
            self.onSegmentProgress?(1)
            self.onSegmentFinished?()
        }
    }
}

/// The app's one speech backend: the verified, locally installed MeloTTS model
/// for the current content language (no system-voice fallback).
@MainActor
public final class NeuralSpeechProvider {
    public var onSegmentFinished: (@MainActor () -> Void)? {
        get { engine.onSegmentFinished }
        set { engine.onSegmentFinished = newValue }
    }

    public var onPlaybackStarted: (@MainActor () -> Void)? {
        get { engine.onPlaybackStarted }
        set { engine.onPlaybackStarted = newValue }
    }

    public var onSegmentProgress: (@MainActor (Double) -> Void)? {
        get { engine.onSegmentProgress }
        set { engine.onSegmentProgress = newValue }
    }

    private let engine: any NeuralTTSEngine

    public init(engine: any NeuralTTSEngine) {
        self.engine = engine
    }

    #if os(iOS)
        /// Production engines are created only from an integrity-checked,
        /// atomically installed remote model directory.
        public init(modelDirectory: URL) {
            engine = SherpaOnnxEngine(modelDirectory: modelDirectory)
        }
    #else
        public init() {
            engine = PlaceholderNeuralEngine()
        }
    #endif

    public var isPaused: Bool { engine.isPaused }
    var skippedAudioInThisRequest: Bool { engine.skippedAudioInThisRequest }

    @discardableResult
    public func speak(request: SpeechRequest, from startIndex: Int, rateScale: Double) -> Bool {
        engine.speak(request: request, from: startIndex, rateScale: rateScale)
    }

    public func pause() { engine.pause() }
    public func resume() { engine.resume() }
    public func stop() { engine.stop() }
}
