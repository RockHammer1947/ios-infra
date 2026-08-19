import Foundation
import Testing
@testable import Audio

@Suite("Remote model transfer recovery")
@MainActor
struct RemoteModelTransferRecoveryTests {
    @Test("An ETag change clears every verified chunk for that file before restarting")
    func etagMismatchRestartsWholeFile() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: false)
        defer { fixture.remove() }
        let driver = RuntimeTransferDriver()
        let manager = try RemoteModelManager(
            manifest: fixture.manifest,
            root: fixture.root,
            transferDriver: driver,
            applicationIsActive: true
        )

        manager.startIfNeeded()
        try await waitForRuntimeCondition { driver.started.count == 1 }
        let first = try #require(driver.started.first)
        let firstCandidate = try fixture.write(Data("abc".utf8), named: "etag-first")
        driver.emit(.completed(
            descriptor: first,
            response: .init(
                statusCode: 206,
                contentRange: "bytes 0-2/6",
                etag: "\"fixture-v1\"",
                retryAfter: nil
            ),
            fileURL: firstCandidate
        ))
        try await waitForRuntimeCondition { driver.started.count == 2 }
        #expect(driver.started.last?.chunkIndex == 1)

        let second = try #require(driver.started.last)
        let secondCandidate = try fixture.write(Data("def".utf8), named: "etag-second")
        driver.emit(.completed(
            descriptor: second,
            response: .init(
                statusCode: 206,
                contentRange: "bytes 3-5/6",
                etag: "\"fixture-v2\"",
                retryAfter: nil
            ),
            fileURL: secondCandidate
        ))
        try await waitForRuntimeCondition { driver.started.count == 3 }

        #expect(driver.started.last?.chunkIndex == 0)
        let store = try RemoteModelStore(root: fixture.root, manifest: fixture.manifest)
        let scan = try await store.scan()
        #expect(scan.completedChunks.isEmpty)
        #expect(try await store.recordedETag(for: "model.onnx") == nil)
    }

    @Test("Background session completion waits until a downloaded chunk is verified and persisted")
    func backgroundCompletionWaitsForPersistence() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: true)
        defer { fixture.remove() }
        let driver = RuntimeTransferDriver()
        let manager = try RemoteModelManager(
            manifest: fixture.manifest,
            root: fixture.root,
            transferDriver: driver,
            applicationIsActive: false
        )
        var completionCalls = 0

        manager.registerBackgroundCompletion(
            identifier: RemoteModelBackgroundSession.identifier
        ) {
            completionCalls += 1
        }
        try await waitForRuntimeCondition { driver.started.count == 1 }
        let transfer = try #require(driver.started.first)
        let candidate = try fixture.write(Data("abcdef".utf8), named: "background-completion")
        driver.emit(.completed(
            descriptor: transfer,
            response: .init(
                statusCode: 206,
                contentRange: "bytes 0-5/6",
                etag: "\"fixture-v1\"",
                retryAfter: nil
            ),
            fileURL: candidate
        ))
        driver.emit(.finishedBackgroundEvents)

        #expect(completionCalls == 0)
        try await waitForRuntimeCondition { manager.state.phase == .ready && completionCalls == 1 }
    }

    @Test("Repeated server failures use bounded retries and end in a visible failure")
    func repeatedServerFailuresAreBounded() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: true)
        defer { fixture.remove() }
        let driver = RuntimeTransferDriver()
        let manager = try RemoteModelManager(
            manifest: fixture.manifest,
            root: fixture.root,
            transferDriver: driver,
            applicationIsActive: true
        )

        manager.startIfNeeded()
        try await waitForRuntimeCondition { driver.started.count == 1 }
        for attempt in 1 ... 3 {
            let transfer = try #require(driver.started.last)
            let candidate = try fixture.write(
                Data("server-error".utf8),
                named: "server-error-\(attempt)"
            )
            driver.emit(.completed(
                descriptor: transfer,
                response: .init(
                    statusCode: 500,
                    contentRange: nil,
                    etag: nil,
                    retryAfter: "0"
                ),
                fileURL: candidate
            ))
            if attempt < 3 {
                try await waitForRuntimeCondition(timeout: .seconds(4)) { driver.started.count == attempt + 1 }
            }
        }
        try await waitForRuntimeCondition { manager.state.phase == .failed(.server(statusCode: 500)) }
        #expect(driver.started.count == 3)
    }

    @Test("Connectivity failures back off without entering a permanent failure")
    func connectivityFailuresBackOffWithoutPermanentFailure() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: true)
        defer { fixture.remove() }
        let driver = RuntimeTransferDriver()
        var scheduledDelays: [Duration] = []
        let manager = try RemoteModelManager(
            manifest: fixture.manifest,
            root: fixture.root,
            transferDriver: driver,
            applicationIsActive: true,
            sleepBeforeRetry: { scheduledDelays.append($0) }
        )
        let expectedDelays: [Duration] = [
            .seconds(2),
            .seconds(4),
            .seconds(8),
            .seconds(16),
            .seconds(32),
            .seconds(60),
            .seconds(60),
        ]

        manager.startIfNeeded()
        try await waitForRuntimeCondition { driver.started.count == 1 }
        let originalDescriptor = try #require(driver.started.first)

        for (index, expectedDelay) in expectedDelays.enumerated() {
            let descriptor = try #require(driver.started.last)
            driver.emit(.failed(
                descriptor: descriptor,
                failure: .init(
                    errorCode: NSURLErrorNetworkConnectionLost,
                    isConnectivityFailure: true
                )
            ))

            #expect(manager.state.phase == .waitingForNetwork)
            try await waitForRuntimeCondition {
                scheduledDelays.count == index + 1 && driver.started.count == index + 2
            }
            #expect(scheduledDelays.last == expectedDelay)
            if case .failed = manager.state.phase {
                Issue.record("Connectivity retries must remain recoverable")
            }
        }

        #expect(scheduledDelays == expectedDelays)
        #expect(driver.started.allSatisfy { $0 == originalDescriptor })
    }

    @Test("A committed chunk resets its connectivity backoff")
    func successfulCommitResetsConnectivityBackoff() async throws {
        let fixture = try RemoteModelRuntimeFixture(singleChunk: false)
        defer { fixture.remove() }
        let driver = RuntimeTransferDriver()
        var scheduledDelays: [Duration] = []
        let manager = try RemoteModelManager(
            manifest: fixture.manifest,
            root: fixture.root,
            transferDriver: driver,
            applicationIsActive: true,
            sleepBeforeRetry: { scheduledDelays.append($0) }
        )

        manager.startIfNeeded()
        try await waitForRuntimeCondition { driver.started.count == 1 }
        for retryIndex in 1 ... 2 {
            let firstChunk = try #require(driver.started.last)
            driver.emitConnectivityFailure(for: firstChunk)
            try await waitForRuntimeCondition { driver.started.count == retryIndex + 1 }
        }
        #expect(scheduledDelays == [.seconds(2), .seconds(4)])

        let committedFirstChunk = try #require(driver.started.last)
        let firstCandidate = try fixture.write(Data("abc".utf8), named: "connectivity-reset-first")
        driver.complete(
            committedFirstChunk,
            contentRange: "bytes 0-2/6",
            etag: "\"fixture-v1\"",
            fileURL: firstCandidate
        )
        try await waitForRuntimeCondition { driver.started.count == 4 && driver.started.last?.chunkIndex == 1 }

        let secondChunk = try #require(driver.started.last)
        let secondCandidate = try fixture.write(Data("def".utf8), named: "connectivity-reset-second")
        driver.complete(
            secondChunk,
            contentRange: "bytes 3-5/6",
            etag: "\"fixture-v2\"",
            fileURL: secondCandidate
        )
        try await waitForRuntimeCondition { driver.started.count == 5 && driver.started.last?.chunkIndex == 0 }
        #expect(scheduledDelays == [.seconds(2), .seconds(4), .seconds(1)])

        let restartedFirstChunk = try #require(driver.started.last)
        driver.emitConnectivityFailure(for: restartedFirstChunk)
        try await waitForRuntimeCondition { driver.started.count == 6 }

        #expect(scheduledDelays == [
            .seconds(2),
            .seconds(4),
            .seconds(1),
            .seconds(2),
        ])
    }

    @Test("Retry-After supports both delta seconds and an HTTP date")
    func retryAfterParsing() throws {
        let now = try #require(ISO8601DateFormatter().date(from: "2026-08-19T00:00:00Z"))

        #expect(RemoteModelManager.retryDelay(from: "9", now: now) == 9)
        #expect(
            RemoteModelManager.retryDelay(
                from: "Wed, 19 Aug 2026 00:00:05 GMT",
                now: now
            ) == 5
        )
    }
}
