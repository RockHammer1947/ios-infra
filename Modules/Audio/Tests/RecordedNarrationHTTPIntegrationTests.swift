#if os(macOS) || os(iOS)
import Foundation
import Testing
@testable import Audio

@Suite("Recorded narration real HTTP delivery", .serialized,
       .enabled(if: ProcessInfo.processInfo.environment["CHANGDAO_HTTP_FIXTURE_URL"] != nil))
@MainActor
struct RecordedNarrationHTTPIntegrationTests {
    @Test("Verified chunks survive a real connection drop and coordinator recreation")
    func connectionDropAndDiskResume() async throws {
        try await withNarrationHTTPFixture(mode: "disconnect") { fixture in
            let gate = NarrationHTTPRetryGate()
            defer { gate.release() }
            var first: RecordedNarrationDownloads? = try fixture.downloads(retryDelay: { delay in await gate.wait(delay) })
            try await first?.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
            try await fixture.wait(stage: "connection failure reached retry gate") { gate.waiting }
            #expect(first?.downloadedBytes == Int64(NarrationHTTPFixture.chunkBytes))
            #expect(try await first?.readyReading(locale: "de-DE", chapter: 7, mode: .original) == nil)
            try first?.pause()
            gate.release()
            try await fixture.wait(stage: "paused coordinator drained") { first?.processing.isEmpty == true && first?.pumping == false }
            first = nil

            try await fixture.allowResponses()
            let resumed = try fixture.downloads()
            await resumed.restore()
            #expect(resumed.phase == .paused)
            try resumed.resume()
            try await fixture.wait(stage: "recreated coordinator completed") { resumed.phase == .ready || resumed.phase == .failed }
            #expect(resumed.failure == nil)
            let ready = try #require(await resumed.readyReading(locale: "de-DE", chapter: 7, mode: .original))
            #expect(try Data(contentsOf: ready.audioURL) == NarrationHTTPFixture.audio)
            let requests = try await fixture.requests().filter { $0.resource == "audio.m4a" }
            #expect(requests.filter { $0.range == NarrationHTTPFixture.firstRange }.count == 1)
            #expect(requests.filter { $0.range == NarrationHTTPFixture.secondRange }.count >= 2)
            #expect(requests.allSatisfy { $0.acceptEncoding == "identity" })
        }
    }

    @Test("A real HTTP 200 full-object fallback is checked before publication")
    func fullObjectFallbackAndReopenIntegrity() async throws {
        try await withNarrationHTTPFixture(mode: "full") { fixture in
            let downloads = try fixture.downloads()
            try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
            try await fixture.wait { downloads.phase == .ready || downloads.phase == .failed }
            #expect(downloads.failure == nil)
            let ready = try #require(await downloads.readyReading(locale: "de-DE", chapter: 7, mode: .original))
            #expect(try Data(contentsOf: ready.audioURL) == NarrationHTTPFixture.audio)
            let requests = try await fixture.requests().filter { $0.resource == "audio.m4a" }
            #expect(requests.count == 1)
            #expect(requests.first?.range == NarrationHTTPFixture.firstRange)
            #expect(requests.allSatisfy { $0.accept == "application/octet-stream" })
            try Data(repeating: 0, count: NarrationHTTPFixture.audio.count).write(to: ready.audioURL)
            let reopened = try fixture.downloads()
            #expect(try await reopened.readyReading(locale: "de-DE", chapter: 7, mode: .original) == nil)
        }
    }

    @Test("Native audio and timeline ranges request the same unencoded bytes as production readback")
    func requestsUnencodedRanges() async throws {
        try await withNarrationHTTPFixture(mode: "normal") { fixture in
            let downloads = try fixture.downloads()
            let plan = try await downloads.plan(locale: "de-DE", chapters: [7], accessible: [7])
            try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7],
                                        maximumAdditionalBytes: plan.additionalBytes)
            try await fixture.wait { downloads.phase == .ready || downloads.phase == .failed }
            #expect(downloads.phase == .ready)
            let requests = try await fixture.requests()
            #expect(requests.map(\.resource) == ["audio.m4a", "audio.m4a", "cues.json"])
            #expect(requests.map(\.acceptEncoding) == ["identity", "identity", "identity"])
        }
    }

    @Test("Malformed wire Content-Range headers fail without publishing audio")
    func invalidContentRange() async throws {
        try await withNarrationHTTPFixture(mode: "bad-range") { fixture in
            let downloads = try fixture.downloads()
            try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
            try await fixture.wait { downloads.phase == .failed }
            #expect(downloads.failure == .integrity)
            #expect(try await downloads.readyReading(locale: "de-DE", chapter: 7, mode: .original) == nil)
            let requests = try await fixture.requests().filter { $0.resource == "audio.m4a" }
            #expect(requests.count == 3)
        }
    }

    @Test("A wire ETag change drops the old prefix and fetches it again")
    func etagChange() async throws {
        try await withNarrationHTTPFixture(mode: "etag-switch") { fixture in
            let downloads = try fixture.downloads()
            try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
            try await fixture.wait { downloads.phase == .ready || downloads.phase == .failed }
            #expect(downloads.failure == nil)
            let ready = try #require(await downloads.readyReading(locale: "de-DE", chapter: 7, mode: .original))
            #expect(try Data(contentsOf: ready.audioURL) == NarrationHTTPFixture.audio)
            let requests = try await fixture.requests().filter { $0.resource == "audio.m4a" }
            #expect(requests.map(\.range) == [NarrationHTTPFixture.firstRange, NarrationHTTPFixture.secondRange,
                                             NarrationHTTPFixture.firstRange, NarrationHTTPFixture.secondRange])
        }
    }

    @Test("Correct HTTP headers cannot hide a corrupt response body")
    func corruptBody() async throws {
        try await withNarrationHTTPFixture(mode: "corrupt") { fixture in
            let downloads = try fixture.downloads()
            try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
            try await fixture.wait { downloads.phase == .failed }
            #expect(downloads.failure == .integrity)
            #expect(try await downloads.readyReading(locale: "de-DE", chapter: 7, mode: .original) == nil)
            let requests = try await fixture.requests().filter { $0.resource == "audio.m4a" }
            #expect(requests.count == 3)
        }
    }

    @Test("A real HTTP 503 waits for the retry gate and then recovers")
    func transientServerError() async throws {
        try await withNarrationHTTPFixture(mode: "once-503") { fixture in
            let gate = NarrationHTTPRetryGate()
            defer { gate.release() }
            let downloads = try fixture.downloads(retryDelay: { delay in await gate.wait(delay) })
            try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
            try await fixture.wait { gate.waiting && downloads.processing.isEmpty && !downloads.pumping }
            #expect(gate.requestedDelay >= 1)
            #expect(try await fixture.requests().filter { $0.resource == "audio.m4a" }.count == 1)
            gate.release()
            try await fixture.wait { downloads.phase == .ready || downloads.phase == .failed }
            #expect(downloads.phase == .ready)
        }
    }

    @Test("A real HTTP 404 is terminal rather than a purchase or region failure")
    func missingObject() async throws {
        try await withNarrationHTTPFixture(mode: "missing") { fixture in
            let downloads = try fixture.downloads()
            try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
            try await fixture.wait { downloads.phase == .failed }
            #expect(downloads.failure == .server(404))
            #expect(downloads.downloadedBytes == 0)
            #expect(try await fixture.requests().filter { $0.resource == "audio.m4a" }.count == 1)
        }
    }
}
#endif
