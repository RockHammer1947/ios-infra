import Foundation
import Testing
@testable import Audio

// MARK: - Fakes

/// Deterministic synthesizer: tiny sine per call, optional per-call delay,
/// honors cancellation, records every request.
private final class FakeSynthesizer: SegmentSynthesizing, @unchecked Sendable {
    struct Call: Sendable { let text: String; let cancelled: Bool; let modelDirectory: URL? }

    private let lock = NSLock()
    private var _calls: [Call] = []
    private var _startedTexts: [String] = []
    private let delayNanos: UInt64

    init(delayMillis: UInt64 = 0) {
        delayNanos = delayMillis * 1_000_000
    }

    var calls: [Call] { lock.withLock { _calls } }
    var callTexts: [String] { calls.map(\.text) }
    var startedTexts: [String] { lock.withLock { _startedTexts } }

    func synthesize(
        text: String, voice _: TTSVoice, language _: TTSLanguage,
        modelDirectory: URL?,
        cancel: MeloSynthesizer.CancelToken?
    ) async throws -> SpeechAudio {
        lock.withLock { _startedTexts.append(text) }
        if delayNanos > 0 {
            // Poll in slices so cancellation lands mid-"generation".
            let slices = 10
            for _ in 0 ..< slices {
                try? await Task.sleep(nanoseconds: delayNanos / UInt64(slices))
                if let cancel, cancel.isCancelled { break }
            }
        }
        let wasCancelled = cancel?.isCancelled ?? false
        lock.withLock {
            _calls.append(Call(
                text: text,
                cancelled: wasCancelled,
                modelDirectory: modelDirectory
            ))
        }
        if wasCancelled { throw MeloSynthesizer.MeloError.cancelled }
        return SpeechAudio(samples: [Float](repeating: 0.1, count: 441), sampleRate: 44100)
    }
}

// MARK: - Helpers

private func makeRequest(
    chapter: Int, mode: ReadingMode = .original, segments: [String]
) -> SpeechRequest {
    SpeechRequest(chapter: chapter, mode: mode, language: .zh, voice: .fallback(for: .zh), segments: segments)
}

private func tempCache(maxBytes: Int64 = 500 * 1024 * 1024) -> (TTSCache, URL) {
    let root = FileManager.default.temporaryDirectory
        .appendingPathComponent("pipeline-\(UUID().uuidString)", isDirectory: true)
    return (TTSCache(root: root, maxBytes: maxBytes), root)
}

/// Poll until `condition` holds (or time out) — prefetch runs on its own task.
private func eventually(
    timeout: Duration = .seconds(3), _ condition: () async -> Bool
) async -> Bool {
    let deadline = ContinuousClock.now + timeout
    while ContinuousClock.now < deadline {
        if await condition() { return true }
        try? await Task.sleep(for: .milliseconds(40))
    }
    return await condition()
}

// MARK: - Scheduler

@Suite("SynthesisScheduler")
struct SynthesisSchedulerTests {
    @Test("Two stories in one chapter keep independent audio and resume positions")
    func storyIsolation() async throws {
        let (cache, root) = tempCache()
        defer { try? FileManager.default.removeItem(at: root) }
        let fake = FakeSynthesizer()
        let scheduler = SynthesisScheduler(cache: cache, synthesizer: fake)
        func request(_ id: Int, _ text: String) -> SpeechRequest {
            SpeechRequest(chapter: 901, mode: .story, language: .en, voice: .fallback(for: .en),
                          segments: [text], passageID: id)
        }
        let a = request(1, "The gourd.")
        let b = request(2, "The great bird.")
        #expect(a.cacheKey != b.cacheKey)
        for item in [a, b, a] {
            _ = await scheduler.begin(item)
            #expect(await scheduler.segment(of: item, at: 0) != nil)
        }
        #expect(fake.callTexts == ["The gourd.", "The great bird."])
        defer {
            for id in [1, 2] { PlaybackProgress.clear(chapter: 901, mode: .story, language: .en, passageID: id) }
        }
        PlaybackProgress.update(chapter: 901, mode: .story, language: .en, spoken: 1, total: 4, passageID: 1)
        PlaybackProgress.update(chapter: 901, mode: .story, language: .en, spoken: 3, total: 6, passageID: 2)
        #expect(PlaybackProgress.saved(chapter: 901, mode: .story, language: .en, passageID: 1)?.spoken == 1)
        #expect(PlaybackProgress.saved(chapter: 901, mode: .story, language: .en, passageID: 2)?.spoken == 3)
    }

