import Foundation
import Testing
@testable import Audio

@Suite("Explicit voice preparation consent")
@MainActor
struct ModelPreparationCoordinatorTests {
    @Test("Preview and reading intents retain their own presentation owner and replace stale prompts")
    func promptOwner() async throws {
        let fixture = Fixture()
        defer { fixture.clean() }
        fixture.coordinator.requestPreparation(for: .voicePreview)
        try await wait { fixture.coordinator.consent != nil }
        let old = try #require(fixture.coordinator.consent)
        #expect(old.purpose == .voicePreview)
        fixture.coordinator.requestPreparation(for: .reading)
        try await wait { fixture.coordinator.consent != nil && fixture.coordinator.consent?.id != old.id }
        #expect(fixture.coordinator.consent?.purpose == .reading)
        fixture.coordinator.cancelPreparationIntent(for: .voicePreview)
        #expect(fixture.coordinator.consent?.purpose == .reading)
        fixture.coordinator.deferPreparation(id: old.id)
        #expect(fixture.coordinator.consent?.purpose == .reading)
        #expect(!fixture.coordinator.confirmPreparation(id: old.id, allowsCellularAccess: true))
        #expect(fixture.raw.starts == 0)
    }

    @Test("A preview replaces a waiting chapter without letting its late stop cancel the new prompt")
    func replacedReaderIntent() async throws {
        let fixture = Fixture()
        defer { fixture.clean() }
        let speech = SpeechPlayer(engine: ConsentTestEngine(), modelManager: fixture.coordinator)
        speech.start(chapter: 7, mode: .original, lines: ["Water."])
        try await wait { fixture.coordinator.consent != nil }
        fixture.coordinator.requestPreparation(for: .voicePreview)
        #expect(!speech.isWaitingForModel)
        try await wait { fixture.coordinator.consent?.purpose == .voicePreview }
        speech.stop()
        #expect(fixture.coordinator.consent?.purpose == .voicePreview)
        #expect(!fixture.coordinator.isPreparationDeferred(for: .voicePreview))
    }

    @Test("Launch and local inspection never prompt or download before a listen intent")
    func launchIsQuiet() async throws {
        let fixture = Fixture()
        defer { fixture.clean() }
        await fixture.coordinator.restoreIfAuthorized()
        fixture.coordinator.setAllowsCellularAccess(true)
        fixture.coordinator.setDownloadAuthorization(true)
        #expect(!fixture.raw.authorized)
        #expect(!fixture.raw.cellular)
        #expect(fixture.raw.starts == 0)
        #expect(fixture.coordinator.consent == nil)
        fixture.coordinator.startIfNeeded()
        try await wait { fixture.coordinator.consent != nil }
        #expect(fixture.raw.starts == 0)
        #expect(fixture.coordinator.consent?.additionalBytes == 100)
        fixture.coordinator.cancelPreparationIntent()
        #expect(fixture.coordinator.consent == nil)
        #expect(fixture.coordinator.isPreparationDeferred)
    }

    @Test("A cached installation never asks for a network decision")
    func alreadyInstalled() async throws {
        let fixture = Fixture()
        defer { fixture.clean() }
        fixture.raw.cached = true
        fixture.coordinator.startIfNeeded()
        try await wait { fixture.coordinator.state.phase == .ready }
        #expect(fixture.coordinator.consent == nil)
        #expect(fixture.raw.starts == 0)
        #expect(fixture.coordinator.readyDirectory != nil)
    }

    @Test("Approval binds to the current prompt and preserves Wi-Fi-only across relaunch")
    func approvalAndRelaunch() async throws {
        let fixture = Fixture()
        defer { fixture.clean() }
        fixture.raw.verifiedBytes = 25
        fixture.coordinator.startIfNeeded()
        try await wait { fixture.coordinator.consent != nil }
        let consent = try #require(fixture.coordinator.consent)
        #expect(consent.additionalBytes == 75)
        fixture.coordinator.confirmPreparation(id: UUID(), allowsCellularAccess: true)
        #expect(fixture.raw.starts == 0)
        fixture.coordinator.confirmPreparation(id: consent.id, allowsCellularAccess: false)
        #expect(fixture.raw.starts == 1)
        #expect(fixture.raw.authorized)
        #expect(!fixture.raw.cellular)
        fixture.coordinator.confirmPreparation(id: consent.id, allowsCellularAccess: true)
        #expect(fixture.raw.starts == 1)
        let recreated = ConsentTestManager()
        let coordinator = fixture.make(manager: recreated)
        await coordinator.restoreIfAuthorized()
        #expect(recreated.starts == 1)
        #expect(!recreated.cellular)
        #expect(coordinator.consent == nil)
        let newRelease = fixture.make(manager: ConsentTestManager(), release: "v2")
        await newRelease.restoreIfAuthorized()
        #expect(!newRelease.isPreparationApproved)
    }

    @Test("Deferral cancels pending approval, not an approved background transfer")
    func cancelIntent() async throws {
        let fixture = Fixture()
        defer { fixture.clean() }
        fixture.coordinator.startIfNeeded()
        try await wait { fixture.coordinator.consent != nil }
        fixture.coordinator.deferPreparation()
        #expect(fixture.coordinator.isPreparationDeferred)
        #expect(!fixture.raw.authorized)
        fixture.coordinator.retry()
        try await wait { fixture.coordinator.consent != nil }
        let consent = try #require(fixture.coordinator.consent)
        fixture.coordinator.confirmPreparation(id: consent.id, allowsCellularAccess: true)
        #expect(fixture.raw.cellular)
        fixture.coordinator.cancelPreparationIntent()
        #expect(fixture.raw.authorized)
        #expect(fixture.raw.starts == 1)
    }

