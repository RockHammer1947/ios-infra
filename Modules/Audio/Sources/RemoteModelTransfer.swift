import Foundation

struct RemoteModelTransferDescriptor: Codable, Equatable, Hashable, Sendable {
    /// Legacy model requests omit this. Recorded assets use an attempt token so
    /// a cancelled task's late callback cannot affect its replacement.
    var requestID: UUID?
    var cellularAccess: Bool?
    let release: String
    let fileName: String
    let fileIndex: Int
    let chunkIndex: Int
    let offset: Int64
    let size: Int64
    let objectSize: Int64
    let remoteURL: URL

    init(manifest: RemoteModelManifest, fileIndex: Int, chunkIndex: Int) throws {
        guard manifest.files.indices.contains(fileIndex) else {
            throw RemoteModelStore.StoreError.unknownFile("index:\(fileIndex)")
        }
        let file = manifest.files[fileIndex]
        guard file.chunks.indices.contains(chunkIndex) else {
            throw RemoteModelStore.StoreError.invalidChunkIndex(fileName: file.name, index: chunkIndex)
        }
        let chunk = file.chunks[chunkIndex]
        release = manifest.release
        fileName = file.name
        self.fileIndex = fileIndex
        self.chunkIndex = chunkIndex
        offset = chunk.offset
        size = chunk.size
        objectSize = file.size
        remoteURL = try manifest.remoteURL(for: file)
    }

    func request(allowsCellularAccess: Bool = true) -> URLRequest {
        var request = URLRequest(url: remoteURL)
        request.allowsCellularAccess = allowsCellularAccess
        request.allowsExpensiveNetworkAccess = allowsCellularAccess
        request.httpShouldHandleCookies = false
        request.httpMethod = "GET"
        request.setValue("bytes=\(offset)-\(offset + size - 1)", forHTTPHeaderField: "Range")
        request.setValue("application/octet-stream", forHTTPHeaderField: "Accept")
        if release.hasPrefix("asset-") {
            // The prerecorded manifest and origin readback both pin ranges
            // of the unencoded object, including the JSON cue files.
            request.setValue("identity", forHTTPHeaderField: "Accept-Encoding")
        }
        return request
    }

    var request: URLRequest {
        request(allowsCellularAccess: true)
    }

    var taskDescription: String {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return (try? encoder.encode(self).base64EncodedString()) ?? ""
    }

    init?(taskDescription: String?) {
        guard let taskDescription,
              let data = Data(base64Encoded: taskDescription),
              let decoded = try? JSONDecoder().decode(Self.self, from: data)
        else { return nil }
        self = decoded
    }
}

struct RemoteModelRestoredTransfer: Equatable, Sendable {
    let descriptor: RemoteModelTransferDescriptor
    let bytesReceived: Int64
    let taskIdentifier: Int

    init(
        descriptor: RemoteModelTransferDescriptor,
        bytesReceived: Int64,
        taskIdentifier: Int = 0
    ) {
        self.descriptor = descriptor
        self.bytesReceived = bytesReceived
        self.taskIdentifier = taskIdentifier
    }
}

struct RemoteModelTransferResponse: Equatable, Sendable {
    let statusCode: Int
    let contentRange: String?
    let etag: String?
    let retryAfter: String?
}

struct RemoteModelTransferFailure: Equatable, Sendable {
    let errorCode: Int
    let isConnectivityFailure: Bool
}

enum RemoteModelTransferEvent: Equatable, Sendable {
    case progress(descriptor: RemoteModelTransferDescriptor, bytesReceived: Int64)
    case waitingForNetwork(descriptor: RemoteModelTransferDescriptor)
    case completed(
        descriptor: RemoteModelTransferDescriptor,
        response: RemoteModelTransferResponse,
        fileURL: URL
    )
    case failed(descriptor: RemoteModelTransferDescriptor, failure: RemoteModelTransferFailure)
    case finishedBackgroundEvents
}

@MainActor
protocol RemoteModelTransferDriving: AnyObject {
    var eventHandler: (@MainActor (RemoteModelTransferEvent) -> Void)? { get set }
    var allowsCellularAccess: Bool { get set }
    func restoredTransfers() async -> [RemoteModelRestoredTransfer]
    func start(_ descriptor: RemoteModelTransferDescriptor)
    func cancel(taskIdentifier: Int)
    func cancelWaitingWiFiOnlyTask(for descriptor: RemoteModelTransferDescriptor) async -> Bool
}

@MainActor
protocol SuspendableRemoteModelTransferDriving: RemoteModelTransferDriving {
    func setSuspended(_ suspended: Bool)
    func startForeground(_ descriptor: RemoteModelTransferDescriptor)
}

extension SuspendableRemoteModelTransferDriving {
    func startForeground(_ descriptor: RemoteModelTransferDescriptor) { start(descriptor) }
}

enum RemoteModelBackgroundSession {
    static var identifier: String {
        identifier(bundleIdentifier: Bundle.main.bundleIdentifier)
    }

    static func identifier(bundleIdentifier: String?) -> String {
        "\(bundleIdentifier ?? "com.rockhammerlabs.classics").remote-model-download"
    }
}
