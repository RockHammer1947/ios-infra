import Foundation
import Testing
@testable import Audio

@Suite("Remote model HTTP resume policy")
struct RemoteModelHTTPPolicyTests {
    private let chunk = RemoteModelManifest.Chunk(
        offset: 8,
        size: 4,
        sha256: String(repeating: "a", count: 64)
    )

    @Test("A matching 206 response can append to the current chunk")
    func validPartialContentAppends() throws {
        let decision = try RemoteModelHTTPPolicy.decision(
            statusCode: 206,
            contentRange: "bytes 10-11/20",
            etag: "\"immutable-v1\"",
            expectedETag: "\"immutable-v1\"",
            localChunkBytes: 2,
            chunk: chunk,
            objectSize: 20
        )

        #expect(decision == .append(etag: "\"immutable-v1\""))
    }

    @Test("206 rejects a mismatched range, object size, or ETag")
    func invalidPartialContentIsRejected() {
        #expect(throws: RemoteModelHTTPPolicy.ValidationError.self) {
            try RemoteModelHTTPPolicy.decision(
                statusCode: 206,
                contentRange: "bytes 9-11/20",
                etag: "\"immutable-v1\"",
                expectedETag: "\"immutable-v1\"",
                localChunkBytes: 2,
                chunk: chunk,
                objectSize: 20
            )
        }
        #expect(throws: RemoteModelHTTPPolicy.ValidationError.self) {
            try RemoteModelHTTPPolicy.decision(
                statusCode: 206,
                contentRange: "bytes 10-11/21",
                etag: "\"immutable-v1\"",
                expectedETag: "\"immutable-v1\"",
                localChunkBytes: 2,
                chunk: chunk,
                objectSize: 20
            )
        }
        #expect(throws: RemoteModelHTTPPolicy.ValidationError.self) {
            try RemoteModelHTTPPolicy.decision(
                statusCode: 206,
                contentRange: "bytes 10-11/20",
                etag: "\"changed-v2\"",
                expectedETag: "\"immutable-v1\"",
                localChunkBytes: 2,
                chunk: chunk,
                objectSize: 20
            )
        }
        #expect(throws: RemoteModelHTTPPolicy.ValidationError.self) {
            try RemoteModelHTTPPolicy.decision(
                statusCode: 206,
                contentRange: "bytes 10-11/20",
                etag: nil,
                expectedETag: nil,
                localChunkBytes: 2,
                chunk: chunk,
                objectSize: 20
            )
        }
    }

    @Test("A 200 response resets the partial instead of appending")
    func fullResponseResets() throws {
        let decision = try RemoteModelHTTPPolicy.decision(
            statusCode: 200,
            contentRange: nil,
            etag: "\"immutable-v1\"",
            expectedETag: "\"immutable-v1\"",
            localChunkBytes: 2,
            chunk: chunk,
            objectSize: 20
        )

        #expect(decision == .reset(etag: "\"immutable-v1\""))
    }

    @Test("416 verifies a locally complete chunk and restarts an incomplete one")
    func rangeNotSatisfiableDecision() throws {
        let complete = try RemoteModelHTTPPolicy.decision(
            statusCode: 416,
            contentRange: "bytes */20",
            etag: "\"immutable-v1\"",
            expectedETag: "\"immutable-v1\"",
            localChunkBytes: 4,
            chunk: chunk,
            objectSize: 20
        )
        let incomplete = try RemoteModelHTTPPolicy.decision(
            statusCode: 416,
            contentRange: "bytes */20",
            etag: "\"immutable-v1\"",
            expectedETag: "\"immutable-v1\"",
            localChunkBytes: 3,
            chunk: chunk,
            objectSize: 20
        )

        #expect(complete == .verifyLocal)
        #expect(incomplete == .restart)
    }
}