    @Test("Player request carries its verified model directory into synthesis")
    func requestScopedModelDirectory() async throws {
        let (cache, root) = tempCache()
        defer { try? FileManager.default.removeItem(at: root) }
        let fake = FakeSynthesizer()
        let scheduler = SynthesisScheduler(cache: cache, synthesizer: fake)
        let modelDirectory = URL(fileURLWithPath: "/review-model/melo-en", isDirectory: true)
        let request = SpeechRequest(
            chapter: 1,
            mode: .original,
            language: .en,
            voice: .fallback(for: .en),
            segments: ["The great bird rises."],
            modelDirectory: modelDirectory
        )

        _ = await scheduler.begin(request)
        #expect(await scheduler.segment(of: request, at: 0) != nil)
        #expect(fake.calls.first?.modelDirectory == modelDirectory)
    }

    @Test("Player path synthesizes once, then serves every replay from cache")
    func playPathCaches() async throws {
        let (cache, root) = tempCache()
        defer { try? FileManager.default.removeItem(at: root) }
        let fake = FakeSynthesizer()
        let scheduler = SynthesisScheduler(cache: cache, synthesizer: fake)
        let request = makeRequest(chapter: 1, segments: ["一。", "二。", "三。"])

        _ = await scheduler.begin(request)
        for index in 0 ..< 3 {
            #expect(await scheduler.segment(of: request, at: index) != nil)
        }
        #expect(fake.callTexts == ["一。", "二。", "三。"])

        // Replay: all cache hits — the synthesizer is never asked again.
        for index in 0 ..< 3 {
            #expect(await scheduler.segment(of: request, at: index) != nil)
        }
        #expect(fake.calls.count == 3, "replay must not re-synthesize")
        #expect(await cache.missingIndices(for: request).isEmpty)
    }

    @Test("Idle prefetch prepares a bounded runway, not the whole chapter")
    func idlePrefetchIsBounded() async throws {
        let (cache, root) = tempCache()
        defer { try? FileManager.default.removeItem(at: root) }
        let fake = FakeSynthesizer()
        let scheduler = SynthesisScheduler(cache: cache, synthesizer: fake)
        let request = makeRequest(chapter: 2, segments: ["甲。", "乙。", "丙。", "丁。", "戊。"])

        // Play only the first segment, then stop.
        _ = await scheduler.begin(request)
        _ = await scheduler.segment(of: request, at: 0)
        await scheduler.playbackEnded(request)

        // Chinese idle work is capped at the next two missing segments.
        let prepared = await eventually {
            await cache.missingIndices(for: request) == [3, 4]
        }
        #expect(prepared, "prefetch should create a two-segment runway")
        try await Task.sleep(for: .milliseconds(150))
        #expect(fake.callTexts == ["甲。", "乙。", "丙。"])
        #expect(await cache.missingIndices(for: request) == [3, 4])
    }

    @Test("Idle prefetch yields to new playback within one in-flight segment")
    func prefetchYieldsToPlayer() async throws {
        let (cache, root) = tempCache()
        defer { try? FileManager.default.removeItem(at: root) }
        let fake = FakeSynthesizer(delayMillis: 400) // slow enough to interrupt
        let scheduler = SynthesisScheduler(cache: cache, synthesizer: fake)
        let taskA = makeRequest(chapter: 3, segments: ["A一。", "A二。"])
        let taskB = makeRequest(chapter: 4, segments: ["B一。"])

        // Register A and wait until prefetch has actually entered the slow
        // synthesizer before starting B, avoiding scheduler timing races.
        await scheduler.playbackEnded(taskA)
        let prefetchStarted = await eventually { fake.startedTexts.contains("A一。") }
        #expect(prefetchStarted)

        // User starts B: the prefetch segment must cancel, and B
        // must be served.
        _ = await scheduler.begin(taskB)
        let audio = await scheduler.segment(of: taskB, at: 0)
        #expect(audio != nil)

        let aCancelled = fake.calls.contains { $0.text.hasPrefix("A") && $0.cancelled }
        #expect(aCancelled, "the prefetched A-segment should have been cancelled")
        #expect(fake.calls.contains { $0.text == "B一。" && !$0.cancelled })

        // Idle B work must not resurrect an old chapter's cancelled prefetch.
        await scheduler.playbackEnded(taskB)
        try await Task.sleep(for: .milliseconds(150))
        #expect(!fake.calls.contains { $0.text == "A二。" && !$0.cancelled })
    }

