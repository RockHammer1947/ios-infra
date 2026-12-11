import Foundation
import Testing
@testable import Audio

@Suite("Remote model transfer policy")
struct RemoteModelTransferPolicyTests {
    @Test("Wi-Fi-only consent is carried by every model request")
    func cellularAccessCanBeDisabled() throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: true)
        let descriptor = try RemoteModelTransferDescriptor(
            manifest: fixture.manifest,
            fileIndex: 0,
            chunkIndex: 0
        )

        #expect(descriptor.request(allowsCellularAccess: false).allowsCellularAccess == false)
        #expect(descriptor.request(allowsCellularAccess: true).allowsCellularAccess == true)
        #expect(!descriptor.request(allowsCellularAccess: false).allowsExpensiveNetworkAccess)
        #expect(descriptor.request(allowsCellularAccess: true).allowsExpensiveNetworkAccess)
    }

    @Test("Asset range requests do not participate in shared cookies")
    func rangeRequestDoesNotHandleCookies() throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: true)
        let descriptor = try RemoteModelTransferDescriptor(
            manifest: fixture.manifest, fileIndex: 0, chunkIndex: 0
        )
        let request = descriptor.request(allowsCellularAccess: false)

        #expect(!request.httpShouldHandleCookies)
        #expect(request.value(forHTTPHeaderField: "Cookie") == nil)
        #expect(request.value(forHTTPHeaderField: "Authorization") == nil)
        #expect(request.httpMethod == "GET")
        #expect(request.value(forHTTPHeaderField: "Range") == "bytes=0-\(descriptor.size - 1)")
        #expect(request.value(forHTTPHeaderField: "Accept-Encoding") == nil,
                "The legacy English model keeps its existing HTTP negotiation")
    }

    @Test("The transfer session has no shared cookie or credential storage")
    @MainActor
    func sessionDoesNotUseSharedStores() {
        let identifier = "com.rockhammerlabs.changdao.transfer-policy-tests"
        let configuration = BackgroundRemoteModelTransferDriver.makeConfiguration(sessionIdentifier: identifier)

        #expect(!configuration.httpShouldSetCookies)
        #expect(configuration.httpCookieAcceptPolicy == .never)
        #expect(configuration.httpCookieStorage == nil)
        #expect(configuration.urlCredentialStorage == nil)
        #if os(iOS)
            #expect(configuration.identifier == identifier)
            #expect(configuration.sessionSendsLaunchEvents)
            #expect(configuration.waitsForConnectivity)
        #endif
    }
}
