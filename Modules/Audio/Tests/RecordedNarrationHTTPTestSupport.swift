#if os(macOS) || os(iOS)
import CryptoKit
import Foundation
@testable import Audio

enum NarrationHTTPFixtureError: Error {
    case invalidLoopbackEndpoint
    case timedOut(String)
}

@MainActor
func withNarrationHTTPFixture(
    mode: String,
    operation: @MainActor (NarrationHTTPFixture) async throws -> Void
) async throws {
    let fixture = try NarrationHTTPFixture(mode: mode)
    do {
        try await operation(fixture)
        await fixture.close()
    } catch {
        await fixture.close()
        throw error
    }
}

/// Only this test adapter rewrites an already-authorized logical HTTPS request
/// to a bounded loopback endpoint. Production manifest validation is unchanged.
@MainActor
final class NarrationHTTPFixture {
    static let chunkBytes = 65_536
    static let audio = Data((0..<(chunkBytes * 2)).map { UInt8(($0 * 31 + 17) % 251) })
    static let firstRange = "bytes=0-65535"
    static let secondRange = "bytes=65536-131071"

    struct Request: Decodable {
        let resource: String
        let range: String?
        let accept: String?
        let acceptEncoding: String?
        let status: Int
    }

    let root = FileManager.default.temporaryDirectory.appendingPathComponent("narration-http-\(UUID().uuidString)")
    let identity = UUID().uuidString.lowercased()
    let endpoint: URL
    let manifest: RecordedNarrationManifest
    private var drivers: [LoopbackNativeNarrationDriver] = []

    init(mode: String) throws {
        guard let value = ProcessInfo.processInfo.environment["CHANGDAO_HTTP_FIXTURE_URL"],
              let url = URL(string: value), url.scheme == "http", url.host == "127.0.0.1",
              url.port != nil, url.user == nil, url.password == nil,
              url.query == nil, url.fragment == nil, ["", "/"].contains(url.path)
        else { throw NarrationHTTPFixtureError.invalidLoopbackEndpoint }
        endpoint = url
        let audio = Self.audio
        let cues = Data("{}".utf8)
        func sha(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
        let file = NarrationAssetFile(path: "audio.m4a", bytes: Int64(audio.count), sha256: sha(audio), chunks: [
            .init(offset: 0, size: Int64(Self.chunkBytes), sha256: sha(Data(audio.prefix(Self.chunkBytes)))),
            .init(offset: Int64(Self.chunkBytes), size: Int64(Self.chunkBytes), sha256: sha(Data(audio.suffix(Self.chunkBytes)))),
        ])
        manifest = RecordedNarrationManifest(schemaVersion: 1, contentVersion: "wire-fixture-not-a-media-release", locale: "de-DE",
            voiceID: "synthetic-bytes-not-a-voice", voiceName: "Transport fixture",
            baseURL: URL(string: "https://narration-fixture.invalid/wire/\(mode)/\(identity)/")!,
            assets: [.init(chapter: 7, mode: .original, duration: 5, scriptSHA256: sha(audio),
                           audio: file, timeline: .init(path: "cues.json", bytes: Int64(cues.count), sha256: sha(cues)))])
    }

    func downloads(
        retryDelay: @escaping @MainActor (Double) async -> Void = { _ in }
    ) throws -> RecordedNarrationDownloads {
        let driver = LoopbackNativeNarrationDriver(endpoint: endpoint)
        drivers.append(driver)
        return try RecordedNarrationDownloads(catalog: [manifest], root: root, driver: driver,
            availableCapacity: { 1_000_000_000 }, retryDelay: retryDelay)
    }

    func requests() async throws -> [Request] {
        let url = endpoint.appendingPathComponent("requests/\(identity)")
        let request = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData)
        let (data, _) = try await URLSession.shared.data(for: request)
        return try JSONDecoder().decode([Request].self, from: data)
    }

    func allowResponses() async throws {
        var request = URLRequest(url: endpoint.appendingPathComponent("allow/\(identity)"))
        request.httpMethod = "POST"
        let (_, response) = try await URLSession.shared.data(for: request)
        guard (response as? HTTPURLResponse)?.statusCode == 204 else {
            throw NarrationHTTPFixtureError.invalidLoopbackEndpoint
        }
    }

    func wait(stage: String = "condition", _ condition: @MainActor () -> Bool) async throws {
        let deadline = ContinuousClock.now.advanced(by: .seconds(12))
        while ContinuousClock.now < deadline {
            if condition() { return }
            try await Task.sleep(for: .milliseconds(10))
        }
        throw NarrationHTTPFixtureError.timedOut(stage)
    }

