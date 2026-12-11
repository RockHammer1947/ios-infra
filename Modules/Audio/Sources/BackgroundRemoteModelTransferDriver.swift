import Foundation

@MainActor
final class BackgroundRemoteModelTransferDriver: NSObject, SuspendableRemoteModelTransferDriving, URLSessionDownloadDelegate {
    var eventHandler: (@MainActor (RemoteModelTransferEvent) -> Void)?
    var allowsCellularAccess = true

    private var session: URLSession!
    private var foregroundSession: URLSession?
    private let delegateQueue = OperationQueue()
    private nonisolated static let foregroundSessionName = "interactive-narration"
    private let completionTracker = CompletionTracker()
    private var suspended = false
    private var cancelledTaskIDs: Set<Int> = []

    override convenience init() {
        self.init(sessionIdentifier: RemoteModelBackgroundSession.identifier)
    }

    init(sessionIdentifier: String) {
        super.init()
        let configuration = Self.makeConfiguration(sessionIdentifier: sessionIdentifier)
        delegateQueue.name = "\(sessionIdentifier).delegate"
        delegateQueue.maxConcurrentOperationCount = 1
        session = URLSession(configuration: configuration, delegate: self, delegateQueue: delegateQueue)
    }

    static func makeConfiguration(sessionIdentifier: String) -> URLSessionConfiguration {
        let configuration: URLSessionConfiguration
        #if os(iOS)
            configuration = .background(withIdentifier: sessionIdentifier)
            configuration.sessionSendsLaunchEvents = true
            configuration.waitsForConnectivity = true
            configuration.isDiscretionary = false
        #else
            configuration = .ephemeral
        #endif
        configureAssetRequests(configuration)
        return configuration
    }

    static func makeForegroundConfiguration() -> URLSessionConfiguration {
        let configuration = URLSessionConfiguration.ephemeral
        // Interactive playback should not wait indefinitely for the daemon
        // or for a usable route. Bound both inactivity and the whole range.
        configuration.waitsForConnectivity = false
        configuration.timeoutIntervalForRequest = 10
        configuration.timeoutIntervalForResource = 20
        configuration.urlCache = nil
        configuration.requestCachePolicy = .reloadIgnoringLocalCacheData
        configureAssetRequests(configuration)
        return configuration
    }

    private static func configureAssetRequests(_ configuration: URLSessionConfiguration) {
        configuration.allowsCellularAccess = true
        configuration.httpMaximumConnectionsPerHost = 1
        // Asset URLs do not require a cookie or an account credential.
        configuration.httpShouldSetCookies = false
        configuration.httpCookieAcceptPolicy = .never
        configuration.httpCookieStorage = nil
        configuration.urlCredentialStorage = nil
    }

    func restoredTransfers() async -> [RemoteModelRestoredTransfer] {
        await currentTasks().compactMap { task, identifier in
            guard !cancelledTaskIDs.contains(identifier) else { return nil }
            guard let descriptor = RemoteModelTransferDescriptor(taskDescription: task.taskDescription) else {
                task.cancel()
                return nil
            }
            return RemoteModelRestoredTransfer(descriptor: descriptor,
                bytesReceived: max(0, task.countOfBytesReceived), taskIdentifier: identifier)
        }
    }

    private func currentTasks() async -> [(URLSessionTask, Int)] {
        let background = await session.allTasks
        let foreground = await foregroundSession?.allTasks ?? []
        return background.map { ($0, $0.taskIdentifier) } + foreground.map { ($0, -$0.taskIdentifier) }
    }

    func start(_ descriptor: RemoteModelTransferDescriptor) {
        start(descriptor, in: session)
    }

    func startForeground(_ descriptor: RemoteModelTransferDescriptor) {
        if foregroundSession == nil {
            let foreground = URLSession(configuration: Self.makeForegroundConfiguration(),
                delegate: self, delegateQueue: delegateQueue)
            foreground.sessionDescription = Self.foregroundSessionName
            foregroundSession = foreground
        }
        if let foregroundSession { start(descriptor, in: foregroundSession) }
    }

    private func start(_ descriptor: RemoteModelTransferDescriptor, in session: URLSession) {
        let task = session.downloadTask(with: descriptor.request(
            allowsCellularAccess: descriptor.cellularAccess ?? allowsCellularAccess))
        task.taskDescription = descriptor.taskDescription
        if !suspended { task.resume() }
    }

    func setSuspended(_ value: Bool) {
        suspended = value
        Task { @MainActor [weak self] in
            guard let self else { return }
            for (task, identifier) in await self.currentTasks() {
                // Cancellation and resuming use separate URLSession enumerations.
                // A stale snapshot must never resume a task already rejected by restore.
                if self.cancelledTaskIDs.contains(identifier) { continue }
                if self.suspended, task.state == .running { task.suspend() }
                if !self.suspended, task.state == .suspended { task.resume() }
            }
        }
    }

    func cancel(taskIdentifier: Int) {
        cancelledTaskIDs.insert(taskIdentifier)
        let source = taskIdentifier < 0 ? foregroundSession : session
        source?.getAllTasks { tasks in
            tasks.first(where: { $0.taskIdentifier == abs(taskIdentifier) })?.cancel()
        }
    }

