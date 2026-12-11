import CryptoKit
import Foundation
import Testing
@testable import Audio

@MainActor
func waitForRuntimeCondition(
    timeout: Duration = .seconds(2),
    _ condition: @escaping @MainActor () -> Bool
) async throws {
    let clock = ContinuousClock()
    let deadline = clock.now.advanced(by: timeout)
    while !condition(), clock.now < deadline {
        try await Task.sleep(for: .milliseconds(10))
    }
    #expect(condition())
}

@MainActor
final class RuntimeTransferDriver: RemoteModelTransferDriving {
    var eventHandler: (@MainActor (RemoteModelTransferEvent) -> Void)?
    var allowsCellularAccess = true
    private(set) var started: [RemoteModelTransferDescriptor] = []
    private(set) var waitingWiFiTransfer: RemoteModelTransferDescriptor?
    private let restored: [RemoteModelRestoredTransfer]

    init(restored: [RemoteModelRestoredTransfer] = []) {
        self.restored = restored
    }

    func restoredTransfers() async -> [RemoteModelRestoredTransfer] { restored }
    func start(_ descriptor: RemoteModelTransferDescriptor) {
        started.append(descriptor)
        waitingWiFiTransfer = allowsCellularAccess ? nil : descriptor
    }
    func cancel(taskIdentifier _: Int) {}
    func cancelWaitingWiFiOnlyTask(for descriptor: RemoteModelTransferDescriptor) async -> Bool {
        guard waitingWiFiTransfer == descriptor else { return false }
        waitingWiFiTransfer = nil
        return true
    }
    func emit(_ event: RemoteModelTransferEvent) { eventHandler?(event) }

    func emitConnectivityFailure(for descriptor: RemoteModelTransferDescriptor) {
        emit(.failed(
            descriptor: descriptor,
            failure: .init(
                errorCode: NSURLErrorNetworkConnectionLost,
                isConnectivityFailure: true
            )
        ))
    }

    func complete(
        _ descriptor: RemoteModelTransferDescriptor,
        contentRange: String,
        etag: String,
        fileURL: URL
    ) {
        emit(.completed(
            descriptor: descriptor,
            response: .init(
                statusCode: 206,
                contentRange: contentRange,
                etag: etag,
                retryAfter: nil
            ),
            fileURL: fileURL
        ))
    }
}

struct RemoteModelRuntimeFixture {
    let root: URL
    let manifest: RemoteModelManifest

    init(singleChunk: Bool) throws {
        root = FileManager.default.temporaryDirectory
            .appendingPathComponent("remote-model-runtime-\(UUID().uuidString)", isDirectory: true)
        let model = Data("abcdef".utf8)
        let chunks: [RemoteModelManifest.Chunk] = singleChunk
            ? [.init(offset: 0, size: 6, sha256: Self.digest(model))]
            : [
                .init(offset: 0, size: 3, sha256: Self.digest(Data("abc".utf8))),
                .init(offset: 3, size: 3, sha256: Self.digest(Data("def".utf8))),
            ]
        let baseURL = try #require(URL(string: "https://models.example.test/fixture/"))
        manifest = try RemoteModelManifest(
            schemaVersion: 1,
            release: "fixture-v1",
            engine: "melo",
            locale: "en",
            baseURL: baseURL,
            files: [.init(
                name: "model.onnx",
                object: "model.onnx",
                size: 6,
                sha256: Self.digest(model),
                chunks: chunks
            )],
            installedSize: 6
        ).validated()
    }

    func write(_ data: Data, named name: String) throws -> URL {
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        let url = root.appendingPathComponent(name)
        try data.write(to: url)
        return url
    }

    func remove() { try? FileManager.default.removeItem(at: root) }

    private static func digest(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }
}
