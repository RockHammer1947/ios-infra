#if os(iOS)
    import Foundation
    import os

    /// Synthesizes one text segment. The production implementation wraps the
    /// MeloTTS synthesizer; tests inject a fake to exercise the scheduler
    /// without the 163MB model.
    protocol SegmentSynthesizing: Sendable {
        func synthesize(
            text: String,
            voice: TTSVoice,
            language: TTSLanguage,
            modelDirectory: URL?,
            cancel: MeloSynthesizer.CancelToken?
        ) async throws -> SpeechAudio
    }

    /// Production synthesis: the cached MeloTTS session for the verified local
    /// model, always at speed 1.0 (playback applies the reader's 语速).
    struct MeloSegmentSynthesizer: SegmentSynthesizing {
        private let log = Logger(subsystem: "com.rockhammerlabs.daodejing", category: "tts-performance")

        func synthesize(
            text: String,
            voice: TTSVoice,
            language: TTSLanguage,
            modelDirectory: URL?,
            cancel: MeloSynthesizer.CancelToken?
        ) async throws -> SpeechAudio {
            let remoteDirectory: URL? = if modelDirectory == nil {
                await MainActor.run { RemoteModelManager.shared.readyDirectory }
            } else {
                nil
            }
            guard let modelDirectory = modelDirectory ?? remoteDirectory else {
                throw MeloSynthesizer.MeloError.modelMissing
            }
            let synthesizer = await MeloSynthesizerCache.synthesizer(for: modelDirectory)
            let started = ProcessInfo.processInfo.systemUptime
            let audio = try await synthesizer.generate(
                text: text, speakerID: voice.sid, speed: 1.0, cancel: cancel
            )
            let elapsed = ProcessInfo.processInfo.systemUptime - started
            let audioSeconds = Double(audio.samples.count) / max(audio.sampleRate, 1)
            let rtf = audioSeconds > 0 ? elapsed / audioSeconds : 0
            let message = String(
                format: "⚡️ %@/%@ %.2fs → %.2fs audio · RTF %.2f · thermal %@ · lowPower %@",
                language.rawValue, voice.id, elapsed, audioSeconds, rtf,
                Self.thermalLabel, ProcessInfo.processInfo.isLowPowerModeEnabled ? "yes" : "no"
            )
            log.info("\(message, privacy: .public)")
            return audio
        }

        private static var thermalLabel: String {
            switch ProcessInfo.processInfo.thermalState {
            case .nominal: return "nominal"
            case .fair: return "fair"
            case .serious: return "serious"
            case .critical: return "critical"
            @unknown default: return "unknown"
            }
        }
    }

    /// The synthesis queue behind all playback:
    ///
    /// - The **player path** (`segment(of:at:)`) is authoritative: cache hit →
    ///   load from disk; miss → synthesize now, persist, return. Whatever the
    ///   player produces is cached, so a fully-played chapter is a fully-cached
    ///   chapter for free.
    /// - The **prefetch path** prepares only a short runway of missing segments
    ///   while playback is idle. Older devices must not synthesize an entire
    ///   English chapter in the background: that sustained CPU load heats the
    ///   phone and makes the next foreground inference slower. Starting
    ///   playback cancels prefetch within milliseconds through sherpa's
    ///   cooperative callback.
    /// - Prepared segments survive relaunches implicitly because the segment
    ///   files themselves are the state.
    actor SynthesisScheduler {
        static let shared = SynthesisScheduler()

        private let cache: TTSCache
        private let synthesizer: any SegmentSynthesizing
        private let log = Logger(subsystem: "com.rockhammerlabs.daodejing", category: "tts")

        /// The request playback is currently pulling from, if any.
        private var activeKey: TTSCacheKey?
        /// One bounded, low-priority prefetch job. A newer visible chapter,
        /// playback, or voice audition invalidates it immediately.
        private var prefetchTask: Task<Void, Never>?
        private var prefetchCancel: MeloSynthesizer.CancelToken?
        private var prefetchRevision = 0

        init(cache: TTSCache = .shared, synthesizer: any SegmentSynthesizing = MeloSegmentSynthesizer()) {
            self.cache = cache
            self.synthesizer = synthesizer
        }

        // MARK: - Player path (priority)

        /// Playback is starting on `request`: mark it active (pausing
        /// background prefetch) and report cached progress. `ending` stays in
        /// the atomic API so a stale stop notification cannot clear the new
        /// active key; the old request needs no further background work.
        func begin(_ request: SpeechRequest, ending _: SpeechRequest? = nil) async -> Set<Int> {
            activeKey = request.cacheKey
            cancelPrefetch() // yield the synthesizer to the player now
            return await cache.preparedIndices(for: request)
        }

        /// One segment for the active playback: cache hit or synthesize-now.
        /// `cancel` lets the engine abandon an in-flight synthesis when the
        /// user switches chapters mid-segment.
        func segment(
            of request: SpeechRequest, at index: Int, cancel: MeloSynthesizer.CancelToken? = nil
        ) async -> SpeechAudio? {
            if let cached = await cache.loadSegment(key: request.cacheKey, index: index) {
                return cached
            }
            guard index < request.segments.count else { return nil }
            guard let audio = try? await synthesizer.synthesize(
                text: request.segments[index],
                voice: request.voice,
                language: request.language,
                modelDirectory: request.modelDirectory,
                cancel: cancel
            ) else { return nil }
            await cache.storeSegment(key: request.cacheKey, index: index, audio: audio)
            return audio
        }

        /// Playback stopped/paused/finished: prepare only the next few missing
        /// segments. This gives resume a runway without running the CPU for an
        /// entire chapter while the user is merely reading.
        func playbackEnded(_ request: SpeechRequest?) {
            if let request {
                // A stop notification is dispatched asynchronously. If a new
                // reading began before this actor received the old notification,
                // it must not clear the new reading's active slot.
                if let activeKey {
                    guard activeKey == request.cacheKey else { return }
                    self.activeKey = nil
                }
            } else {
                guard activeKey == nil else { return }
            }
            guard let request else { return }
            schedulePrefetch(request, count: Self.prefetchCount(for: request.language))
        }

        /// Internal visibility for deterministic scheduler regression tests.
        func isPlaybackActive(_ request: SpeechRequest) -> Bool {
            activeKey == request.cacheKey
        }

        /// The audition player briefly needs the synthesizer too.
        func auditionStarted() {
            cancelPrefetch()
        }

        /// Audition completion never restarts stale background work. The next
        /// visible chapter or stopped playback will schedule a fresh runway.
        func auditionEnded() {
            // Deliberately empty.
        }

        // MARK: - Bounded idle prefetch

        /// Prepare the opening runway of the visible chapter before the user
        /// taps play. Explicit `count` keeps this API deterministic in tests.
        func prefetch(_ request: SpeechRequest, count: Int) {
            schedulePrefetch(request, count: count)
        }

        private func schedulePrefetch(_ request: SpeechRequest, count: Int) {
            cancelPrefetch()
            guard activeKey == nil, count >= 1, Self.allowsSpeculativeSynthesis else { return }
            prefetchRevision += 1
            let revision = prefetchRevision
            prefetchTask = Task(priority: .utility) { [weak self] in
                guard let self else { return }
                await self.runPrefetch(request, count: count, revision: revision)
            }
        }

        private func runPrefetch(_ request: SpeechRequest, count: Int, revision: Int) async {
            let missing = await cache.missingIndices(for: request)
            for index in missing.prefix(count) {
                guard activeKey == nil, revision == prefetchRevision else { return }
                let token = MeloSynthesizer.CancelToken()
                prefetchCancel = token
                do {
                    let audio = try await synthesizer.synthesize(
                        text: request.segments[index],
                        voice: request.voice,
                        language: request.language,
                        modelDirectory: request.modelDirectory,
                        cancel: token
                    )
                    guard !token.isCancelled,
                          activeKey == nil,
                          revision == prefetchRevision
                    else { return }
                    // A failed write leaves this index missing. Stop instead of
                    // looping and reheating the phone on an unwritable cache.
                    guard await cache.storeSegment(
                        key: request.cacheKey, index: index, audio: audio
                    ) else {
                        log.warning("🧵 prefetch store failed ch\(request.chapter) seg \(index) — parking")
                        return
                    }
                    log.info("🧵 prefetched ch\(request.chapter)/\(request.mode.rawValue) seg \(index)")
                } catch {
                    return
                }
            }
            if revision == prefetchRevision {
                prefetchTask = nil
                prefetchCancel = nil
            }
        }

        private func cancelPrefetch() {
            prefetchRevision += 1
            prefetchCancel?.cancel()
            prefetchCancel = nil
            prefetchTask?.cancel()
            prefetchTask = nil
        }

        private static func prefetchCount(for language: TTSLanguage) -> Int {
            language == .en ? 3 : 2
        }

        /// Speculative synthesis should never compete with iOS power or thermal
        /// protection. Foreground playback still works; only idle work pauses.
        private static var allowsSpeculativeSynthesis: Bool {
            let process = ProcessInfo.processInfo
            guard !process.isLowPowerModeEnabled else { return false }
            switch process.thermalState {
            case .nominal, .fair: return true
            case .serious, .critical: return false
            @unknown default: return false
            }
        }
    }
#endif