    // Identifiers are only unique within one URLSession.
    private nonisolated static func completionID(_ task: URLSessionTask, in session: URLSession) -> Int {
        session.sessionDescription == foregroundSessionName ? -task.taskIdentifier : task.taskIdentifier
    }

    func cancelWaitingWiFiOnlyTask(for descriptor: RemoteModelTransferDescriptor) async -> Bool {
        await withCheckedContinuation { continuation in
            session.getAllTasks { tasks in
                guard let waiting = tasks.first(where: {
                    RemoteModelTransferDescriptor(taskDescription: $0.taskDescription) == descriptor
                        && $0.originalRequest?.allowsCellularAccess == false
                        && $0.state == .running
                }) else {
                    continuation.resume(returning: false)
                    return
                }
                // Prevent callbacks from the retired task from being mistaken
                // for the replacement task for the same verified range.
                waiting.taskDescription = nil
                waiting.cancel()
                continuation.resume(returning: true)
            }
        }
    }

    nonisolated func urlSession(
        _: URLSession,
        downloadTask: URLSessionDownloadTask,
        didWriteData _: Int64,
        totalBytesWritten: Int64,
        totalBytesExpectedToWrite _: Int64
    ) {
        guard let descriptor = RemoteModelTransferDescriptor(taskDescription: downloadTask.taskDescription)
        else { return }
        emit(.progress(descriptor: descriptor, bytesReceived: max(0, totalBytesWritten)))
    }

    nonisolated func urlSession(
        _ session: URLSession,
        downloadTask: URLSessionDownloadTask,
        didFinishDownloadingTo location: URL
    ) {
        guard let descriptor = RemoteModelTransferDescriptor(taskDescription: downloadTask.taskDescription),
              let response = downloadTask.response as? HTTPURLResponse
        else { return }
        completionTracker.markCompleted(Self.completionID(downloadTask, in: session))
        do {
            let stableURL = try Self.copyToStableTemporaryLocation(location)
            emit(.completed(
                descriptor: descriptor,
                response: RemoteModelTransferResponse(
                    statusCode: response.statusCode,
                    contentRange: response.value(forHTTPHeaderField: "Content-Range"),
                    etag: response.value(forHTTPHeaderField: "ETag"),
                    retryAfter: response.value(forHTTPHeaderField: "Retry-After")
                ),
                fileURL: stableURL
            ))
        } catch {
            emit(.failed(
                descriptor: descriptor,
                failure: RemoteModelTransferFailure(errorCode: (error as NSError).code, isConnectivityFailure: false)
            ))
        }
    }

    nonisolated func urlSession(
        _ session: URLSession,
        task: URLSessionTask,
        didCompleteWithError error: (any Error)?
    ) {
        let completed = completionTracker.consumeCompleted(Self.completionID(task, in: session))
        guard !completed,
              let error,
              let descriptor = RemoteModelTransferDescriptor(taskDescription: task.taskDescription)
        else { return }
        let code = (error as NSError).code
        let connectivityCodes = [
            NSURLErrorNotConnectedToInternet,
            NSURLErrorNetworkConnectionLost,
            NSURLErrorTimedOut,
            NSURLErrorInternationalRoamingOff,
            NSURLErrorDataNotAllowed,
        ]
        emit(.failed(
            descriptor: descriptor,
            failure: RemoteModelTransferFailure(
                errorCode: code,
                isConnectivityFailure: connectivityCodes.contains(code)
            )
        ))
    }

    nonisolated func urlSession(
        _: URLSession,
        taskIsWaitingForConnectivity task: URLSessionTask
    ) {
        guard let descriptor = RemoteModelTransferDescriptor(taskDescription: task.taskDescription)
        else { return }
        emit(.waitingForNetwork(descriptor: descriptor))
    }

    nonisolated func urlSessionDidFinishEvents(forBackgroundURLSession _: URLSession) {
        emit(.finishedBackgroundEvents)
    }

    private nonisolated func emit(_ event: RemoteModelTransferEvent) {
        Task { @MainActor [weak self] in self?.eventHandler?(event) }
    }

    private nonisolated static func copyToStableTemporaryLocation(_ location: URL) throws -> URL {
        let directory = FileManager.default.cachesDirectory
            .appendingPathComponent("RemoteModelTransfers", isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        let destination = directory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.copyItem(at: location, to: destination)
        return destination
    }

    final class CompletionTracker: @unchecked Sendable {
        private let lock = NSLock()
        private var completed = Set<Int>()

        func markCompleted(_ identifier: Int) {
            _ = lock.withLock { completed.insert(identifier) }
        }

        func consumeCompleted(_ identifier: Int) -> Bool {
            lock.withLock { completed.remove(identifier) != nil }
        }

        var count: Int { lock.withLock { completed.count } }
        var isEmpty: Bool { lock.withLock { completed.isEmpty } }
    }
}

private extension FileManager {
    var cachesDirectory: URL {
        urls(for: .cachesDirectory, in: .userDomainMask).first ?? temporaryDirectory
    }
}
