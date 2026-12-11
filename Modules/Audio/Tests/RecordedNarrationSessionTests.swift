import CryptoKit
import Foundation
import Testing
@testable import Audio

@Suite("Recorded narration session")
@MainActor
struct RecordedNarrationSessionTests {
    @Test("Listen replaces an accepted stalled background task and starts when audio and cues arrive")
    func listenReplacesStalledTransfer() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        try await fixture.downloads.request(locale: "de-DE", chapters: [7], accessible: [7],
            maximumAdditionalBytes: Int64.max)
        try await wait { fixture.driver.started.count == 1 }
        let stalled = fixture.driver.started[0]
        fixture.session.start(locale: "de-DE", chapter: 7, mode: .original,
            lines: ["Wasser."], accessible: [7])
        try await wait { fixture.session.phase == .awaitingConsent }
        fixture.session.confirmPreparation(allowsCellularAccess: false)
        try await wait { fixture.driver.started.count == 2 }
        let replacement = fixture.driver.started[1]
        #expect(fixture.driver.foreground == [replacement])
        #expect(replacement.remoteURL == stalled.remoteURL)
        #expect(replacement.requestID != stalled.requestID)
        #expect(replacement.cellularAccess == false)
        #expect(!fixture.driver.live.contains { $0.descriptor == stalled })
        fixture.driver.eventHandler?(.failed(descriptor: stalled,
            failure: .init(errorCode: NSURLErrorCancelled, isConnectivityFailure: false)))
        try fixture.complete(bytes: fixture.audio)
        try await wait { fixture.driver.started.count == 3 }
        #expect(fixture.driver.foreground == Array(fixture.driver.started.dropFirst()))
        try fixture.complete(bytes: fixture.timeline)
        try await wait { fixture.session.phase == .playing }
        #expect(fixture.device.isPlaying)
    }

    @Test("Leaving the foreground returns accepted preparation to the background queue")
    func foregroundDownloadHandsBackToBackground() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        fixture.session.start(locale: "de-DE", chapter: 7, mode: .original,
            lines: ["Wasser."], accessible: [7])
        try await wait { fixture.session.phase == .awaitingConsent }
        fixture.session.confirmPreparation(allowsCellularAccess: false)
        try await wait { fixture.driver.started.count == 1 }
        let foreground = fixture.driver.started[0]
        #expect(fixture.driver.foreground == [foreground])
        fixture.session.setApplicationActive(false)
        try await wait { fixture.driver.started.count == 2 }
        #expect(fixture.driver.foreground == [foreground])
        #expect(fixture.driver.started[1].remoteURL == foreground.remoteURL)
        #expect(fixture.driver.started[1].cellularAccess == false)
        try fixture.complete(bytes: fixture.audio)
        try await wait { fixture.driver.started.count == 3 }
        try fixture.complete(bytes: fixture.timeline)
        try await wait { fixture.downloads.phase == .ready }
        #expect(!fixture.device.isPlaying)
        fixture.session.setApplicationActive(true)
        try await wait { fixture.session.phase == .playing }
        #expect(fixture.driver.started.count == 3)
    }

    @Test("Repeated connection timeouts become a retriable failure instead of a waiting spinner")
    func foregroundTimeoutCanRetry() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        fixture.session.start(locale: "de-DE", chapter: 7, mode: .original,
            lines: ["Wasser."], accessible: [7])
        try await wait { fixture.session.phase == .awaitingConsent }
        fixture.session.confirmPreparation(allowsCellularAccess: false)
        for count in 1...3 {
            try await wait { fixture.driver.started.count == count }
            let descriptor = fixture.driver.started[count - 1]
            fixture.driver.live.removeAll { $0.descriptor == descriptor }
            fixture.driver.eventHandler?(.failed(descriptor: descriptor,
                failure: .init(errorCode: NSURLErrorTimedOut, isConnectivityFailure: true)))
        }
        try await wait { fixture.session.phase == .failed }
        #expect(fixture.session.issue == .download(.network))
        #expect(fixture.downloads.phase == .failed)
        fixture.session.resume()
        try await wait { fixture.driver.started.count == 4 }
        #expect(fixture.driver.foreground.count == 4)
        #expect(fixture.driver.foreground.allSatisfy { $0.cellularAccess == false })
        #expect(fixture.session.issue == nil)
        try fixture.complete(bytes: fixture.audio)
        try await wait { fixture.driver.started.count == 5 }
        try fixture.complete(bytes: fixture.timeline)
        try await wait { fixture.session.phase == .playing }
    }

    @Test("Lost audio after accepted background preparation asks again instead of waiting forever")
    func completedPreparationCacheLoss() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        fixture.session.setApplicationActive(false)
        fixture.session.start(locale: "de-DE", chapter: 7, mode: .original,
            lines: ["Wasser."], accessible: [7])
        try await wait { fixture.session.phase == .awaitingConsent }
        fixture.session.confirmPreparation(allowsCellularAccess: false)
        try await wait { fixture.driver.started.count == 1 }
        try fixture.complete(bytes: fixture.audio)
        try await wait { fixture.driver.started.count == 2 }
        try fixture.complete(bytes: fixture.timeline)
        try await wait { fixture.downloads.phase == .ready && !fixture.downloads.pumping }
        // Allow the completion observer's cache-actor reads to settle while the
        // app remains inactive, before simulating later storage loss.
        try await Task.sleep(for: .milliseconds(20))
        #expect(fixture.session.phase == .preparing)
        #expect(!fixture.device.isPlaying)
        try await fixture.downloads.cache.remove(fixture.manifest.assets[0].audio)

        fixture.session.setApplicationActive(true)
        try await wait { fixture.session.phase == .awaitingConsent }
        #expect(fixture.session.consent?.additionalBytes == Int64(fixture.audio.count))
        #expect(fixture.session.issue == nil)
        #expect(fixture.driver.started.count == 2, "A completed consent cannot silently authorize another download")
        fixture.session.confirmPreparation(allowsCellularAccess: false)
        try await wait { fixture.driver.started.count == 3 }
        try fixture.complete(bytes: fixture.audio)
        try await wait { fixture.session.phase == .playing }
        #expect(fixture.device.isPlaying)
    }

    @Test("Losing cached audio after consent requires a new byte estimate before any download")
    func changedConsentRequiresReview() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        try await fixture.install()
        try await fixture.downloads.cache.remove(fixture.manifest.assets[0].timeline)
        fixture.session.start(locale: "de-DE", chapter: 7, mode: .original,
            lines: ["Wasser."], accessible: [7])
        try await wait { fixture.session.phase == .awaitingConsent }
        #expect(fixture.session.consent?.additionalBytes == Int64(fixture.timeline.count))
        try await fixture.downloads.cache.remove(fixture.manifest.assets[0].audio)
        fixture.session.confirmPreparation(allowsCellularAccess: true)
        try await wait {
            fixture.session.phase == .awaitingConsent
                && fixture.session.consent?.additionalBytes == Int64(fixture.audio.count + fixture.timeline.count)
        }
        #expect(fixture.driver.started.isEmpty)
        #expect(fixture.session.issue == nil)
        fixture.session.confirmPreparation(allowsCellularAccess: false)
        try await wait { fixture.driver.started.count == 1 }
        #expect(!fixture.driver.allowsCellularAccess)
        try fixture.downloads.pause()
    }

    @Test("First play asks for size/network consent without starting a download")
    func consent() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        fixture.session.start(locale: "de-DE", chapter: 7, mode: .original,
            lines: ["Wasser."], accessible: [7])
        try await wait { fixture.session.phase == .awaitingConsent }
        #expect(fixture.session.consent?.additionalBytes == Int64(fixture.audio.count + fixture.timeline.count))
        #expect(fixture.driver.started.isEmpty)
        fixture.session.stop()
        #expect(fixture.session.phase == .idle)
        #expect(fixture.session.consent == nil)
    }

    @Test("Resume never bypasses first-download consent or retries a rejected source")
    func resumeRequiresAcceptedPreparation() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        fixture.session.start(locale: "de-DE", chapter: 7, mode: .original,
            lines: ["Wasser."], accessible: [7])
        try await wait { fixture.session.phase == .awaitingConsent }
        let consent = fixture.session.consent
        fixture.session.resume()
        await Task.yield()
        #expect(fixture.session.phase == .awaitingConsent)
        #expect(fixture.session.consent == consent)
        #expect(fixture.driver.started.isEmpty)
        fixture.session.start(locale: "de-DE", chapter: 7, mode: .original,
            lines: ["Feuer."], accessible: [7])
        fixture.session.resume()
        await Task.yield()
        #expect(fixture.session.issue == .scriptMismatch)
        #expect(fixture.driver.started.isEmpty)
    }

    @Test("Stale text or denied chapter access never downloads or falls back to English")
    func invalidSource() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        fixture.session.start(locale: "de-DE", chapter: 7, mode: .original,
            lines: ["Feuer."], accessible: [7])
        try await wait { fixture.session.phase == .failed }
        #expect(fixture.session.issue == .scriptMismatch)
        #expect(fixture.driver.started.isEmpty)
        fixture.session.start(locale: "de-DE", chapter: 7, mode: .original,
            lines: ["Wasser."], accessible: [])
        #expect(fixture.session.issue == .accessDenied)
        #expect(fixture.driver.started.isEmpty)
    }

    @Test("A prepared reading waits for foreground activation, then starts without a second tap")
    func foreground() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        try await fixture.install()
        fixture.session.setApplicationActive(false)
        fixture.session.start(locale: "de-DE", chapter: 7, mode: .original,
            lines: ["Wasser."], accessible: [7])
        try await wait { fixture.session.phase == .preparing }
        #expect(!fixture.device.isPlaying)
        fixture.session.setApplicationActive(true)
        try await wait { fixture.session.phase == .playing }
        #expect(fixture.device.isPlaying)
        fixture.session.stop()
    }

    @Test("Recorded playback saves completed segments without pausing, even after leaving the foreground")
    func liveResumeCheckpoint() async throws {
        let lines = ["Wasser.", "Feuer.", "Erde."]
        let fixture = try Fixture(text: lines[0], following: Array(lines.dropFirst()))
        defer { fixture.clean() }
        try await fixture.install()
        let session = fixture.session
        func saved() -> (spoken: Int, total: Int)? {
            session.savedProgress(locale: "de-DE", chapter: 7, mode: .original)
        }
        session.start(locale: "de-DE", chapter: 7, mode: .original, lines: lines, accessible: [7])
        try await wait { session.phase == .playing }
        #expect(saved() == nil)
        fixture.device.currentTime = 1.25
        try await wait { session.snapshot?.completedSegments == 1 }
        #expect(saved()?.spoken == 1)

        session.setApplicationActive(false)
        fixture.device.currentTime = 2.25
        try await wait { session.snapshot?.completedSegments == 2 }
        #expect(saved()?.spoken == 2)
        #expect(saved()?.total == 3)
        #expect(session.phase == .playing)
        #expect(fixture.driver.started.isEmpty)

        fixture.device.onCompletion?(true)
        #expect(session.phase == .finished)
        #expect(saved() == nil, "Finishing must clear the interrupted-reading checkpoint")
    }

    @Test("Cancelling a pending play intent does not auto-play when the accepted download finishes")
    func cancelledIntent() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        fixture.session.start(locale: "de-DE", chapter: 7, mode: .original,
            lines: ["Wasser."], accessible: [7])
        try await wait { fixture.session.phase == .awaitingConsent }
        fixture.session.confirmPreparation(allowsCellularAccess: false)
        try await wait { fixture.driver.started.count == 1 }
        fixture.session.stop()
        try fixture.complete(bytes: fixture.audio)
        try await wait { fixture.driver.started.count == 2 }
        try fixture.complete(bytes: fixture.timeline)
        try await wait { fixture.downloads.phase == .ready }
        #expect(fixture.session.phase == .idle)
        #expect(!fixture.device.isPlaying)
    }

    @Test("The reader facade routes recorded audio, highlights from its clock and cancels on edition change")
    func readerFacade() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        let engine = SessionFallbackEngine()
        let model = SessionFallbackModel()
        let speech = SpeechPlayer(engine: engine, modelManager: model, recordedSession: fixture.session)
        speech.configureContent(localeIdentifier: "de-DE", accessibleChapters: [7])
        speech.prepare(chapter: 7, mode: .original, lines: ["Wasser."])
        #expect(engine.spoken == 0)
        #expect(model.starts == 0)
        speech.setApplicationActive(false)
        speech.start(chapter: 7, mode: .original, lines: ["Wasser."])
        try await wait { speech.narrationConsent != nil }
        speech.confirmNarrationPreparation(allowsCellularAccess: false)
        try await wait { fixture.driver.started.count == 1 }
        try fixture.complete(bytes: fixture.audio)
        try await wait { fixture.driver.started.count == 2 }
        try fixture.complete(bytes: fixture.timeline)
        try await wait { fixture.downloads.phase == .ready }
        #expect(!speech.isPlaying)
        speech.setApplicationActive(true)
        try await wait { speech.isPlaying }
        fixture.device.currentTime = 1.5
        try await wait { speech.currentSegmentProgress > 0 }
        #expect(speech.currentSegmentText == "Wasser.")
        #expect(speech.spokenCount == 0)
        #expect(speech.totalCount == 1)
        #expect(speech.progress == 0.5)
        #expect(engine.spoken == 0)
        #expect(model.starts == 0)
        speech.configureContent(localeIdentifier: "en-US", accessibleChapters: [7])
        #expect(!fixture.device.isPlaying)
        #expect(speech.chapterNumber == nil)
        #expect(speech.narrationConsent == nil)
        speech.start(chapter: 7, mode: .original, lines: ["Water."])
        #expect(engine.spoken == 1)
        speech.stop()
    }

    @Test("A missing recorded catalog fails clearly and never starts an English model")
    func noEnglishFallback() {
        let engine = SessionFallbackEngine()
        let model = SessionFallbackModel()
        let speech = SpeechPlayer(engine: engine, modelManager: model)
        speech.configureContent(localeIdentifier: "fr-FR", accessibleChapters: [7])
        speech.prepare(chapter: 7, mode: .original, lines: ["L’eau."])
        speech.start(chapter: 7, mode: .original, lines: ["L’eau."])
        #expect(speech.narrationIssue == .unavailable)
        #expect(!speech.isPlaying)
        #expect(!speech.isWaitingForModel)
        #expect(engine.spoken == 0)
        #expect(model.starts == 0)
        speech.stop()
    }

    @Test("The reader gets the exact count from prerecorded cues, without a lossy fraction round-trip")
    func exactReaderHighlightCount() async throws {
        let line = "Laozi möchte vom Grund aller Dinge sprechen."
        #expect(line.count == 44)
        let fixture = try Fixture(text: line)
        defer { fixture.clean() }
        try await fixture.install()
        let speech = SpeechPlayer(engine: SessionFallbackEngine(), recordedSession: fixture.session)
        speech.configureContent(localeIdentifier: "de-DE", accessibleChapters: [7])
        speech.start(chapter: 7, mode: .original, lines: [line])
        try await wait { speech.isPlaying }
        fixture.device.currentTime = 1.06
        try await wait { fixture.session.snapshot?.highlightedCharacters == 15 }
        #expect(speech.highlightCharacterCount(for: line) == 15)
        speech.pause()
        #expect(speech.highlightCharacterCount(for: line) == 15)
        speech.stop()
        #expect(speech.highlightCharacterCount(for: line) == 0)
    }

    @Test("An audio interruption pauses recorded narration and resumes only when the OS permits")
    func audioInterruption() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        try await fixture.install()
        let speech = SpeechPlayer(engine: SessionFallbackEngine(), recordedSession: fixture.session)
        speech.configureContent(localeIdentifier: "de-DE", accessibleChapters: [7])
        speech.start(chapter: 7, mode: .original, lines: ["Wasser."])
        try await wait { speech.isPlaying }
        fixture.device.currentTime = 1.5
        speech.audioInterruptionBegan()
        #expect(!fixture.device.isPlaying)
        #expect(fixture.session.phase == .paused)
        #expect(speech.progress == 0.5)
        speech.audioInterruptionBegan() // Duplicate delivery must not lose the original intent.
        speech.audioInterruptionEnded(shouldResume: true)
        #expect(fixture.device.isPlaying)
        #expect(speech.progress == 0.5)
        speech.audioInterruptionBegan()
        speech.audioInterruptionEnded(shouldResume: false)
        #expect(!fixture.device.isPlaying)
        #expect(fixture.session.phase == .paused)
        speech.resume()
        #expect(fixture.device.isPlaying)
        speech.stop()
    }

    @Test("A user pause or edition change cancels the interrupted reading's auto-resume")
    func cancelledInterruptionResume() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        try await fixture.install()
        let engine = SessionFallbackEngine()
        let speech = SpeechPlayer(engine: engine, recordedSession: fixture.session)
        speech.configureContent(localeIdentifier: "de-DE", accessibleChapters: [7])
        speech.start(chapter: 7, mode: .original, lines: ["Wasser."])
        try await wait { speech.isPlaying }
        speech.audioInterruptionBegan()
        speech.pause()
        speech.audioInterruptionEnded(shouldResume: true)
        #expect(!fixture.device.isPlaying)
        speech.resume()
        #expect(fixture.device.isPlaying)
        speech.audioInterruptionBegan()
        speech.configureContent(localeIdentifier: "en-US", accessibleChapters: [7])
        speech.audioInterruptionEnded(shouldResume: true)
        #expect(!fixture.device.isPlaying)
        #expect(engine.spoken == 0)
        #expect(engine.resumed == 0)
        #expect(speech.chapterNumber == nil)
    }

    @Test("Headphone removal pauses audio without allowing an unrelated end notification to resume it")
    func headphoneRemoval() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        try await fixture.install()
        let speech = SpeechPlayer(engine: SessionFallbackEngine(), recordedSession: fixture.session)
        speech.configureContent(localeIdentifier: "de-DE", accessibleChapters: [7])
        speech.start(chapter: 7, mode: .original, lines: ["Wasser."])
        try await wait { speech.isPlaying }
        speech.audioOutputBecameUnavailable()
        #expect(!fixture.device.isPlaying)
        speech.audioInterruptionEnded(shouldResume: true)
        #expect(!fixture.device.isPlaying)
        speech.resume()
        #expect(fixture.device.isPlaying)
        speech.stop()
    }

    @Test("Interruptions cancel waiting play intents but retain accepted downloads; English uses the same pause policy")
    func interruptedPreparationAndEnglish() async throws {
        let fixture = try Fixture()
        defer { fixture.clean() }
        let engine = SessionFallbackEngine()
        let speech = SpeechPlayer(engine: engine, recordedSession: fixture.session)
        speech.configureContent(localeIdentifier: "de-DE", accessibleChapters: [7])
        speech.start(chapter: 7, mode: .original, lines: ["Wasser."])
        try await wait { speech.narrationConsent != nil }
        speech.confirmNarrationPreparation(allowsCellularAccess: false)
        try await wait { fixture.driver.started.count == 1 }
        speech.audioInterruptionBegan()
        try fixture.complete(bytes: fixture.audio)
        try await wait { fixture.driver.started.count == 2 }
        try fixture.complete(bytes: fixture.timeline)
        try await wait { fixture.downloads.phase == .ready }
        speech.audioInterruptionEnded(shouldResume: true)
        #expect(!fixture.device.isPlaying)
        #expect(speech.chapterNumber == nil)
        speech.configureContent(localeIdentifier: "en-US", accessibleChapters: [7])
        speech.start(chapter: 7, mode: .original, lines: ["Water."])
        #expect(speech.isPlaying)
        speech.audioInterruptionBegan()
        #expect(engine.isPaused)
        speech.audioInterruptionEnded(shouldResume: true)
        #expect(engine.resumed == 1)
        #expect(speech.isPlaying)
        speech.stop()
        speech.resume()
        #expect(!speech.isPlaying, "Resuming a stopped player must not create a zombie playing state")
    }

    func wait(_ condition: @MainActor () -> Bool) async throws {
        for _ in 0..<1000 {
            if condition() { return }
            try await Task.sleep(for: .milliseconds(2))
        }
        throw CocoaError(.coderValueNotFound)
    }

    @MainActor
    private struct Fixture {
        let root: URL
        let audio = Data("voice".utf8)
        let timeline: Data
        let manifest: RecordedNarrationManifest
        let downloads: RecordedNarrationDownloads
        let driver = SessionTestDriver()
        let device = SessionTestDevice()
        let session: RecordedNarrationSession
        let defaults: UserDefaults
        let suite: String

        init(text: String = "Wasser.", following: [String] = []) throws {
            root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
            suite = "NarrationSessionTests.\(UUID().uuidString)"
            defaults = UserDefaults(suiteName: suite)!
            func hash(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
            let lines = [text] + following
            let scriptHash = hash(Data(NarrationScript.canonicalText(lines).utf8))
            let segments = SpeechScript.segments(from: lines)
            let cues = NarrationCueSheet(schemaVersion: 1, scriptSHA256: scriptHash, duration: 3,
                segments: segments.enumerated().map { index, segment in
                    let start = 3 * Double(index) / Double(segments.count)
                    let end = 3 * Double(index + 1) / Double(segments.count)
                    return .init(text: segment, start: start, end: end,
                        words: [.init(utf16Offset: 0, utf16Length: segment.utf16.count, start: start, end: end)])
                })
            timeline = try JSONEncoder().encode(cues)
            manifest = RecordedNarrationManifest(schemaVersion: 1, contentVersion: "v1", locale: "de-DE",
                voiceID: "test", voiceName: "Narrator", baseURL: URL(string: "https://example.com/")!, assets: [
                    .init(chapter: 7, mode: .original, duration: 3, scriptSHA256: scriptHash,
                        audio: .init(path: "audio.m4a", bytes: Int64(audio.count), sha256: hash(audio)),
                        timeline: .init(path: "cues.json", bytes: Int64(timeline.count), sha256: hash(timeline)))
                ])
            downloads = try RecordedNarrationDownloads(catalog: [manifest], root: root, driver: driver,
                availableCapacity: { 1_000_000_000 }, retryDelay: { _ in })
            let player = RecordedNarrationPlayer(deviceFactory: { [device] _ in device })
            session = RecordedNarrationSession(downloads: downloads, player: player, defaults: defaults)
        }
        func install() async throws {
            let cache = try RecordedNarrationAssetCache(root: root)
            for (file, data) in [(manifest.assets[0].audio, audio), (manifest.assets[0].timeline, timeline)] {
                let store = try await cache.store(for: file, baseURL: manifest.baseURL)
                let candidate = root.appendingPathComponent(UUID().uuidString)
                try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
                try data.write(to: candidate)
                try await store.commitChunk(fileName: "asset", index: 0, from: candidate)
                _ = try await store.installIfComplete()
                try FileManager.default.removeItem(at: candidate)
            }
        }
        func complete(bytes: Data) throws {
            let descriptor = try #require(driver.started.last)
            let candidate = root.appendingPathComponent(UUID().uuidString)
            try bytes.write(to: candidate)
            driver.live.removeAll { $0.descriptor == descriptor }
            driver.eventHandler?(.completed(descriptor: descriptor, response: .init(statusCode: 200,
                contentRange: nil, etag: "\"v1\"", retryAfter: nil), fileURL: candidate))
        }
        func clean() {
            session.stop()
            try? FileManager.default.removeItem(at: root)
            defaults.removePersistentDomain(forName: suite)
        }
    }
}

