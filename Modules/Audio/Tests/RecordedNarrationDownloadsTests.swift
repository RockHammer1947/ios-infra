import CryptoKit
import Foundation
import Testing
@testable import Audio

@Suite("Recorded narration downloads")
@MainActor
struct RecordedNarrationDownloadsTests {
    @Test("Relaunch waits for current entitlement and skips old paid work for an accessible trial request")
    func currentAccessAtRelaunch() async throws {
        let f = try Fixture(distinctCues: true)
        defer { f.clean() }
        let oldDriver = NarrationTestTransferDriver()
        let old = try f.downloads(oldDriver)
        try await old.request(locale: "de-DE", chapters: [42], accessible: [42], maximumAdditionalBytes: 8)
        try await wait { oldDriver.started.count == 1 }
        let driver = NarrationTestTransferDriver()
        driver.live = oldDriver.live
        let downloads = try f.downloads(driver, requiresCurrentAccess: true)
        await downloads.restore()
        #expect(driver.suspended)
        #expect(!downloads.restored)
        downloads.updateCurrentAccess([7])
        try await wait { downloads.restored }
        #expect(driver.live.isEmpty)
        #expect(driver.started.isEmpty)
        #expect(downloads.hasPendingFiles(locale: "de-DE", chapter: 42, mode: .original))
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: 11)
        try await wait { driver.started.count == 1 }
        #expect(driver.started[0].remoteURL.path.contains("ch07"))
        try downloads.pause()
    }

    @Test("Access removal cancels a paid transfer and stale consent cannot restart it")
    func currentAccessRevocation() async throws {
        let f = try Fixture(distinctCues: true)
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver, requiresCurrentAccess: true)
        downloads.updateCurrentAccess([7, 42])
        try await downloads.request(locale: "de-DE", chapters: [42], accessible: [7, 42], maximumAdditionalBytes: 8)
        try await wait { driver.started.count == 1 }
        downloads.updateCurrentAccess([7])
        #expect(driver.suspended)
        try await wait { driver.live.isEmpty && !driver.suspended }
        await #expect(throws: NarrationAssetError.chapterNotAccessible) {
            try await downloads.request(locale: "de-DE", chapters: [42], accessible: [7, 42], maximumAdditionalBytes: 8)
        }
        #expect(driver.started.count == 1)
        downloads.updateCurrentAccess([7, 42])
        try await wait { driver.started.count == 2 }
        #expect(driver.started[0].remoteURL == driver.started[1].remoteURL)
        try downloads.pause()
    }

    @Test("A request cannot download more additional bytes than its displayed consent")
    func consentByteLimit() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        for limit: Int64 in [-1, 10] {
            await #expect(throws: NarrationDownloadFailure.consentChanged) {
                try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7],
                    maximumAdditionalBytes: limit)
            }
            #expect(driver.started.isEmpty)
            #expect(downloads.status(locale: "de-DE").totalBytes == 0)
            #expect(!FileManager.default.fileExists(atPath: f.root.appendingPathComponent("narration-downloads-v1.json").path))
        }
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7],
            maximumAdditionalBytes: 11)
        try await wait { driver.started.count == 1 }
        try downloads.pause()
    }

    @Test("A cancelled planning request cannot persist or start a download")
    func cancelledBeforeAdmission() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        let request = Task { @MainActor in
            try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7],
                maximumAdditionalBytes: 11)
        }
        request.cancel()
        await #expect(throws: CancellationError.self) { try await request.value }
        #expect(driver.started.isEmpty)
        #expect(downloads.status(locale: "de-DE").totalBytes == 0)
    }

    @Test("Re-preparing removed or corrupt cached files resets all pending progress before resume",
          arguments: [false, true])
    func cacheLossReconcilesProgress(corrupt: Bool) async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7],
            maximumAdditionalBytes: 11)
        try await wait { driver.started.count == 1 }
        try f.complete(driver, bytes: Data("narration".utf8), status: 200)
        try await wait { driver.started.count == 2 }
        try f.complete(driver, bytes: Data("{}".utf8), status: 200)
        try await wait { downloads.phase == .ready }
        #expect(downloads.downloadedBytes == 11)
        try downloads.pause()

        for file in [f.manifest.assets[0].audio, f.manifest.assets[0].timeline] {
            if corrupt {
                let url = try #require(await downloads.cache.readyURL(for: file, baseURL: f.manifest.baseURL))
                try Data(repeating: 0, count: Int(file.bytes)).write(to: url)
            } else {
                try await downloads.cache.remove(file)
            }
        }
        let plan = try await downloads.plan(locale: "de-DE", chapters: [7], accessible: [7])
        #expect(plan.additionalBytes == 11)
        #expect(downloads.downloadedBytes == 0, "Inspecting missing files must clear their stale verified-byte counts")
        #expect(downloads.status(locale: "de-DE").phase == .notRequested)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7],
            maximumAdditionalBytes: plan.additionalBytes)
        #expect(downloads.phase == .paused)
        #expect(downloads.totalBytes == 11)
        #expect(downloads.pendingFileCount == 2)
        #expect(downloads.downloadedBytes == 0)
        #expect(downloads.status(locale: "de-DE").downloadedBytes == 0)
        #expect(downloads.status(locale: "de-DE").progress == 0)
        #expect(driver.started.count == 2, "Re-planning a paused queue must not start a transfer")

        try downloads.resume()
        try await wait { driver.started.count == 3 }
        try f.complete(driver, bytes: Data("narr".utf8))
        try await wait { driver.started.count == 4 }
        #expect(downloads.downloadedBytes == 4)
        try downloads.pause()
        let remaining = try await downloads.plan(locale: "de-DE", chapters: [7], accessible: [7])
        #expect(remaining.additionalBytes == 7)
        #expect(downloads.downloadedBytes == 4, "Verified partial chunks must survive progress reconciliation")
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7],
            maximumAdditionalBytes: remaining.additionalBytes)
        #expect(downloads.downloadedBytes == 4)
        #expect(driver.started.count == 4)
        try downloads.resume()
        try f.complete(driver, bytes: Data("ation".utf8))
        try await wait { driver.started.count == 5 }
        #expect(downloads.downloadedBytes == 9)
        try f.complete(driver, bytes: Data("{}".utf8), status: 200)
        try await wait { downloads.phase == .ready }
        #expect(downloads.downloadedBytes == 11)
        #expect(downloads.status(locale: "de-DE").progress == 1)
    }

    @Test("A cache-only inspection revokes stale readiness without admitting a repair download")
    func cacheLossRevokesReadiness() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7],
            maximumAdditionalBytes: 11)
        try await wait { driver.started.count == 1 }
        try f.complete(driver, bytes: Data("narration".utf8), status: 200)
        try await wait { driver.started.count == 2 }
        try f.complete(driver, bytes: Data("{}".utf8), status: 200)
        try await wait { downloads.phase == .ready }
        try await downloads.cache.remove(f.manifest.assets[0].timeline)

        let plan = try await downloads.plan(locale: "de-DE", chapters: [7], accessible: [7])
        #expect(plan.additionalBytes == 2)
        #expect(downloads.downloadedBytes == 9)
        #expect(downloads.phase == .notRequested)
        #expect(downloads.status(locale: "de-DE").phase == .notRequested)
        #expect(downloads.pendingFileCount == 0)
        #expect(driver.started.count == 2)
        let journalURL = f.root.appendingPathComponent("narration-downloads-v1.json")
        let journal = try JSONDecoder().decode(RecordedNarrationDownloads.Journal.self, from: Data(contentsOf: journalURL))
        #expect(journal.pending.isEmpty, "An inspection must not persist an accepted repair request")
    }

    @Test("Shared cache loss updates progress for all six editions without multiplying bytes")
    func sharedCacheLossProgress() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let locales = ["de-DE", "fr-FR", "es-ES", "it-IT", "pt-PT", "pt-BR"]
        let catalog = locales.map { locale in
            RecordedNarrationManifest(schemaVersion: 1, contentVersion: "v1", locale: locale,
                voiceID: "test", voiceName: "Narrator", baseURL: f.manifest.baseURL, assets: f.manifest.assets)
        }
        let driver = NarrationTestTransferDriver()
        let downloads = try RecordedNarrationDownloads(catalog: catalog, root: f.root, driver: driver,
            availableCapacity: { 1_000_000_000 }, retryDelay: { _ in })
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: 11)
        try await wait { driver.started.count == 1 }
        try f.complete(driver, bytes: Data("narration".utf8), status: 200)
        try await wait { driver.started.count == 2 }
        try f.complete(driver, bytes: Data("{}".utf8), status: 200)
        try await wait { downloads.phase == .ready }
        for locale in locales.dropFirst() {
            try await downloads.request(locale: locale, chapters: [7], accessible: [7], maximumAdditionalBytes: 0)
        }
        try await wait { !downloads.pumping }
        try downloads.pause()
        try await downloads.cache.remove(f.manifest.assets[0].timeline)
        let plan = try await downloads.plan(locale: "fr-FR", chapters: [7], accessible: [7])
        #expect(plan.additionalBytes == 2)
        for locale in locales {
            #expect(downloads.status(locale: locale).downloadedBytes == 9)
            #expect(downloads.status(locale: locale).phase == .notRequested)
        }
        try await downloads.request(locale: "fr-FR", chapters: [7], accessible: [7], maximumAdditionalBytes: 2)
        #expect(downloads.downloadedBytes == 9)
        #expect(downloads.totalBytes == 11)
        for locale in locales {
            #expect(downloads.status(locale: locale).phase == .paused)
            #expect(downloads.status(locale: locale).pendingFiles == 1)
        }
        #expect(driver.started.count == 2)
        try downloads.resume()
        try await wait { driver.started.count == 3 }
        try f.complete(driver, bytes: Data("{}".utf8), status: 200)
        try await wait { downloads.phase == .ready }
        for locale in locales {
            #expect(downloads.status(locale: locale).downloadedBytes == 11)
            #expect(downloads.status(locale: locale).progress == 1)
        }
    }

    @Test("Planning never starts a download and chapter access is enforced")
    func consentAndAccess() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        await downloads.restore()
        #expect(driver.started.isEmpty)
        let plan = try await downloads.plan(locale: "de-DE", chapters: [7], accessible: [7])
        #expect(plan.additionalBytes == 11)
        #expect(driver.started.isEmpty)
        await #expect(throws: NarrationAssetError.chapterNotAccessible) {
            try await downloads.request(locale: "de-DE", chapters: [42], accessible: [7], maximumAdditionalBytes: Int64.max)
        }
        #expect(driver.started.isEmpty)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 1 }
        #expect(driver.cellularAtStart == [false])
        try downloads.pause()
    }

    @Test("Paused state and verified chunks survive process recreation")
    func durablePauseAndResume() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let firstDriver = NarrationTestTransferDriver()
        let first = try f.downloads(firstDriver)
        try await first.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { firstDriver.started.count == 1 }
        try f.complete(firstDriver, bytes: Data("narr".utf8))
        try await wait { firstDriver.started.count == 2 }
        try first.pause()
        #expect(first.phase == .paused)
        #expect(firstDriver.suspended)

        let restartedDriver = NarrationTestTransferDriver()
        let restarted = try f.downloads(restartedDriver)
        await restarted.restore()
        #expect(restarted.phase == .paused)
        #expect(restartedDriver.started.isEmpty)
        try restarted.resume()
        try await wait { restartedDriver.started.count == 1 }
        #expect(restartedDriver.started[0].offset == 4)
        try f.complete(restartedDriver, bytes: Data("ation".utf8))
        try await wait { restartedDriver.started.count == 2 }
        try f.complete(restartedDriver, bytes: Data("{}".utf8))
        try await wait { restarted.phase == .ready }
        #expect(try await restarted.readyReading(locale: "de-DE", chapter: 7, mode: .original) != nil)
    }

    @Test("Restoration replaces a background request whose cellular policy does not match saved consent",
          arguments: [true, false, nil] as [Bool?])
    func restoresOnlyMatchingNetworkConsent(stalePolicy: Bool?) async throws {
        let f = try Fixture()
        defer { f.clean() }
        let policy = stalePolicy == false
        let firstDriver = NarrationTestTransferDriver()
        let first = try f.downloads(firstDriver)
        try await first.request(locale: "de-DE", chapters: [7], accessible: [7],
            allowsCellularAccess: policy, maximumAdditionalBytes: 11)
        try await wait { firstDriver.started.count == 1 }
        try f.complete(firstDriver, bytes: Data("narr".utf8))
        try await wait { firstDriver.started.count == 2 }
        var stale = firstDriver.started[1]
        stale.cellularAccess = stalePolicy
        let driver = NarrationTestTransferDriver()
        driver.live = [.init(descriptor: stale, bytesReceived: 3, taskIdentifier: 41)]
        let restarted = try f.downloads(driver)
        await restarted.restore()
        #expect(!driver.live.contains { $0.taskIdentifier == 41 })
        try await wait { driver.started.count == 1 }
        #expect(driver.cellularAtStart == [policy])
        #expect(driver.started[0].cellularAccess == policy)
        #expect(driver.started[0].offset == 4, "Replace only the request, not the verified prefix")
        try restarted.pause()
    }

    @Test("An early completion from a task with stale cellular policy cannot fail a Wi-Fi-only relaunch")
    func rejectsEarlyCompletionWithStaleNetworkConsent() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let firstDriver = NarrationTestTransferDriver()
        let first = try f.downloads(firstDriver)
        try await first.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: 11)
        try await wait { firstDriver.started.count == 1 }
        var stale = firstDriver.started[0]
        stale.cellularAccess = true
        let driver = NarrationTestTransferDriver()
        let restarted = try f.downloads(driver)
        let lateFile = f.root.appendingPathComponent("stale-cellular-response")
        try Data().write(to: lateFile)
        driver.eventHandler?(.completed(descriptor: stale, response: .init(statusCode: 404,
            contentRange: nil, etag: nil, retryAfter: nil), fileURL: lateFile))
        try await wait { !FileManager.default.fileExists(atPath: lateFile.path) }
        #expect(restarted.failure == nil)
        await restarted.restore()
        try await wait { driver.started.count == 1 }
        #expect(driver.cellularAtStart == [false])
        try restarted.pause()
    }

    @Test("Restoration adopts a live request with matching consent without downloading it twice",
          arguments: [false, true])
    func keepsMatchingNetworkConsent(policy: Bool) async throws {
        let f = try Fixture()
        defer { f.clean() }
        let firstDriver = NarrationTestTransferDriver()
        let first = try f.downloads(firstDriver)
        try await first.request(locale: "de-DE", chapters: [7], accessible: [7],
            allowsCellularAccess: policy, maximumAdditionalBytes: 11)
        try await wait { firstDriver.started.count == 1 }
        let driver = NarrationTestTransferDriver()
        let active = firstDriver.started[0]
        driver.live = [.init(descriptor: active, bytesReceived: 3, taskIdentifier: 41)]
        let restarted = try f.downloads(driver)
        await restarted.restore()
        #expect(restarted.active == active)
        #expect(restarted.phase == .downloading)
        #expect(restarted.downloadedBytes == 3)
        #expect(driver.live.map(\.taskIdentifier) == [41])
        #expect(driver.started.isEmpty)
        try restarted.pause()
    }

    @Test("Full unlock reuses trial files and downloads only missing bytes")
    func upgradeReusesTrial() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: 11)
        try await wait { driver.started.count == 1 }
        try f.complete(driver, bytes: Data("narr".utf8))
        try await wait { driver.started.count == 2 }
        try f.complete(driver, bytes: Data("ation".utf8))
        try await wait { driver.started.count == 3 }
        try f.complete(driver, bytes: Data("{}".utf8))
        try await wait { downloads.phase == .ready }
        let plan = try await downloads.plan(locale: "de-DE", chapters: [7, 42], accessible: Set(1...81))
        #expect(plan.additionalBytes == 6)
        try await downloads.request(locale: "de-DE", chapters: [7, 42], accessible: Set(1...81),
            maximumAdditionalBytes: plan.additionalBytes)
        try await wait { driver.started.count == 4 }
        #expect(!downloads.hasPendingFiles(locale: "de-DE", chapter: 7, mode: .original))
        #expect(downloads.hasPendingFiles(locale: "de-DE", chapter: 42, mode: .original))
        #expect(driver.started[3].objectSize == 6)
        try f.complete(driver, bytes: Data("Laozi!".utf8))
        try await wait { downloads.phase == .ready }
        #expect(driver.started.count == 4)
        #expect(!downloads.hasPendingFiles(locale: "de-DE", chapter: 42, mode: .original))
    }

    @Test("A late cancelled request cannot fail its cellular-authorized replacement")
    func lateCancellation() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 1 }
        let old = driver.started[0]
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], allowsCellularAccess: true, maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 2 }
        #expect(driver.cellularAtStart == [false, true])
        #expect(driver.started[1] != old)
        driver.eventHandler?(.failed(descriptor: old, failure: .init(errorCode: NSURLErrorCancelled, isConnectivityFailure: false)))
        #expect(downloads.phase == .downloading)
        try downloads.pause()
    }

    @Test("A late HTTP completion from a replaced task cannot fail the new task")
    func lateCompletion() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 1 }
        let old = driver.started[0]
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], allowsCellularAccess: true, maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 2 }
        let lateFile = f.root.appendingPathComponent("late-response")
        try Data().write(to: lateFile)
        driver.eventHandler?(.completed(descriptor: old, response: .init(statusCode: 404,
            contentRange: nil, etag: nil, retryAfter: nil), fileURL: lateFile))
        try await Task.sleep(for: .milliseconds(10))
        #expect(downloads.phase == .downloading)
        #expect(downloads.failure == nil)
        #expect(!FileManager.default.fileExists(atPath: lateFile.path))
        try downloads.pause()
    }

    @Test("Progress is scoped to its edition while another language prepares")
    func editionProgress() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let french = RecordedNarrationManifest(schemaVersion: 1, contentVersion: "v1", locale: "fr-FR",
            voiceID: "test", voiceName: "Narrator", baseURL: f.manifest.baseURL, assets: f.manifest.assets)
        let driver = NarrationTestTransferDriver()
        let downloads = try RecordedNarrationDownloads(catalog: [f.manifest, french], root: f.root, driver: driver,
            availableCapacity: { 1_000_000_000 }, retryDelay: { _ in })
        #expect(downloads.status(locale: "fr-FR").phase == .notRequested)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 1 }
        try f.complete(driver, bytes: Data("narration".utf8), status: 200)
        try await wait { driver.started.count == 2 }
        try f.complete(driver, bytes: Data("{}".utf8), status: 200)
        try await wait { downloads.phase == .ready }
        try await downloads.request(locale: "fr-FR", chapters: [42], accessible: [42], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 3 }
        #expect(downloads.status(locale: "de-DE").phase == .ready)
        #expect(downloads.status(locale: "de-DE").progress == 1)
        #expect(downloads.status(locale: "fr-FR").pendingFiles == 1)
        #expect(downloads.status(locale: "fr-FR").totalBytes == 8)
        #expect(downloads.status(locale: "fr-FR").downloadedBytes == 2)
        try downloads.pause()
    }

    @Test("Storage failure starts no network request and can recover after space is available")
    func insufficientStorage() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let capacity = NarrationTestCapacity()
        let downloads = try f.downloads(driver, capacity: { capacity.value })
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { downloads.phase == .failed }
        #expect(downloads.failure == .storage)
        #expect(driver.started.isEmpty)
        capacity.value = 1_000_000_000
        try downloads.retry()
        try await wait { driver.started.count == 1 }
        try downloads.pause()
    }

    @Test("Background completion waits for verification, not merely the network callback")
    func backgroundCompletion() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 1 }
        var completed = false
        downloads.registerBackgroundCompletion(identifier: downloads.backgroundSessionIdentifier) { completed = true }
        try f.complete(driver, bytes: Data("narr".utf8))
        driver.eventHandler?(.finishedBackgroundEvents)
        #expect(!completed)
        try await wait { completed }
        #expect(downloads.downloadedBytes >= 4)
        try downloads.pause()
    }

    @Test("A lost connection removes unverified network bytes from progress before retry")
    func networkFailureProgress() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let gate = NarrationRetryGate()
        defer { gate.release() }
        let downloads = try RecordedNarrationDownloads(catalog: [f.manifest], root: f.root, driver: driver,
            availableCapacity: { 1_000_000_000 }, retryDelay: { _ in await gate.wait() })
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 1 }
        try f.complete(driver, bytes: Data("narr".utf8))
        try await wait { driver.started.count == 2 }
        let descriptor = driver.started[1]
        driver.eventHandler?(.progress(descriptor: descriptor, bytesReceived: 3))
        #expect(downloads.downloadedBytes == 7)
        driver.live.removeAll { $0.descriptor == descriptor }
        driver.eventHandler?(.failed(descriptor: descriptor,
            failure: .init(errorCode: NSURLErrorNetworkConnectionLost, isConnectivityFailure: true)))
        try await wait { gate.waiting }
        #expect(downloads.downloadedBytes == 4)
        #expect(downloads.status(locale: "de-DE").downloadedBytes == 4)
        #expect(try await downloads.readyReading(locale: "de-DE", chapter: 7, mode: .original) == nil)
        try downloads.pause()
    }

    @Test("A rejected chunk hash removes transient bytes before integrity retry")
    func integrityFailureProgress() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let gate = NarrationRetryGate()
        defer { gate.release() }
        let downloads = try RecordedNarrationDownloads(catalog: [f.manifest], root: f.root, driver: driver,
            availableCapacity: { 1_000_000_000 }, retryDelay: { _ in await gate.wait() })
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 1 }
        try f.complete(driver, bytes: Data("narr".utf8))
        try await wait { driver.started.count == 2 }
        driver.eventHandler?(.progress(descriptor: driver.started[1], bytesReceived: 3))
        #expect(downloads.downloadedBytes == 7)
        try f.complete(driver, bytes: Data("wrong".utf8))
        try await wait { gate.waiting && downloads.processing.isEmpty && !downloads.pumping }
        #expect(downloads.downloadedBytes == 4)
        #expect(downloads.status(locale: "de-DE").downloadedBytes == 4)
        #expect(try await downloads.readyReading(locale: "de-DE", chapter: 7, mode: .original) == nil)
        try downloads.pause()
    }

    @Test("A system-reassembled range keeps the verified prefix only when its metadata and bytes match",
          arguments: ["valid", "suffix-only", "wrong-body", "wrong-end", "wrong-total", "changed-etag", "weak-etag"])
    func systemReassembledRange(caseID: String) async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: 11)
        try await wait { driver.started.count == 1 }
        try f.complete(driver, bytes: Data("narr".utf8))
        try await wait { driver.started.count == 2 }
        let range = caseID == "wrong-end" ? "bytes 5-7/9" : caseID == "wrong-total" ? "bytes 5-8/10" : "bytes 5-8/9"
        let etag = caseID == "changed-etag" ? "\"v2\"" : caseID == "weak-etag" ? "W/\"v1\"" : "\"v1\""
        let bytes = caseID == "suffix-only" ? "tion" : caseID == "wrong-body" ? "baton" : "ation"
        try f.complete(driver, bytes: Data(bytes.utf8), etag: etag, range: range)
        try await wait { driver.started.count == 3 }
        switch caseID {
        case "valid":
            #expect(driver.started[2].remoteURL.lastPathComponent == "cues.json")
            #expect(downloads.downloadedBytes == 9)
            guard driver.started[2].remoteURL.lastPathComponent == "cues.json" else { return }
            try f.complete(driver, bytes: Data("{}".utf8), status: 200)
            try await wait { downloads.phase == .ready }
            #expect(try await downloads.readyReading(locale: "de-DE", chapter: 7, mode: .original) != nil)
        case "suffix-only", "wrong-body":
            #expect(driver.started[2].offset == 4)
            #expect(downloads.downloadedBytes == 4)
        default:
            #expect(driver.started[2].offset == 0)
            #expect(downloads.downloadedBytes == 0)
        }
        try downloads.pause()
    }

    @Test("A temporary server error respects retry backoff")
    func retryBackoff() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let gate = NarrationRetryGate()
        let downloads = try RecordedNarrationDownloads(catalog: [f.manifest], root: f.root, driver: driver,
            availableCapacity: { 1_000_000_000 }, retryDelay: { _ in await gate.wait() })
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 1 }
        try f.complete(driver, bytes: Data(), status: 503)
        try await wait { gate.waiting }
        try await wait { downloads.processing.isEmpty && !downloads.pumping }
        #expect(driver.started.count == 1)
        gate.release()
        try await wait { driver.started.count == 2 }
        try downloads.pause()
    }

    @Test("An ETag change discards the previous object's verified chunks")
    func changedObject() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 1 }
        try f.complete(driver, bytes: Data("narr".utf8), etag: "\"v1\"")
        try await wait { driver.started.count == 2 }
        try f.complete(driver, bytes: Data("ation".utf8), etag: "\"v2\"")
        try await wait { driver.started.count == 3 }
        #expect(driver.started[2].offset == 0)
        #expect(downloads.downloadedBytes == 0)
        try downloads.pause()
    }

    @Test("A full HTTP 200 fallback is verified before any file is published")
    func fullObjectFallback() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 1 }
        try f.complete(driver, bytes: Data("narration".utf8), status: 200)
        try await wait { driver.started.count == 2 }
        #expect(driver.started[1].objectSize == 2)
        try f.complete(driver, bytes: Data("{}".utf8), status: 200)
        try await wait { downloads.phase == .ready }
        #expect(try await downloads.readyReading(locale: "de-DE", chapter: 7, mode: .original) != nil)
    }

    @Test("Deleting one edition cannot remove assets still retained by another edition")
    func sharedAssetOwnership() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let french = RecordedNarrationManifest(schemaVersion: 1, contentVersion: "v1", locale: "fr-FR",
            voiceID: "test", voiceName: "Narrator", baseURL: f.manifest.baseURL, assets: f.manifest.assets)
        let driver = NarrationTestTransferDriver()
        let downloads = try RecordedNarrationDownloads(catalog: [f.manifest, french], root: f.root, driver: driver,
            availableCapacity: { 1_000_000_000 }, retryDelay: { _ in })
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 1 }
        try f.complete(driver, bytes: Data("narration".utf8), status: 200)
        try await wait { driver.started.count == 2 }
        try f.complete(driver, bytes: Data("{}".utf8))
        try await wait { downloads.phase == .ready }
        try await downloads.request(locale: "fr-FR", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await downloads.remove(locale: "de-DE")
        #expect(try await downloads.readyReading(locale: "fr-FR", chapter: 7, mode: .original) != nil)
        try await downloads.remove(locale: "fr-FR")
        #expect(try await downloads.readyReading(locale: "fr-FR", chapter: 7, mode: .original) == nil)
    }

    @Test("Corrupt chunks stop after bounded retries and never become playable")
    func boundedIntegrityRetry() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        for attempt in 1...3 {
            try await wait { driver.started.count == attempt }
            try f.complete(driver, bytes: Data("nope".utf8))
        }
        try await wait { downloads.phase == .failed }
        #expect(downloads.failure == .integrity)
        #expect(driver.started.count == 3)
        #expect(try await downloads.readyReading(locale: "de-DE", chapter: 7, mode: .original) == nil)
    }

    @Test("Missing server assets are not presented as a purchase or region problem")
    func terminalHTTPStatus() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 1 }
        driver.eventHandler?(.progress(descriptor: driver.started[0], bytesReceived: 3))
        #expect(downloads.downloadedBytes == 3)
        try f.complete(driver, bytes: Data("missing".utf8), status: 404)
        try await wait { downloads.phase == .failed }
        #expect(downloads.failure == .server(404))
        #expect(downloads.downloadedBytes == 0)
        #expect(driver.started.count == 1)
    }

    @Test("Consent quotes only the remaining verified download bytes after restart")
    func remainingBytes() async throws {
        let f = try Fixture()
        defer { f.clean() }
        let driver = NarrationTestTransferDriver()
        let downloads = try f.downloads(driver)
        try await downloads.request(locale: "de-DE", chapters: [7], accessible: [7], maximumAdditionalBytes: Int64.max)
        try await wait { driver.started.count == 1 }
        try f.complete(driver, bytes: Data("narr".utf8))
        try await wait { driver.started.count == 2 }
        try downloads.pause()
        let restored = try f.downloads(NarrationTestTransferDriver())
        let plan = try await restored.plan(locale: "de-DE", chapters: [7], accessible: [7])
        #expect(plan.additionalBytes == 7)
        #expect(plan.totalBytes == 11)
    }

    @Test("Legacy and attempt-scoped task descriptions round-trip without changing Range requests")
    func descriptorCompatibility() throws {
        let f = try Fixture()
        defer { f.clean() }
        let file = f.manifest.assets[0].audio
        let manifest = try file.transferManifest(baseURL: f.manifest.baseURL)
        var descriptor = try RemoteModelTransferDescriptor(manifest: manifest, fileIndex: 0, chunkIndex: 0)
        #expect(descriptor.requestID == nil)
        #expect(descriptor.cellularAccess == nil)
        #expect(RemoteModelTransferDescriptor(taskDescription: descriptor.taskDescription) == descriptor)
        descriptor.requestID = UUID()
        descriptor.cellularAccess = false
        #expect(RemoteModelTransferDescriptor(taskDescription: descriptor.taskDescription) == descriptor)
        #expect(descriptor.request(allowsCellularAccess: false).value(forHTTPHeaderField: "Range") == "bytes=0-3")
    }

    func wait(_ condition: @MainActor () -> Bool) async throws {
        for _ in 0..<1000 {
            if condition() { return }
            try await Task.sleep(for: .milliseconds(2))
        }
        throw CocoaError(.coderValueNotFound)
    }

    @MainActor
    private struct Fixture {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        let manifest: RecordedNarrationManifest
        init(distinctCues: Bool = false) throws {
            func sha(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
            let audio = Data("narration".utf8)
            let cues = Data("{}".utf8)
            let secondCues = distinctCues ? Data("[]".utf8) : cues
            let second = Data("Laozi!".utf8)
            let audioFile = NarrationAssetFile(path: "ch07/audio.m4a", bytes: 9, sha256: sha(audio), chunks: [
                .init(offset: 0, size: 4, sha256: sha(Data(audio.prefix(4)))),
                .init(offset: 4, size: 5, sha256: sha(Data(audio.suffix(5)))),
            ])
            manifest = RecordedNarrationManifest(schemaVersion: 1, contentVersion: "test-v1", locale: "de-DE",
                voiceID: "test", voiceName: "Narrator", baseURL: URL(string: "https://example.com/narration/")!,
                assets: [
                    .init(chapter: 7, mode: .original, duration: 5, scriptSHA256: sha(audio), audio: audioFile,
                          timeline: .init(path: "ch07/cues.json", bytes: 2, sha256: sha(cues))),
                    .init(chapter: 42, mode: .original, duration: 5, scriptSHA256: sha(second),
                          audio: .init(path: "ch42/audio.m4a", bytes: 6, sha256: sha(second)),
                          timeline: .init(path: "ch42/cues.json", bytes: 2, sha256: sha(secondCues))),
                ])
        }
        func downloads(_ driver: NarrationTestTransferDriver, requiresCurrentAccess: Bool = false,
                       capacity: @escaping @MainActor () -> Int64? = { 1_000_000_000 }) throws -> RecordedNarrationDownloads {
            try RecordedNarrationDownloads(catalog: [manifest], root: root, driver: driver,
                requiresCurrentAccess: requiresCurrentAccess, availableCapacity: capacity, retryDelay: { _ in })
        }
        func complete(_ driver: NarrationTestTransferDriver, bytes: Data, etag: String = "\"v1\"", status: Int = 206,
                      range: String? = nil) throws {
            let descriptor = try #require(driver.started.last)
            let file = root.appendingPathComponent("incoming-\(UUID().uuidString)")
            try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
            try bytes.write(to: file)
            driver.live = driver.live.filter { $0.descriptor != descriptor }
            driver.eventHandler?(.completed(descriptor: descriptor, response: .init(statusCode: status,
                contentRange: range ?? "bytes \(descriptor.offset)-\(descriptor.offset + descriptor.size - 1)/\(descriptor.objectSize)",
                etag: etag, retryAfter: nil), fileURL: file))
        }
        func clean() { try? FileManager.default.removeItem(at: root) }
    }
}