    @Test("A failed cache write parks prefetch instead of spinning the CPU")
    func storeFailureParksPrefetch() async throws {
        // Root under a read-only location: every write fails, every index
        // stays "missing" — the old behavior would loop forever.
        let cache = TTSCache(root: URL(fileURLWithPath: "/System/tts-denied"))
        let fake = FakeSynthesizer()
        let scheduler = SynthesisScheduler(cache: cache, synthesizer: fake)
        let request = makeRequest(chapter: 6, segments: ["坏。", "盘。"])

        await scheduler.playbackEnded(request) // kick prefetch
        try await Task.sleep(for: .milliseconds(400))
        #expect(fake.calls.count <= 1, "prefetch must park after a store failure, not respin")
    }

    @Test("A fully cached request does no speculative synthesis")
    func completedRequestDoesNoWork() async throws {
        let (cache, root) = tempCache()
        defer { try? FileManager.default.removeItem(at: root) }
        let fake = FakeSynthesizer()
        let scheduler = SynthesisScheduler(cache: cache, synthesizer: fake)
        let request = makeRequest(chapter: 5, segments: ["完。"])

        _ = await scheduler.begin(request)
        _ = await scheduler.segment(of: request, at: 0)
        await scheduler.playbackEnded(request)

        _ = await eventually { await cache.missingIndices(for: request).isEmpty }
        let callsAfterComplete = fake.calls.count
        // Notify idle again: nothing is missing, so no new synth calls.
        await scheduler.playbackEnded(nil)
        try await Task.sleep(for: .milliseconds(150))
        #expect(fake.calls.count == callsAfterComplete)
    }

    @Test("A stale stop notification cannot deactivate a newer reading")
    func staleStopDoesNotClearNewPlayback() async {
        let (cache, root) = tempCache()
        defer { try? FileManager.default.removeItem(at: root) }
        let scheduler = SynthesisScheduler(cache: cache, synthesizer: FakeSynthesizer())
        let old = makeRequest(chapter: 7, segments: ["旧任务。"])
        let new = makeRequest(chapter: 8, segments: ["新任务。"])

        _ = await scheduler.begin(old)
        _ = await scheduler.begin(new, ending: old)
        await scheduler.playbackEnded(old)

        #expect(await scheduler.isPlaybackActive(new))
        await scheduler.playbackEnded(new)
        #expect(await !(scheduler.isPlaybackActive(new)))
    }
}

// MARK: - Cache eviction

@Suite("TTSCache eviction")
struct TTSCacheEvictionTests {
    @Test("LRU eviction removes the oldest chapter, never the active one")
    func evictsOldestFirst() async throws {
        // Cap small enough that two chapters can't coexist.
        let (cache, root) = tempCache(maxBytes: 300_000)
        defer { try? FileManager.default.removeItem(at: root) }

        let audio = SpeechAudio(samples: [Float](repeating: 0.2, count: 60000), sampleRate: 44100)
        let old = makeRequest(chapter: 1, segments: ["旧一。", "旧二。"])
        let fresh = makeRequest(chapter: 2, segments: ["新一。", "新二。"])

        _ = await cache.preparedIndices(for: old)
        await cache.storeSegment(key: old.cacheKey, index: 0, audio: audio)
        await cache.storeSegment(key: old.cacheKey, index: 1, audio: audio)
        try await Task.sleep(for: .seconds(1.1)) // mtime resolution

        _ = await cache.preparedIndices(for: fresh)
        await cache.storeSegment(key: fresh.cacheKey, index: 0, audio: audio)
        await cache.storeSegment(key: fresh.cacheKey, index: 1, audio: audio)

        // The old chapter was evicted; the active (protected) one survived.
        #expect(await cache.missingIndices(for: fresh).isEmpty)
        #expect(await cache.loadSegment(key: old.cacheKey, index: 0) == nil)
    }
}
