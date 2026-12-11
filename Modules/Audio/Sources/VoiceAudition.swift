import AVFoundation
import Observation

/// Plays a short one-shot sample of a voice so the reader can pick by ear in
/// Settings. Synthesizes `TTSVoice.sampleText` through the same cached
/// MeloTTS synthesizer the reader uses, into its own small player — fully
/// independent of `SpeechPlayer`'s chapter playback.
@MainActor
@Observable
public final class VoiceAudition {
    /// The voice currently being synthesized or played, if any (drives the UI).
    public private(set) var playingVoiceID: String?
    public private(set) var isWaitingForModel = false
    public let modelDownloadState: ModelDownloadState

    @ObservationIgnored private let modelManager: (any RemoteModelManaging)?
    @ObservationIgnored private var modelObserver: UUID?
    @ObservationIgnored private var pendingVoice: TTSVoice?
    @ObservationIgnored private var pendingLanguage: TTSLanguage?
    @ObservationIgnored private var pendingSampleText: String?

    public init(modelManager: (any RemoteModelManaging)? = nil) {
        #if os(iOS)
            let manager = modelManager ?? RemoteModelManager.shared
            self.modelManager = manager
            modelDownloadState = manager.state
        #else
            self.modelManager = modelManager
            modelDownloadState = modelManager?.state ?? ModelDownloadState(phase: .ready)
        #endif
        modelObserver = modelDownloadState.observe { [weak self] in self?.modelStateChanged() }
        #if os(iOS)
            configurePlayer()
        #endif
    }

    #if os(iOS)
        @ObservationIgnored private let audioEngine = AVAudioEngine()
        @ObservationIgnored private let playerNode = AVAudioPlayerNode()
        @ObservationIgnored private let format = AVAudioFormat(
            commonFormat: .pcmFormatFloat32, sampleRate: 44100, channels: 1, interleaved: false
        )
        /// Invalidates in-flight synthesis/completion when a newer audition starts.
        @ObservationIgnored private var epoch = 0

        private func configurePlayer() {
            audioEngine.attach(playerNode)
            audioEngine.connect(playerNode, to: audioEngine.mainMixerNode, format: format)
        }

        /// Synthesize and play `voice` reading the language's sample line.
        /// Tapping the voice that's already playing stops it instead.
        public func toggle(
            _ voice: TTSVoice,
            language: TTSLanguage,
            sampleText: String? = nil
        ) {
            if playingVoiceID == voice.id {
                stop()
                return
            }
            stop()
            guard modelDownloadState.phase == .ready,
                  modelManager?.readyDirectory != nil
            else {
                pendingVoice = voice
                pendingLanguage = language
                pendingSampleText = sampleText
                playingVoiceID = voice.id
                isWaitingForModel = true
                modelManager?.requestPreparation(for: .voicePreview)
                return
            }
            beginSynthesis(voice, language: language, sampleText: sampleText)
        }

        private func beginSynthesis(
            _ voice: TTSVoice,
            language: TTSLanguage,
            sampleText: String? = nil
        ) {
            guard let modelDirectory = modelManager?.readyDirectory else { return }
            epoch += 1
            let epoch = epoch
            playingVoiceID = voice.id
            isWaitingForModel = false
            pendingVoice = nil
            pendingLanguage = nil
            pendingSampleText = nil
            // The audition needs the synthesizer now — pause background fill.
            Task { await SynthesisScheduler.shared.auditionStarted() }

            let session = AVAudioSession.sharedInstance()
            try? session.setCategory(.playback, mode: .spokenAudio)
            try? session.setActive(true)

            let synthesizer = MeloSynthesizerCache.synthesizer(for: modelDirectory)
            let text = sampleText ?? TTSVoice.sampleText(for: language)
            Task { [weak self] in
                guard let audio = try? await synthesizer.generate(
                    text: text, speakerID: voice.sid, speed: 1.0
                ) else {
                    await MainActor.run { self?.finished(epoch: epoch) }
                    return
                }
                await MainActor.run { self?.play(audio, epoch: epoch) }
            }
        }

        public func stop() {
            let wasActive = playingVoiceID != nil
            epoch += 1
            playerNode.stop()
            audioEngine.stop()
            playingVoiceID = nil
            pendingVoice = nil
            pendingLanguage = nil
            pendingSampleText = nil
            isWaitingForModel = false
            modelManager?.cancelPreparationIntent(for: .voicePreview)
            if wasActive {
                Task { await SynthesisScheduler.shared.auditionEnded() }
            }
        }

        private func play(_ audio: SpeechAudio, epoch: Int) {
            guard epoch == self.epoch, let format,
                  let buffer = AVAudioPCMBuffer(
                      pcmFormat: format, frameCapacity: AVAudioFrameCount(audio.samples.count)
                  ), let destination = buffer.floatChannelData?[0]
            else { return }
            buffer.frameLength = AVAudioFrameCount(audio.samples.count)
            audio.samples.withUnsafeBufferPointer { source in
                guard let baseAddress = source.baseAddress else { return }
                destination.update(from: baseAddress, count: source.count)
            }
            audioEngine.prepare()
            guard (try? audioEngine.start()) != nil else {
                finished(epoch: epoch)
                return
            }
            playerNode.play()
            playerNode.scheduleBuffer(buffer, completionCallbackType: .dataPlayedBack) { [weak self] _ in
                Task { @MainActor in self?.finished(epoch: epoch) }
            }
        }

        private func finished(epoch: Int) {
            guard epoch == self.epoch else { return }
            playerNode.stop()
            audioEngine.stop()
            playingVoiceID = nil
            isWaitingForModel = false
            // Audition done. The visible reader will schedule a fresh bounded
            // prefetch when appropriate; stale chapter work is not resumed.
            Task { await SynthesisScheduler.shared.auditionEnded() }
        }

        private func modelStateChanged() {
            guard isWaitingForModel else { return }
            if modelManager?.isPreparationDeferred(for: .voicePreview) == true { stop(); return }
            guard modelDownloadState.phase == .ready,
                  modelManager?.isApplicationActive != false,
                  let voice = pendingVoice,
                  let language = pendingLanguage
            else { return }
            beginSynthesis(voice, language: language, sampleText: pendingSampleText)
        }

        public func retryModelDownload() {
            modelManager?.retry()
        }
    #else
        public func toggle(_: TTSVoice, language _: TTSLanguage, sampleText _: String? = nil) {}
        public func stop() {}
        public func retryModelDownload() { modelManager?.retry() }
        private func modelStateChanged() {}
    #endif
}