@MainActor
private final class NarrationRetryGate {
    var waiting = false
    private var continuation: CheckedContinuation<Void, Never>?
    func wait() async {
        waiting = true
        await withCheckedContinuation { continuation = $0 }
    }
    func release() { continuation?.resume(); continuation = nil; waiting = false }
}

@MainActor
private final class NarrationTestCapacity { var value: Int64 = 0 }

@MainActor
private final class NarrationTestTransferDriver: SuspendableRemoteModelTransferDriving {
    var eventHandler: (@MainActor (RemoteModelTransferEvent) -> Void)?
    var allowsCellularAccess = false
    var suspended = false
    var started: [RemoteModelTransferDescriptor] = []
    var cellularAtStart: [Bool] = []
    var live: [RemoteModelRestoredTransfer] = []
    func setSuspended(_ value: Bool) { suspended = value }
    func restoredTransfers() async -> [RemoteModelRestoredTransfer] { live }
    func start(_ descriptor: RemoteModelTransferDescriptor) {
        started.append(descriptor)
        cellularAtStart.append(allowsCellularAccess)
        live.append(.init(descriptor: descriptor, bytesReceived: 0, taskIdentifier: started.count))
    }
    func cancel(taskIdentifier: Int) { live = live.filter { $0.taskIdentifier != taskIdentifier } }
    func cancelWaitingWiFiOnlyTask(for descriptor: RemoteModelTransferDescriptor) async -> Bool {
        guard let transfer = live.first(where: { $0.descriptor == descriptor }),
              !(descriptor.cellularAccess ?? allowsCellularAccess) else { return false }
        cancel(taskIdentifier: transfer.taskIdentifier)
        return true
    }
}