    @Test("Reader prefetch stays quiet and declining preparation cannot resurrect a reading later")
    func readerPrefetchAndDeferral() async throws {
        let fixture = Fixture()
        defer { fixture.clean() }
        let engine = ConsentTestEngine()
        let speech = SpeechPlayer(engine: engine, modelManager: fixture.coordinator)
        speech.prepare(chapter: 7, mode: .original, lines: ["Water."])
        try await wait { fixture.raw.inspections > 0 }
        #expect(fixture.coordinator.consent == nil)
        #expect(fixture.raw.starts == 0)
        speech.start(chapter: 7, mode: .original, lines: ["Water."])
        try await wait { fixture.coordinator.consent != nil }
        #expect(speech.isWaitingForModel)
        fixture.coordinator.deferPreparation()
        #expect(!speech.isWaitingForModel)
        #expect(speech.chapterNumber == nil)
        fixture.raw.cached = true
        await fixture.raw.inspectLocalInstallation()
        #expect(engine.spoken == 0)
    }

    @Test("An approved reading waits for the foreground before starting exactly once")
    func approvedForegroundStart() async throws {
        let fixture = Fixture()
        defer { fixture.clean() }
        fixture.raw.isApplicationActive = false
        let engine = ConsentTestEngine()
        let speech = SpeechPlayer(engine: engine, modelManager: fixture.coordinator)
        speech.start(chapter: 7, mode: .original, lines: ["Water."])
        try await wait { fixture.coordinator.consent != nil }
        let consent = try #require(fixture.coordinator.consent)
        fixture.coordinator.confirmPreparation(id: consent.id, allowsCellularAccess: false)
        fixture.raw.cached = true
        await fixture.raw.inspectLocalInstallation()
        #expect(engine.spoken == 0)
        fixture.raw.isApplicationActive = true
        fixture.raw.state.notifyObservers()
        #expect(engine.spoken == 1)
        fixture.raw.state.notifyObservers()
        #expect(engine.spoken == 1)
        speech.stop()
    }

    @Test("Stopping while the installation check is suspended cannot show a stale consent sheet")
    func cancelledInspection() async throws {
        let fixture = Fixture()
        defer { fixture.clean() }
        fixture.raw.holdInspection = true
        fixture.coordinator.startIfNeeded()
        try await wait { fixture.raw.inspectionContinuation != nil }
        fixture.coordinator.cancelPreparationIntent()
        fixture.raw.holdInspection = false
        fixture.raw.inspectionContinuation?.resume()
        fixture.raw.inspectionContinuation = nil
        try await wait { fixture.raw.completedInspections == 1 }
        await Task.yield()
        #expect(fixture.coordinator.consent == nil)
        #expect(fixture.raw.starts == 0)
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
        let suite = "PreparationConsent.\(UUID().uuidString)"
        let defaults: UserDefaults
        let raw = ConsentTestManager()
        let coordinator: ModelPreparationCoordinator
        init() {
            defaults = UserDefaults(suiteName: suite)!
            coordinator = ModelPreparationCoordinator(manager: raw, defaults: defaults,
                namespace: "changdao", resourcePackID: "base-narration", release: "v1", installedSize: 100)
        }
        func make(manager: ConsentTestManager, release: String = "v1") -> ModelPreparationCoordinator {
            ModelPreparationCoordinator(manager: manager, defaults: defaults,
                namespace: "changdao", resourcePackID: "base-narration", release: release, installedSize: 100)
        }
        func clean() { defaults.removePersistentDomain(forName: suite) }
    }
}

@MainActor
private final class ConsentTestManager: RemoteModelManaging {
    let state = ModelDownloadState(totalBytes: 100)
    var readyDirectory: URL?
    var isApplicationActive = true
    var starts = 0
    var authorized = true
    var cellular = true
    var cached = false
    var verifiedBytes: Int64 = 0
    var inspections = 0
    var completedInspections = 0
    var holdInspection = false
    var inspectionContinuation: CheckedContinuation<Void, Never>?
    func startIfNeeded() { if authorized { starts += 1 } }
    func retry() { startIfNeeded() }
    func setAllowsCellularAccess(_ allowed: Bool) { cellular = allowed }
    func setDownloadAuthorization(_ allowed: Bool) { authorized = allowed }
    func inspectLocalInstallation() async {
        inspections += 1
        if holdInspection {
            await withCheckedContinuation { inspectionContinuation = $0 }
        }
        if cached {
            readyDirectory = FileManager.default.temporaryDirectory
            state.transition(to: .ready, downloadedBytes: 100)
        } else { state.transition(to: .notInstalled, downloadedBytes: verifiedBytes) }
        completedInspections += 1
    }
}

@MainActor
private final class ConsentTestEngine: NeuralTTSEngine {
    var onSegmentFinished: (@MainActor () -> Void)?
    var onPlaybackStarted: (@MainActor () -> Void)?
    var onSegmentProgress: (@MainActor (Double) -> Void)?
    var isPaused = false
    var spoken = 0
    func speak(request: SpeechRequest, from startIndex: Int, rateScale: Double) -> Bool {
        spoken += 1
        return true
    }
    func pause() { isPaused = true }
    func resume() { isPaused = false }
    func stop() { isPaused = false }
}
