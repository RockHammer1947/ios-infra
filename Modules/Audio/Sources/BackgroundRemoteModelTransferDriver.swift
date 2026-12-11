import Foundation

@MainActor
final class BackgroundRemoteModelTransferDriver: NSObject, RemoteModelTransferDriving, URLSessionDownloadDelegate {
    var eventHandler: (@MainActor (RemoteModelTransferEvent) -> Void)?
    var allowsCellularAccess = true

    private var session: URLSession!
    private let completionTracker = CompletionTracker()

    override init() {
        super.init()
        let configuration: URLSessionConfiguration
        #if os(iOS)
            configuration = .background(withIdentifier: RemoteModelBackgroundSession.identifier)
            configuration.sessionSendsLaunchEvents = true
            configuration.waitsForConnectivity = true
            configuration.isDiscretionary = false
        #else
            configuration = .ephemeral
        #endif
        configuration.allowsCellularAccess = true
        configuration.httpMaximumConnectionsPerHost = 1
        let queue = OperationQueue()
        queue.name = "\(RemoteModelBackgroundSession.identifier).delegate"
        queue.maxConcurrentOperationCount = 1
        session = URLSession(configuration: configuration, delegate: self, delegateQueue: queue)
    }

    func restoredTransfers() async -> [RemoteModelRestoredTransfer] {
        await withCheckedContinuation { continuation in
            session.getAllTasks { tasks in
                let restored = tasks.compactMap { task -> RemoteModelRestoredTransfer? in
                    guard let descriptor = RemoteModelTransferDescriptor(taskDescription: task.taskDescription)
                    else {
                        task.cancel()
                        return nil
                    }
                    return RemoteModelRestoredTransfer(
                        descriptor: descriptor,
                        bytesReceived: max(0, task.countOfBytesReceived),
                        taskIdentifier: task.taskIdentifier
                    )
                }
                continuation.resume(returning: restored)
            }
        }
    }

    func start(_ descriptor: RemoteModelTransferDescriptor) {
        let task = session.downloadTask(with: descriptor.request(allowsCellularAccess: allowsCellularAccess))
        task.taskDescription = descriptor.taskDescription
        task.resume()
    }

    func cancel(taskIdentifier: Int) {
        session.getAllTasks { tasks in
            tasks.first(where: { $0.taskIdentifier == taskIdentifier })?.cancel()
        }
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
        _: URLSession,
        downloadTask: URLSessionDownloadTask,
        didFinishDownloadingTo location: URL
    ) {
        guard let descriptor = RemoteModelTransferDescriptor(taskDescription: downloadTask.taskDescription),
              let response = downloadTask.response as? HTTPURLResponse
        else { return }
        completionTracker.markCompleted(downloadTask.taskIdentifier)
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
        _: URLSession,
        task: URLSessionTask,
        didCompleteWithError error: (any Error)?
    ) {
        let completed = completionTracker.consumeCompleted(task.taskIdentifier)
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
