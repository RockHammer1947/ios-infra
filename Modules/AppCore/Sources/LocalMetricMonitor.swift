import Foundation
import MetricKit
import OSLog

enum LocalMetricReportKind: String, Sendable {
    case metric
    case diagnostic
}

struct LocalMetricReport: Sendable {
    let kind: LocalMetricReportKind
    let recordedAt: Date
    let payload: Data
}

protocol LocalMetricReportPersisting: Sendable {
    func persist(_ report: LocalMetricReport) async throws
}

/// A small, rotating store for Apple's own MetricKit JSON. Reports never leave
/// the app sandbox, are excluded from backup, and contain no app-added context.
actor LocalMetricReportStore: LocalMetricReportPersisting {
    private let root: URL
    private let maxReportCount: Int
    private let fileManager: FileManager

    init(
        root: URL,
        maxReportCount: Int = 24,
        fileManager: FileManager = .default
    ) {
        self.root = root
        self.maxReportCount = max(1, maxReportCount)
        self.fileManager = fileManager
    }

    func persist(_ report: LocalMetricReport) throws {
        try prepareRoot()
        let milliseconds = Int64(max(0, report.recordedAt.timeIntervalSince1970) * 1000)
        let file = root.appendingPathComponent(
            "\(report.kind.rawValue)-\(milliseconds)-\(UUID().uuidString.lowercased()).json"
        )
        try report.payload.write(to: file, options: .atomic)
        protect(file)
        try pruneIfNeeded()
    }

    private func prepareRoot() throws {
        try fileManager.createDirectory(at: root, withIntermediateDirectories: true)
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        var mutableRoot = root
        try mutableRoot.setResourceValues(values)
    }

    private func protect(_ file: URL) {
        #if os(iOS)
            try? fileManager.setAttributes(
                [.protectionKey: FileProtectionType.completeUntilFirstUserAuthentication],
                ofItemAtPath: file.path
            )
        #endif
    }

    private func pruneIfNeeded() throws {
        let files = try fileManager.contentsOfDirectory(
            at: root,
            includingPropertiesForKeys: nil,
            options: [.skipsHiddenFiles]
        )
        .compactMap { file -> (url: URL, recordedAtMilliseconds: Int64)? in
            guard
                file.pathExtension == "json",
                let recordedAtMilliseconds = file.localMetricReportTimestamp
            else { return nil }
            return (file, recordedAtMilliseconds)
        }
        .sorted { lhs, rhs in
            if lhs.recordedAtMilliseconds != rhs.recordedAtMilliseconds {
                return lhs.recordedAtMilliseconds < rhs.recordedAtMilliseconds
            }
            return lhs.url.lastPathComponent < rhs.url.lastPathComponent
        }

        guard files.count > maxReportCount else { return }
        for file in files.prefix(files.count - maxReportCount) {
            try fileManager.removeItem(at: file.url)
        }
    }
}

private extension URL {
    var localMetricReportTimestamp: Int64? {
        let stem = deletingPathExtension().lastPathComponent
        for kind in [LocalMetricReportKind.metric, .diagnostic] {
            let prefix = "\(kind.rawValue)-"
            guard stem.hasPrefix(prefix) else { continue }
            let suffix = stem.dropFirst(prefix.count)
            guard let separator = suffix.firstIndex(of: "-") else { return nil }
            return Int64(suffix[..<separator])
        }
        return nil
    }
}

protocol MetricKitSubscribing: AnyObject {
    func add(_ subscriber: any MXMetricManagerSubscriber)
    func remove(_ subscriber: any MXMetricManagerSubscriber)
}

extension MXMetricManager: MetricKitSubscribing {}

/// Receives Apple's daily aggregate metrics and sampled diagnostics. It adds no
/// breadcrumbs, text, URLs, file paths, or identifiers and performs no upload.
public final class LocalMetricMonitor: NSObject, MXMetricManagerSubscriber, @unchecked Sendable {
    public static let shared = LocalMetricMonitor(
        subscription: MXMetricManager.shared,
        store: LocalMetricReportStore(root: defaultRootDirectory())
    )

    private static let log = Logger(
        subsystem: "com.rockhammerlabs.daodejing",
        category: "metric-kit"
    )

    private let subscription: any MetricKitSubscribing
    private let store: any LocalMetricReportPersisting
    private let stateLock = NSLock()
    private var isStarted = false

    init(
        subscription: any MetricKitSubscribing,
        store: any LocalMetricReportPersisting
    ) {
        self.subscription = subscription
        self.store = store
        super.init()
    }

    public func start() {
        let shouldSubscribe = stateLock.withLock {
            guard !isStarted else { return false }
            isStarted = true
            return true
        }
        if shouldSubscribe {
            subscription.add(self)
        }
    }

    public func stop() {
        let shouldUnsubscribe = stateLock.withLock {
            guard isStarted else { return false }
            isStarted = false
            return true
        }
        if shouldUnsubscribe {
            subscription.remove(self)
        }
    }

    public func didReceive(_ payloads: [MXMetricPayload]) {
        persist(payloads.map {
            LocalMetricReport(
                kind: .metric,
                recordedAt: $0.timeStampEnd,
                payload: $0.jsonRepresentation()
            )
        })
    }

    public func didReceive(_ payloads: [MXDiagnosticPayload]) {
        persist(payloads.map {
            LocalMetricReport(
                kind: .diagnostic,
                recordedAt: $0.timeStampEnd,
                payload: $0.jsonRepresentation()
            )
        })
    }

    private func persist(_ reports: [LocalMetricReport]) {
        let store = store
        Task(priority: .utility) {
            for report in reports {
                do {
                    try await store.persist(report)
                } catch {
                    // Intentionally omit the error description: filesystem
                    // errors can include private container paths.
                    Self.log.error("metric_report_store_failed")
                }
            }
        }
    }

    private static func defaultRootDirectory() -> URL {
        let fileManager = FileManager.default
        let base = fileManager.urls(for: .applicationSupportDirectory, in: .userDomainMask).first
            ?? fileManager.temporaryDirectory
        return base.appendingPathComponent("LocalMetricReports", isDirectory: true)
    }
}
