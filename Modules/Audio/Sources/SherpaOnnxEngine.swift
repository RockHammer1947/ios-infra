#if os(iOS)
    import AVFoundation
    import os

    /// The real neural engine: pulls each segment from the `SynthesisScheduler`
    /// (disk cache hit, or synthesize-now with priority) and plays the PCM
    /// through an `AVAudioEngine`. Pulling runs ahead of playback with a small
    /// lookahead so audio never starves, without synthesizing a whole chapter
    /// up front.
    ///
    /// Synthesis is always 1.0× (cache-stable); the reader's 语速 is applied at
    /// playback time through an `AVAudioUnitTimePitch`, so cached audio serves
    /// every speed.
    @MainActor
    public final class SherpaOnnxEngine: NeuralTTSEngine {
        public var onSegmentFinished: (@MainActor () -> Void)?
        public var onPlaybackStarted: (@MainActor () -> Void)?
        public var onSegmentProgress: (@MainActor (Double) -> Void)?
        public private(set) var isPaused = false
        public private(set) var skippedAudioInThisRequest = false

        /// Segments allowed to be scheduled-but-unfinished at once. Four short
        /// English sentences give the synthesizer enough runway to stay ahead
        /// without retaining a whole chapter of PCM in memory.
        private static let lookahead = 4

        private let audioEngine = AVAudioEngine()
        private let playerNode = AVAudioPlayerNode()
        private let timePitch = AVAudioUnitTimePitch()
        private let modelRelease: String
        // MeloTTS outputs 44.1kHz mono float PCM (both zh and en models).
        private let format = AVAudioFormat(
            commonFormat: .pcmFormatFloat32, sampleRate: 44100, channels: 1, interleaved: false
        )

        /// Bumped on every stop/speak; stale playback callbacks compare against
        /// it so a stopped chapter can't advance the next one's progress.
        private var epoch = 0
        private var speakTask: Task<Void, Never>?
        private var inFlight = 0
        private var gate: CheckedContinuation<Void, Never>?
        private var currentRequest: SpeechRequest?
        /// Ensures the loading state ends exactly once per playback request.
        private var hasStartedPlayback = false
        /// English starts after two sentence buffers are ready. This moves a
        /// little work into the visible loading state and avoids silence after
        /// a short heading while the first long sentence is still synthesizing.
        private var prebufferTarget = 1
        /// Source-frame ranges for the queued buffers. AVAudioPlayerNode's
        /// sample clock lets us turn these into smooth per-sentence progress
        /// without changing or re-running synthesis.
        private var playbackTimeline: [(start: AVAudioFramePosition, length: AVAudioFramePosition)] = []
        private var scheduledFrameCursor: AVAudioFramePosition = 0
        private var completedAudioBufferCount = 0
        private var progressTask: Task<Void, Never>?
        /// Cancels the in-flight player-path synthesis when the user switches
        /// chapters mid-segment, so the new chapter isn't queued behind it.
        private var pullCancel: MeloSynthesizer.CancelToken?

        public init(modelDirectory: URL) {
            modelRelease = modelDirectory.lastPathComponent
            audioEngine.attach(playerNode)
            audioEngine.attach(timePitch)
            audioEngine.connect(playerNode, to: timePitch, format: format)
            audioEngine.connect(timePitch, to: audioEngine.mainMixerNode, format: format)
            // Pay the model load off the critical path of the first tap.
            let synthesizer = MeloSynthesizerCache.synthesizer(for: modelDirectory)
            let release = modelRelease
            Task {
                let started = ProcessInfo.processInfo.systemUptime
                AudioDiagnostics.nativeEngine(
                    "tts_native_init_started",
                    release: release,
                    durationMilliseconds: 0,
                    result: "started"
                )
                let result = await synthesizer.warmUp()
                let duration = max(
                    0,
                    Int64((ProcessInfo.processInfo.systemUptime - started) * 1000)
                )
                AudioDiagnostics.nativeEngine(
                    result == .ready ? "tts_native_init_succeeded" : "tts_native_init_failed",
                    release: release,
                    durationMilliseconds: duration,
                    result: result.rawValue,
                    failure: result != .ready
                )
            }
        }

        @discardableResult
        public func speak(request: SpeechRequest, from startIndex: Int, rateScale: Double) -> Bool {
            // The old reading is handed to `begin(_:ending:)` below in ONE
            // atomic scheduler call — a separate playbackEnded task could race
            // in after begin and clear the new active key.
            let previous = currentRequest
            haltPlayback(notifyScheduler: false)
            epoch += 1
            let epoch = epoch
            currentRequest = request
            hasStartedPlayback = false
            skippedAudioInThisRequest = false
            let remainingCount = max(0, request.segments.count - startIndex)
            prebufferTarget = request.language == .en
                ? min(2, remainingCount)
                : min(1, remainingCount)
            timePitch.rate = Float(min(max(rateScale, 0.5), 1.5))
            Logger(subsystem: "com.rockhammerlabs.daodejing", category: "tts")
                .info("🧠 speaking ch\(request.chapter)/\(request.mode.rawValue) from seg \(startIndex) (voice \(request.voice.id))")

            guard startEngineWithRetry() else {
                Logger(subsystem: "com.rockhammerlabs.daodejing", category: "tts")
                    .fault("audio engine failed to start — playback aborted")
                return false
            }
            isPaused = false

            let pullToken = MeloSynthesizer.CancelToken()
            pullCancel = pullToken
            speakTask = Task { [weak self] in
                let prepared = await SynthesisScheduler.shared.begin(request, ending: previous)
                guard let self, epoch == self.epoch else { return }
                // A prefetched/cache-hit first segment can begin immediately:
                // the following disk reads are fast enough to fill lookahead
                // while it plays. A cold English request retains the two-buffer
                // runway needed to hide A14-class synthesis variance.
                if prepared.contains(startIndex) {
                    self.prebufferTarget = min(1, remainingCount)
                }
                for index in startIndex ..< request.segments.count {
                    guard !Task.isCancelled else { return }
                    await self.waitForLookaheadSlot()
                    guard !Task.isCancelled else { return }
                    guard let audio = await SynthesisScheduler.shared.segment(
                        of: request, at: index, cancel: pullToken
                    ) else {
                        // Failed segment: still advance progress so the
                        // player's segment count stays in step.
                        self.segmentDone(epoch: epoch)
                        continue
                    }
                    self.schedule(audio, epoch: epoch)
                }
                // If one of the prebuffer segments failed, play whatever was
                // successfully queued rather than leaving the UI loading.
                self.startQueuedPlayback(epoch: epoch, force: true)
            }
            return true
        }

        /// One retry after re-activating the audio session: recovers from a
        /// deactivated session (interruption teardown) without user action.
        private func startEngineWithRetry() -> Bool {
            if startEngine() { return true }
            try? AVAudioSession.sharedInstance().setActive(true)
            return startEngine()
        }

        public func pause() {
            playerNode.pause()
            isPaused = true
            // Nothing is consuming audio — let the filler use the idle time.
            let request = currentRequest
            Task { await SynthesisScheduler.shared.playbackEnded(request) }
        }

        public func resume() {
            guard startEngine() else { return }
            if let request = currentRequest {
                Task { _ = await SynthesisScheduler.shared.begin(request) }
            }
            isPaused = false
            if hasStartedPlayback {
                playerNode.play()
            } else {
                startQueuedPlayback(epoch: epoch, force: true)
            }
        }

        public func stop() {
            haltPlayback(notifyScheduler: true)
        }

        // MARK: - Playback plumbing

        private func schedule(_ audio: SpeechAudio, epoch: Int) {
            guard epoch == self.epoch,
                  !audio.samples.isEmpty,
                  let format,
                  let buffer = AVAudioPCMBuffer(
                      pcmFormat: format, frameCapacity: AVAudioFrameCount(audio.samples.count)
                  ),
                  let channel = buffer.floatChannelData
            else { return }
            buffer.frameLength = AVAudioFrameCount(audio.samples.count)
            audio.samples.withUnsafeBufferPointer { source in
                guard let baseAddress = source.baseAddress else { return }
                channel[0].update(from: baseAddress, count: source.count)
            }

            let frameLength = AVAudioFramePosition(buffer.frameLength)
            playbackTimeline.append((start: scheduledFrameCursor, length: frameLength))
            scheduledFrameCursor += frameLength
            inFlight += 1
            playerNode.scheduleBuffer(buffer, completionCallbackType: .dataPlayedBack) { [weak self] _ in
                Task { @MainActor in self?.segmentDone(epoch: epoch, playedAudio: true) }
            }
            startQueuedPlayback(epoch: epoch)
        }

        private func startQueuedPlayback(epoch: Int, force: Bool = false) {
            guard epoch == self.epoch,
                  !hasStartedPlayback,
                  !isPaused,
                  inFlight > 0,
                  force || inFlight >= prebufferTarget
            else { return }
            playerNode.play()
            hasStartedPlayback = true
            startProgressUpdates(epoch: epoch)
            onPlaybackStarted?()
        }

        /// A segment finished playing (or was skipped): advance progress and
        /// free a lookahead slot — unless a stop() invalidated this epoch.
        private func segmentDone(epoch: Int, playedAudio: Bool = false) {
            guard epoch == self.epoch else { return }
            if playedAudio {
                onSegmentProgress?(1)
                completedAudioBufferCount += 1
            } else {
                skippedAudioInThisRequest = true
            }
            inFlight = max(0, inFlight - 1)
            gate?.resume()
            gate = nil
            onSegmentFinished?()
        }

        private func startProgressUpdates(epoch: Int) {
            progressTask?.cancel()
            progressTask = Task { [weak self] in
                while !Task.isCancelled {
                    self?.publishProgress(epoch: epoch)
                    try? await Task.sleep(for: .milliseconds(50))
                }
            }
        }

        private func publishProgress(epoch: Int) {
            guard epoch == self.epoch,
                  !isPaused,
                  playbackTimeline.indices.contains(completedAudioBufferCount),
                  let renderTime = playerNode.lastRenderTime,
                  let playerTime = playerNode.playerTime(forNodeTime: renderTime)
            else { return }

            let item = playbackTimeline[completedAudioBufferCount]
            guard item.length > 0 else { return }
            let elapsed = playerTime.sampleTime - item.start
            let progress = min(1, max(0, Double(elapsed) / Double(item.length)))
            onSegmentProgress?(progress)
        }

        private func waitForLookaheadSlot() async {
            guard inFlight >= Self.lookahead else { return }
            await withCheckedContinuation { gate = $0 }
        }

        private func startEngine() -> Bool {
            guard !audioEngine.isRunning else { return true }
            audioEngine.prepare()
            do {
                try audioEngine.start()
                return true
            } catch {
                AudioDiagnostics.nativeEngine(
                    "tts_audio_engine_failed",
                    release: modelRelease,
                    durationMilliseconds: 0,
                    result: "audio_engine_start_failed",
                    failure: true
                )
                return false
            }
        }

        private func haltPlayback(notifyScheduler: Bool) {
            epoch += 1
            pullCancel?.cancel()
            pullCancel = nil
            speakTask?.cancel()
            speakTask = nil
            progressTask?.cancel()
            progressTask = nil
            gate?.resume()
            gate = nil
            inFlight = 0
            playbackTimeline.removeAll(keepingCapacity: true)
            scheduledFrameCursor = 0
            completedAudioBufferCount = 0
            playerNode.stop()
            audioEngine.stop()
            isPaused = false
            if notifyScheduler {
                let request = currentRequest
                Task { await SynthesisScheduler.shared.playbackEnded(request) }
            }
            currentRequest = nil
            hasStartedPlayback = false
        }
    }
#endif
