import Foundation
import Testing
@testable import Audio

@Suite("Model download authorization boundary")
@MainActor
struct RemoteModelAuthorizationTests {
    @Test("Retry without authorization cannot turn an existing failure into a permanent queued spinner")
    func unapprovedRetry() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: true)
        defer { fixture.remove() }
        let driver = RuntimeTransferDriver()
        let manager = try RemoteModelManager(manifest: fixture.manifest, root: fixture.root,
            transferDriver: driver, applicationIsActive: true)
        manager.setDownloadAuthorization(false)
        manager.state.transition(to: .failed(.network))
        manager.retry()
        try await Task.sleep(for: .milliseconds(40))
        #expect(driver.started.isEmpty)
        #expect(manager.state.phase == .failed(.network))
    }

    @Test("Inspecting or retrying an unapproved voice never creates a network task")
    func unapprovedInspection() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: false)
        defer { fixture.remove() }
        let driver = RuntimeTransferDriver()
        let manager = try RemoteModelManager(manifest: fixture.manifest, root: fixture.root,
            transferDriver: driver, applicationIsActive: true)
        manager.setDownloadAuthorization(false)
        await manager.inspectLocalInstallation()
        manager.startIfNeeded()
        manager.retry()
        try await Task.sleep(for: .milliseconds(40))
        #expect(driver.started.isEmpty)
        #expect(manager.readyDirectory == nil)
        #expect(manager.state.phase == .notInstalled)
        manager.setDownloadAuthorization(true)
        manager.startIfNeeded()
        try await waitForRuntimeCondition { driver.started.count == 1 }
    }

    @Test("An installed voice is available offline without download approval")
    func cachedInstallation() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: true)
        defer { fixture.remove() }
        let store = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)
        let candidate = try fixture.write(Data("abcdef".utf8), named: "cached")
        try await store.commitChunk(fileName: "model.onnx", index: 0, from: candidate)
        _ = try await store.installIfComplete()
        let driver = RuntimeTransferDriver()
        let manager = try RemoteModelManager(manifest: fixture.manifest, root: fixture.root,
            transferDriver: driver, applicationIsActive: false)
        manager.setDownloadAuthorization(false)
        await manager.inspectLocalInstallation()
        #expect(manager.state.phase == .ready)
        #expect(manager.readyDirectory != nil)
        #expect(driver.started.isEmpty)
    }

    @Test("All verified chunks recover a missing installation marker without requesting network approval")
    func locallyCompleteRecovery() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: true)
        defer { fixture.remove() }
        let store = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)
        try await store.commitChunk(fileName: "model.onnx", index: 0,
            from: try fixture.write(Data("abcdef".utf8), named: "complete-chunk"))
        let driver = RuntimeTransferDriver()
        let manager = try RemoteModelManager(manifest: fixture.manifest, root: fixture.root,
            transferDriver: driver, applicationIsActive: true)
        manager.setDownloadAuthorization(false)
        await manager.inspectLocalInstallation()
        #expect(manager.state.phase == .ready)
        #expect(manager.readyDirectory != nil)
        #expect(driver.started.isEmpty)
    }

    @Test("A late completed chunk cannot schedule its successor after download authorization is removed")
    func lateCompletion() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: false)
        defer { fixture.remove() }
        let driver = RuntimeTransferDriver()
        let manager = try RemoteModelManager(manifest: fixture.manifest, root: fixture.root,
            transferDriver: driver, applicationIsActive: true)
        manager.startIfNeeded()
        try await waitForRuntimeCondition { driver.started.count == 1 }
        let first = try #require(driver.started.first)
        manager.setDownloadAuthorization(false)
        driver.complete(first, contentRange: "bytes 0-2/6", etag: "\"fixture\"",
            fileURL: try fixture.write(Data("abc".utf8), named: "late"))
        try await waitForRuntimeCondition { manager.state.bytes == 3 && manager.activeTransfer == nil }
        #expect(driver.started.count == 1)
        #expect(manager.state.phase == .notInstalled)
        manager.setDownloadAuthorization(true)
        manager.startIfNeeded()
        try await waitForRuntimeCondition { driver.started.count == 2 }
        #expect(driver.started.last?.offset == 3)
    }
}