    func close() async {
        for driver in drivers { await driver.close() }
        try? FileManager.default.removeItem(at: root)
    }
}

@MainActor
final class NarrationHTTPRetryGate {
    var waiting = false
    var requestedDelay = 0.0
    private var continuation: CheckedContinuation<Void, Never>?

    func wait(_ delay: Double) async {
        requestedDelay = delay
        waiting = true
        await withCheckedContinuation { continuation = $0 }
    }

    func release() {
        continuation?.resume()
        continuation = nil
        waiting = false
    }
}

@MainActor
private final class LoopbackNativeNarrationDriver: SuspendableRemoteModelTransferDriving {
    var eventHandler: (@MainActor (RemoteModelTransferEvent) -> Void)?
    var allowsCellularAccess = false
    private let endpoint: URL
    private let native: BackgroundRemoteModelTransferDriver
    private var originals: [RemoteModelTransferDescriptor: RemoteModelTransferDescriptor] = [:]
    private var closing = false

    init(endpoint: URL) {
        self.endpoint = endpoint
        native = BackgroundRemoteModelTransferDriver(sessionIdentifier: "wire-fixture-\(UUID().uuidString)")
        native.eventHandler = { [weak self] event in
            guard let self else { Self.discardCompletedFile(event); return }
            self.receive(event)
        }
    }

    func start(_ descriptor: RemoteModelTransferDescriptor) {
        guard !closing else { return }
        do {
            var object = try JSONSerialization.jsonObject(with: JSONEncoder().encode(descriptor)) as! [String: Any]
            var components = URLComponents(url: endpoint, resolvingAgainstBaseURL: false)!
            components.path = descriptor.remoteURL.path
            object["remoteURL"] = components.url!.absoluteString
            let wire = try JSONDecoder().decode(RemoteModelTransferDescriptor.self,
                from: JSONSerialization.data(withJSONObject: object))
            originals[wire] = descriptor
            native.allowsCellularAccess = allowsCellularAccess
            native.start(wire)
        } catch {
            eventHandler?(.failed(descriptor: descriptor, failure: .init(errorCode: (error as NSError).code,
                                                                        isConnectivityFailure: false)))
        }
    }

    func setSuspended(_ value: Bool) { native.setSuspended(value) }
    func cancel(taskIdentifier: Int) { native.cancel(taskIdentifier: taskIdentifier) }

    func cancelWaitingWiFiOnlyTask(for descriptor: RemoteModelTransferDescriptor) async -> Bool {
        guard let wire = originals.first(where: { $0.value == descriptor })?.key else { return false }
        return await native.cancelWaitingWiFiOnlyTask(for: wire)
    }

    func restoredTransfers() async -> [RemoteModelRestoredTransfer] {
        await native.restoredTransfers().compactMap { transfer in
            guard let original = originals[transfer.descriptor] else { return nil }
            return .init(descriptor: original, bytesReceived: transfer.bytesReceived, taskIdentifier: transfer.taskIdentifier)
        }
    }

    func close() async {
        closing = true
        eventHandler = nil
        for task in await native.restoredTransfers() { native.cancel(taskIdentifier: task.taskIdentifier) }
        for _ in 0..<100 {
            if await native.restoredTransfers().isEmpty { break }
            try? await Task.sleep(for: .milliseconds(10))
        }
    }

    private func receive(_ event: RemoteModelTransferEvent) {
        guard !closing, let handler = eventHandler else { Self.discardCompletedFile(event); return }
        switch event {
        case let .progress(descriptor, bytes):
            if let original = originals[descriptor] { handler(.progress(descriptor: original, bytesReceived: bytes)) }
        case let .waitingForNetwork(descriptor):
            if let original = originals[descriptor] { handler(.waitingForNetwork(descriptor: original)) }
        case let .failed(descriptor, error):
            if let original = originals[descriptor] { handler(.failed(descriptor: original, failure: error)) }
        case let .completed(descriptor, response, url):
            guard let original = originals[descriptor] else { Self.discardCompletedFile(event); return }
            handler(.completed(descriptor: original, response: response, fileURL: url))
        case .finishedBackgroundEvents:
            handler(.finishedBackgroundEvents)
        }
    }

    private static func discardCompletedFile(_ event: RemoteModelTransferEvent) {
        if case let .completed(_, _, url) = event { try? FileManager.default.removeItem(at: url) }
    }
}
#endif
