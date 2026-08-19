import Foundation
import MetricKit
import Testing
@testable import AppCore

@Suite("Local MetricKit monitoring")
struct LocalMetricMonitorTests {
    @Test("Metric reports stay local, retain their system payload, and use bounded storage")
    func boundedLocalStore() async throws {
        let root = FileManager.default.temporaryDirectory
            .appendingPathComponent("metric-store-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: root) }
        let store = LocalMetricReportStore(root: root, maxReportCount: 2)

        try await store.persist(.init(
            kind: .metric,
            recordedAt: Date(timeIntervalSince1970: 1),
            payload: Data("{\"sequence\":1}".utf8)
        ))
        try await store.persist(.init(
            kind: .diagnostic,
            recordedAt: Date(timeIntervalSince1970: 2),
            payload: Data("{\"sequence\":2}".utf8)
        ))
        try await store.persist(.init(
            kind: .metric,
            recordedAt: Date(timeIntervalSince1970: 3),
            payload: Data("{\"sequence\":3}".utf8)
        ))

        let files = try FileManager.default.contentsOfDirectory(
            at: root,
            includingPropertiesForKeys: nil
        )
        #expect(files.count == 2)
        let payloads = try files.map { try Data(contentsOf: $0) }
        #expect(!payloads.contains(Data("{\"sequence\":1}".utf8)))
        #expect(payloads.contains(Data("{\"sequence\":2}".utf8)))
        #expect(payloads.contains(Data("{\"sequence\":3}".utf8)))

        let values = try root.resourceValues(forKeys: [.isExcludedFromBackupKey])
        #expect(values.isExcludedFromBackup == true)
    }

    @Test("Stored report names contain only a fixed kind, time, and random local nonce")
    func privacySafeFileNames() async throws {
        let root = FileManager.default.temporaryDirectory
            .appendingPathComponent("metric-store-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: root) }
        let store = LocalMetricReportStore(root: root, maxReportCount: 2)
        let sensitiveMarker = "never-put-content-or-paths-in-file-names"

        try await store.persist(.init(
            kind: .diagnostic,
            recordedAt: Date(timeIntervalSince1970: 42),
            payload: Data(sensitiveMarker.utf8)
        ))

        let files = try FileManager.default.contentsOfDirectory(
            at: root,
            includingPropertiesForKeys: nil
        )
        let file = try #require(files.only)
        #expect(file.pathExtension == "json")
        #expect(file.lastPathComponent.hasPrefix("diagnostic-42000-"))
        #expect(!file.lastPathComponent.contains(sensitiveMarker))
    }

    @Test("Starting and stopping the monitor is idempotent")
    func idempotentSubscription() {
        let subscription = FakeMetricKitSubscription()
        let monitor = LocalMetricMonitor(
            subscription: subscription,
            store: RecordingMetricStore()
        )

        monitor.start()
        monitor.start()
        #expect(subscription.addCount == 1)

        monitor.stop()
        monitor.stop()
        #expect(subscription.removeCount == 1)
    }
}

private final class FakeMetricKitSubscription: MetricKitSubscribing {
    private(set) var addCount = 0
    private(set) var removeCount = 0

    func add(_: any MXMetricManagerSubscriber) {
        addCount += 1
    }

    func remove(_: any MXMetricManagerSubscriber) {
        removeCount += 1
    }
}

private actor RecordingMetricStore: LocalMetricReportPersisting {
    func persist(_: LocalMetricReport) async throws {}
}

private extension Collection {
    var only: Element? {
        count == 1 ? first : nil
    }
}
