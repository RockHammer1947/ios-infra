import Foundation
import Testing
@testable import Audio

@Suite("Remote model runtime")
@MainActor
struct RemoteModelRuntimeTests {
    @Test("A consent-gated startup recognizes installed narration without a transfer")
    func recognizesInstalledNarrationWithoutDownload() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: true)
        defer { fixture.remove() }
        let driver = RuntimeTransferDriver()
        let manager = try RemoteModelManager(
            manifest: fixture.manifest, root: fixture.root, transferDriver: driver, applicationIsActive: true
        )

        await manager.recognizeInstalledModel()
        #expect(manager.state.phase == .notInstalled)
        #expect(driver.started.isEmpty)

        let store = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)
        let candidate = try fixture.write(Data("abcdef".utf8), named: "complete-model")
        try await store.commitChunk(fileName: "model.onnx", index: 0, from: candidate)
        let installed = try await store.installIfComplete()
        await manager.recognizeInstalledModel()

        #expect(manager.state.phase == .ready)
        #expect(manager.readyDirectory == installed)
        #expect(manager.state.bytes == 6)
        #expect(driver.started.isEmpty)
    }

    @Test("Cellular approval resumes the waiting range without losing verified bytes")
    func switchesAWaitingWiFiRangeAfterApproval() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: false)
        defer { fixture.remove() }
        let store = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)
        let first = try fixture.write(Data("abc".utf8), named: "verified-range")
        try await store.commitChunk(fileName: "model.onnx", index: 0, from: first)
        let driver = RuntimeTransferDriver()
        let manager = try RemoteModelManager(
            manifest: fixture.manifest, root: fixture.root, transferDriver: driver, applicationIsActive: true
        )
        manager.setAllowsCellularAccess(false)
        manager.startIfNeeded()
        try await waitForRuntimeCondition { driver.started.count == 1 }
        let waiting = try #require(driver.started.first)
        driver.emit(.waitingForNetwork(descriptor: waiting))
        #expect(manager.state.phase == .waitingForNetwork)

        manager.setAllowsCellularAccess(true)
        try await waitForRuntimeCondition { driver.started.count == 2 }
        #expect(driver.started == [waiting, waiting])
        #expect(waiting.offset == 3)
        #expect(manager.state.phase == .downloading)
        #expect(manager.state.bytes == 3)
    }

    @Test("The signed model manifest is loaded from an app bundle resource")
    func manifestLoadsFromBundle() throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: true)
        defer { fixture.remove() }
        let bundleURL = fixture.root.appendingPathComponent("RemoteModelRuntimeFixture.bundle", isDirectory: true)
        try FileManager.default.createDirectory(at: bundleURL, withIntermediateDirectories: true)
        let info: [String: Any] = [
            "CFBundleIdentifier": "com.rockhammerlabs.remote-model-fixture",
            "CFBundleName": "RemoteModelRuntimeFixture",
            "CFBundlePackageType": "BNDL",
        ]
        let infoData = try PropertyListSerialization.data(fromPropertyList: info, format: .xml, options: 0)
        try infoData.write(to: bundleURL.appendingPathComponent("Info.plist"))
        try JSONEncoder().encode(fixture.manifest)
            .write(to: bundleURL.appendingPathComponent("melo-en-fp32-v1.json"))
        let bundle = try #require(Bundle(url: bundleURL))

        let loaded = try RemoteModelManifestLoader.load(bundle: bundle)

        #expect(loaded == fixture.manifest)
    }

    @Test("Observable download state reports deterministic bytes and progress")
    func observableProgress() {
        let state = ModelDownloadState(totalBytes: 200)
        state.transition(to: .downloading, downloadedBytes: 50)

        #expect(state.phase == .downloading)
        #expect(state.bytes == 50)
        #expect(state.total == 200)
        #expect(state.progress == 0.25)
        #expect(state.statusText == "Preparing narration · 25%")

        state.transition(to: .waitingForNetwork, downloadedBytes: 50)
        #expect(state.statusText == "Waiting for a network connection")
        state.transition(to: .verifying, downloadedBytes: 200)
        #expect(state.statusText == "Finishing narration setup")
    }

    @Test("Voice preparation copy does not expose its delivery implementation")
    func implementationNeutralVoiceCopy() {
        let state = ModelDownloadState(totalBytes: 200)
        let phases: [ModelDownloadPhase] = [
            .notInstalled,
            .queued,
            .waitingForNetwork,
            .downloading,
            .verifying,
            .ready,
            .failed(.manifest),
            .failed(.network),
            .failed(.server(statusCode: 503)),
            .failed(.integrity),
            .failed(.insufficientStorage),
            .failed(.unknown),
        ]

        for phase in phases {
            state.transition(to: phase, downloadedBytes: 50)
            let copy = state.statusText.lowercased()
            #expect(!copy.contains("model"))
            #expect(!copy.contains("download"))
            #expect(!copy.contains("offline"))
        }
    }

    @Test("A transfer descriptor creates the exact Range and survives task restoration")
    func rangeDescriptorRoundTrip() throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: false)
        defer { fixture.remove() }
        let descriptor = try RemoteModelTransferDescriptor(
            manifest: fixture.manifest,
            fileIndex: 0,
            chunkIndex: 1
        )

        #expect(descriptor.request.value(forHTTPHeaderField: "Range") == "bytes=3-5")
        let wifiRequest = descriptor.request(allowsCellularAccess: false)
        #expect(!wifiRequest.allowsCellularAccess)
        #expect(!wifiRequest.allowsExpensiveNetworkAccess)
        #expect(descriptor.request.url == URL(string: "https://models.example.test/fixture/model.onnx"))
        #expect(RemoteModelTransferDescriptor(taskDescription: descriptor.taskDescription) == descriptor)
        #expect(RemoteModelBackgroundSession.identifier(
            bundleIdentifier: "com.rockhammerlabs.changdao"
        ) == "com.rockhammerlabs.changdao.remote-model-download")
        #expect(RemoteModelBackgroundSession.identifier(
            bundleIdentifier: "com.rockhammerlabs.zhuangzi"
        ) == "com.rockhammerlabs.zhuangzi.remote-model-download")
    }

    @Test("A successful background completion is consumed instead of leaking task identifiers")
    func completedTaskTrackingIsBounded() {
        let tracker = BackgroundRemoteModelTransferDriver.CompletionTracker()
        tracker.markCompleted(42)

        #expect(!tracker.isEmpty)
        #expect(tracker.consumeCompleted(42))
        #expect(tracker.isEmpty)
        #expect(!tracker.consumeCompleted(42))
    }

    @Test("Startup scans verified chunks and reattaches one background task without duplicating it")
    func startupReattachesAndResumes() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: false)
        defer { fixture.remove() }
        let store = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)
        let first = try fixture.write(Data("abc".utf8), named: "first")
        try await store.commitChunk(fileName: "model.onnx", index: 0, from: first)
        let active = try RemoteModelTransferDescriptor(
            manifest: fixture.manifest,
            fileIndex: 0,
            chunkIndex: 1
        )
        let driver = RuntimeTransferDriver(
            restored: [.init(descriptor: active, bytesReceived: 1)]
        )
        let manager = try RemoteModelManager(
            manifest: fixture.manifest,
            root: fixture.root,
            transferDriver: driver,
            applicationIsActive: true
        )

        manager.startIfNeeded()
        try await waitForRuntimeCondition { manager.state.phase == .downloading }

        #expect(driver.started.isEmpty, "the restored URLSession task must not be duplicated")
        #expect(manager.state.bytes == 4, "three verified bytes plus one active transfer byte")
        #expect(manager.state.total == 6)
    }

    @Test("A completed background chunk is committed and publishes ready exactly once")
    func completedTransferInstallsModel() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: true)
        defer { fixture.remove() }
        let driver = RuntimeTransferDriver()
        let manager = try RemoteModelManager(
            manifest: fixture.manifest,
            root: fixture.root,
            transferDriver: driver,
            applicationIsActive: true
        )

        manager.startIfNeeded()
        try await waitForRuntimeCondition { driver.started.count == 1 }
        let transfer = try #require(driver.started.first)
        let candidate = try fixture.write(Data("abcdef".utf8), named: "download")
        driver.emit(.completed(
            descriptor: transfer,
            response: .init(
                statusCode: 206,
                contentRange: "bytes 0-5/6",
                etag: "\"fixture-v1\"",
                retryAfter: nil
            ),
            fileURL: candidate
        ))
        try await waitForRuntimeCondition { manager.state.phase == .ready }

        let installed = try #require(manager.readyDirectory)
        #expect(try Data(contentsOf: installed.appendingPathComponent("model.onnx")) == Data("abcdef".utf8))
        #expect(manager.state.bytes == 6)
        #expect(driver.started.count == 1)
    }

    @Test("A Range request answered with one 200 full object seeds every chunk without redownloading it")
    func fullObjectResponseIsConsumedOnce() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: false)
        defer { fixture.remove() }
        let driver = RuntimeTransferDriver()
        let manager = try RemoteModelManager(
            manifest: fixture.manifest,
            root: fixture.root,
            transferDriver: driver,
            applicationIsActive: true
        )

        manager.startIfNeeded()
        try await waitForRuntimeCondition { driver.started.count == 1 }
        let transfer = try #require(driver.started.first)
        let fullObject = try fixture.write(Data("abcdef".utf8), named: "full-object")
        driver.emit(.completed(
            descriptor: transfer,
            response: .init(
                statusCode: 200,
                contentRange: nil,
                etag: "\"fixture-v1\"",
                retryAfter: nil
            ),
            fileURL: fullObject
        ))
        try await waitForRuntimeCondition { manager.state.phase == .ready }

        #expect(driver.started.count == 1, "the same six-byte object must not be fetched again for chunk two")
        let installed = try #require(manager.readyDirectory)
        #expect(try Data(contentsOf: installed.appendingPathComponent("model.onnx")) == Data("abcdef".utf8))
    }

    @Test("Insufficient remaining capacity fails before any transfer and can be retried")
    func insufficientStoragePreflight() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: true)
        defer { fixture.remove() }
        let driver = RuntimeTransferDriver()
        let manager = try RemoteModelManager(
            manifest: fixture.manifest,
            root: fixture.root,
            transferDriver: driver,
            applicationIsActive: true,
            availableCapacity: { 64 * 1024 * 1024 }
        )

        manager.startIfNeeded()
        try await waitForRuntimeCondition { manager.state.phase == .failed(.insufficientStorage) }

        #expect(driver.started.isEmpty)
        #expect(manager.state.canRetry)
        #expect(manager.state.statusText.contains("storage"))
    }

    @Test("Capacity budget includes the unfinished download, a complete assembly, and safety margin")
    func capacityBudgetIncludesPeakDoubleOccupancy() {
        let installedSize: Int64 = 175_420_465
        let verifiedBytes: Int64 = 23_000_000

        #expect(
            RemoteModelManager.requiredCapacity(
                installedSize: installedSize,
                verifiedBytes: verifiedBytes
            ) == 394_949_794
        )
    }
}