@MainActor
private final class SessionTestDevice: RecordedPlaybackDevice {
    var currentTime = 0.0
    var duration = 3.0
    var rate: Float = 1
    var isPlaying = false
    var onCompletion: (@MainActor (Bool) -> Void)?
    func prepareToPlay() -> Bool { true }
    func play() -> Bool { isPlaying = true; return true }
    func pause() { isPlaying = false }
    func stop() { isPlaying = false }
}

@MainActor
private final class SessionTestDriver: SuspendableRemoteModelTransferDriving {
    var eventHandler: (@MainActor (RemoteModelTransferEvent) -> Void)?
    var allowsCellularAccess = false
    var started: [RemoteModelTransferDescriptor] = []
    var foreground: [RemoteModelTransferDescriptor] = []
    var live: [RemoteModelRestoredTransfer] = []
    func setSuspended(_: Bool) {}
    func restoredTransfers() async -> [RemoteModelRestoredTransfer] { live }
    func start(_ descriptor: RemoteModelTransferDescriptor) {
        started.append(descriptor)
        live.append(.init(descriptor: descriptor, bytesReceived: 0, taskIdentifier: started.count))
    }
    func startForeground(_ descriptor: RemoteModelTransferDescriptor) {
        foreground.append(descriptor)
        start(descriptor)
    }
    func cancel(taskIdentifier: Int) { live.removeAll { $0.taskIdentifier == taskIdentifier } }
    func cancelWaitingWiFiOnlyTask(for descriptor: RemoteModelTransferDescriptor) async -> Bool {
        guard let transfer = live.first(where: { $0.descriptor == descriptor }),
              !(descriptor.cellularAccess ?? allowsCellularAccess) else { return false }
        cancel(taskIdentifier: transfer.taskIdentifier)
        return true
    }
}

@MainActor
private final class SessionFallbackEngine: NeuralTTSEngine {
    var onSegmentFinished: (@MainActor () -> Void)?
    var onPlaybackStarted: (@MainActor () -> Void)?
    var onSegmentProgress: (@MainActor (Double) -> Void)?
    var isPaused = false
    var spoken = 0
    var resumed = 0
    func speak(request: SpeechRequest, from startIndex: Int, rateScale: Double) -> Bool { spoken += 1; return true }
    func pause() { isPaused = true }
    func resume() { resumed += 1; isPaused = false }
    func stop() { isPaused = false }
}

@MainActor
private final class SessionFallbackModel: RemoteModelManaging {
    let state = ModelDownloadState(phase: .ready)
    var readyDirectory: URL? = FileManager.default.temporaryDirectory
    var isApplicationActive = true
    var starts = 0
    func startIfNeeded() { starts += 1 }
    func retry() {}
    func setAllowsCellularAccess(_: Bool) {}
}
