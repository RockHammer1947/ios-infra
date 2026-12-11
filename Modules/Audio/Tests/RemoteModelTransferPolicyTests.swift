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
    }
}
