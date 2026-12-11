import CryptoKit
import Foundation

extension RecordedNarrationDownloads {
    func registeredFile(for descriptor: RemoteModelTransferDescriptor) -> RegisteredFile? {
        guard descriptor.release.hasPrefix("asset-") else { return nil }
        let hash = String(descriptor.release.dropFirst(6))
        // The journal, not the OS task description, authorizes cellular use.
        // Apply this to both restored tasks and completions that arrive before restore.
        guard let pending = journal.pending.first(where: { $0.hash == hash }),
              descriptor.cellularAccess == pending.cellular, !removing.contains(hash), canTransfer(hash: hash),
              let registered = files[hash],
              let manifest = try? registered.file.transferManifest(baseURL: registered.baseURL),
              var expected = try? RemoteModelTransferDescriptor(manifest: manifest, fileIndex: 0, chunkIndex: descriptor.chunkIndex)
        else { return nil }
        expected.requestID = descriptor.requestID
        expected.cellularAccess = pending.cellular
        return expected == descriptor ? registered : nil
    }

    func pump() {
        if pumping { needsPump = true; return }
        guard !restoring, !cancellingTransfer, active == nil, processing.isEmpty, failure == nil else { return }
        guard !requiresCurrentAccess || currentAccess != nil else { return }
        guard !journal.paused else { setPhase(.paused); return }
        pumping = true
        Task { @MainActor [weak self] in
            guard let self else { return }
            defer {
                self.pumping = false
                if self.needsPump { self.needsPump = false; self.pump() }
            }
            if !self.restored { await self.restore() }
            guard self.restored, !self.cancellingTransfer, self.active == nil,
                  self.processing.isEmpty, self.failure == nil else { return }
            do {
                while let pending = self.firstAccessiblePending {
                    guard !self.journal.paused else { self.setPhase(.paused); return }
                    guard self.retryTokens[pending.hash] == nil else { self.setPhase(.waitingForNetwork); return }
                    guard let registered = self.files[pending.hash] else { throw NarrationDownloadFailure.manifest }
                    let file = registered.file
                    let store = try await self.cache.store(for: file, baseURL: registered.baseURL)
                    if try await self.cache.readyURL(for: file, baseURL: registered.baseURL) != nil {
                        try self.completeFile(hash: pending.hash, bytes: file.bytes)
                        continue
                    }
                    let scan = try await store.scan()
                    self.verified[pending.hash] = scan.verifiedBytes
                    let manifest = try file.transferManifest(baseURL: registered.baseURL)
                    let missing = manifest.files[0].chunks.indices.first {
                        !scan.completedChunks.contains(RemoteModelChunkID(fileName: "asset", index: $0))
                    }
                    guard let index = missing else {
                        self.setPhase(.verifying)
                        guard try await store.installIfComplete() != nil,
                              try await self.cache.readyURL(for: file, baseURL: registered.baseURL) != nil
                        else { throw NarrationDownloadFailure.integrity }
                        try self.completeFile(hash: pending.hash, bytes: file.bytes)
                        continue
                    }
                    let remaining = self.journal.pending.filter { self.canTransfer(hash: $0.hash) }.reduce(Int64(0)) { sum, entry in
                        sum + max(0, (self.files[entry.hash]?.file.bytes ?? 0) - (self.verified[entry.hash] ?? 0))
                    }
                    let assembly = file.bytes.addingReportingOverflow(52_428_800)
                    let required = remaining.addingReportingOverflow(assembly.partialValue)
                    guard !assembly.overflow, !required.overflow, let available = self.availableCapacity(), available >= required.partialValue
                    else { throw NarrationDownloadFailure.storage }
                    // Actor calls above can interleave a pause, deletion or a
                    // newly prioritized reading. Recheck before any network work.
                    guard !self.journal.paused else { self.setPhase(.paused); return }
                    guard self.processing.isEmpty, !self.cancellingTransfer else { return }
                    guard let current = self.firstAccessiblePending, current.hash == pending.hash else { continue }
                    var descriptor = try RemoteModelTransferDescriptor(manifest: manifest, fileIndex: 0, chunkIndex: index)
                    descriptor.requestID = UUID()
                    descriptor.cellularAccess = current.cellular
                    self.driver.allowsCellularAccess = current.cellular
                    self.active = descriptor
                    self.activeIsForeground = self.isPlaybackPriority(current.hash)
                    self.activeReceived = 0
                    self.refreshProgress()
                    self.setPhase(.downloading)
                    if self.activeIsForeground { self.driver.startForeground(descriptor) }
                    else { self.driver.start(descriptor) }
                    return
                }
                self.refreshProgress()
                self.setPhase(self.totalBytes > 0 && self.downloadedBytes == self.totalBytes ? .ready : .notRequested)
            } catch let error as NarrationDownloadFailure {
                self.fail(error)
            } catch is RemoteModelStore.StoreError {
                self.fail(.integrity)
            } catch {
                self.fail(.storage)
            }
        }
    }

    func completeFile(hash: String, bytes: Int64) throws {
        var candidate = journal
        candidate.pending.removeAll { $0.hash == hash }
        try persist(candidate)
        journal = candidate
        verified[hash] = bytes
        integrityRetries[hash] = nil
        retryTokens[hash] = nil
        assetWasCompleted()
        refreshProgress()
    }

    func handle(_ event: RemoteModelTransferEvent) {
        switch event {
        case let .progress(descriptor, bytes):
            guard active == descriptor else { return }
            if bytes > descriptor.objectSize {
                active = nil
                activeReceived = 0
                fail(.integrity)
                Task { [weak self] in
                    guard let self else { return }
                    for task in await self.driver.restoredTransfers() where task.descriptor == descriptor {
                        self.driver.cancel(taskIdentifier: task.taskIdentifier)
                    }
                }
                return
            }
            activeReceived = min(descriptor.size, max(0, bytes))
            refreshProgress()
        case let .waitingForNetwork(descriptor):
            guard active == descriptor else { return }
            setPhase(journal.paused ? .paused : .waitingForNetwork)
        case let .failed(descriptor, error):
            guard active == descriptor else { return }
            active = nil
            activeReceived = 0
            retryTransfer(descriptor, failure: .network, minimumDelay: 0)
            if error.isConnectivityFailure, !journal.paused, failure == nil { setPhase(.waitingForNetwork) }
        case let .completed(descriptor, response, fileURL):
            // Replaced/cancelled URLSession tasks may still deliver their
            // temporary response. Only the live attempt may affect state.
            // Before restoration finishes, accept a journal-authorized task
            // that the OS completed while this process was not running.
            guard active == descriptor || (!restored && active == nil),
                  registeredFile(for: descriptor) != nil, processing[descriptor] == nil else {
                try? FileManager.default.removeItem(at: fileURL)
                return
            }
            if active == descriptor { active = nil; activeReceived = 0 }
            pendingDiskEvents += 1
            let task = Task { @MainActor [weak self] in
                guard let self else { try? FileManager.default.removeItem(at: fileURL); return }
                defer {
                    try? FileManager.default.removeItem(at: fileURL)
                    self.processing[descriptor] = nil
                    self.pendingDiskEvents -= 1
                    self.finishBackgroundEventsIfPossible()
                    self.pump()
                }
                await self.consume(descriptor, response: response, fileURL: fileURL)
            }
            processing[descriptor] = task
        case .finishedBackgroundEvents:
            finishedBackgroundEvents = true
            finishBackgroundEventsIfPossible()
        }
    }

    func consume(_ descriptor: RemoteModelTransferDescriptor, response: RemoteModelTransferResponse, fileURL: URL) async {
        guard let registered = registeredFile(for: descriptor) else { return }
        let hash = registered.file.sha256
        if response.statusCode == 403 || response.statusCode == 404 {
            fail(.server(response.statusCode)); return
        }
        if response.statusCode == 429 || (500...599).contains(response.statusCode) {
            let delay = min(60, max(0, Double(response.retryAfter ?? "") ?? 0))
            retryTransfer(descriptor, failure: .server(response.statusCode), minimumDelay: delay)
            return
        }
        do {
            let manifest = try registered.file.transferManifest(baseURL: registered.baseURL)
            let store = try await cache.store(for: registered.file, baseURL: registered.baseURL)
            let etag = try await store.recordedETag(for: "asset")
            let decision = try Self.backgroundChunkDecision(response, expectedETag: etag,
                chunk: manifest.files[0].chunks[descriptor.chunkIndex], objectSize: descriptor.objectSize)
            switch decision {
            case let .append(newETag):
                if etag == nil { try await store.recordETag(newETag, for: "asset") }
                try await store.commitChunk(fileName: "asset", index: descriptor.chunkIndex, from: fileURL)
            case let .reset(newETag):
                try await consumeFullObject(fileURL, file: manifest.files[0], store: store, etag: newETag)
            case .restart, .verifyLocal:
                try await store.resetFile("asset")
                verified[hash] = 0
                retryTransfer(descriptor, failure: .integrity, minimumDelay: 0)
                return
            }
            networkRetries["\(hash).\(descriptor.chunkIndex)"] = nil
            verified[hash] = try await store.scan().verifiedBytes
            refreshProgress()
            if journal.paused { setPhase(.paused) }
        } catch is RemoteModelHTTPPolicy.ValidationError {
            if let store = try? await cache.store(for: registered.file, baseURL: registered.baseURL) {
                try? await store.resetFile("asset")
            }
            verified[hash] = 0
            refreshProgress()
            retryTransfer(descriptor, failure: .integrity, minimumDelay: 0)
        } catch is RemoteModelStore.StoreError {
            retryTransfer(descriptor, failure: .integrity, minimumDelay: 0)
        } catch {
            fail(.storage)
        }
    }

    private static func backgroundChunkDecision(
        _ response: RemoteModelTransferResponse, expectedETag: String?,
        chunk: RemoteModelManifest.Chunk, objectSize: Int64
    ) throws -> RemoteModelHTTPDecision {
        func decision(localBytes: Int64) throws -> RemoteModelHTTPDecision {
            try RemoteModelHTTPPolicy.decision(statusCode: response.statusCode,
                contentRange: response.contentRange, etag: response.etag, expectedETag: expectedETag,
                localChunkBytes: localBytes, chunk: chunk, objectSize: objectSize)
        }

        do {
            return try decision(localBytes: 0)
        } catch let error as RemoteModelHTTPPolicy.ValidationError {
            // Background URLSession may recover a broken connection within
            // this task, assembling the complete file but exposing only the
            // last response's suffix range. Never append that response: the
            // caller still requires the entire chunk's exact size and SHA-256
            // in commitChunk. If the temporary file has only the suffix,
            // retry this chunk and keep the already-verified prefix.
            guard case let .rangeMismatch(start, end, actualStart, actualEnd) = error,
                  actualStart > start, actualStart <= end, actualEnd == end,
                  let tag = response.etag?.trimmingCharacters(in: .whitespacesAndNewlines),
                  tag.count >= 2, tag.first == "\"", tag.last == "\""
            else { throw error }
            return try decision(localBytes: actualStart - start)
        }
    }

    func retryTransfer(_ descriptor: RemoteModelTransferDescriptor, failure error: NarrationDownloadFailure, minimumDelay: Double) {
        guard registeredFile(for: descriptor) != nil else { return }
        // Failed response bytes are no longer an in-flight contribution.
        // Publish the durable count before waiting or exhausting retry limits.
        refreshProgress()
        let hash = String(descriptor.release.dropFirst(6))
        let count: Int
        if error == .integrity {
            count = (integrityRetries[hash] ?? 0) + 1
            integrityRetries[hash] = count
        } else {
            let key = "\(hash).\(descriptor.chunkIndex)"
            count = (networkRetries[key] ?? 0) + 1
            networkRetries[key] = count
        }
        guard count <= 2 else { fail(error); return }
        let retryToken = UUID()
        retryTokens[hash] = retryToken
        setPhase(journal.paused ? .paused : .waitingForNetwork)
        Task { @MainActor [weak self] in
            guard let self else { return }
            await self.retryDelay(max(minimumDelay, pow(2, Double(count - 1))))
            guard self.retryTokens[hash] == retryToken else { return }
            self.retryTokens[hash] = nil
            guard self.failure == nil else { return }
            self.pump()
        }
    }

    func consumeFullObject(_ url: URL, file: RemoteModelManifest.File, store: RemoteModelStore, etag: String?) async throws {
        let attributes = try FileManager.default.attributesOfItem(atPath: url.path)
        guard (attributes[.size] as? NSNumber)?.int64Value == file.size else {
            throw RemoteModelStore.StoreError.fileSizeMismatch(fileName: "asset", expected: file.size,
                actual: (attributes[.size] as? NSNumber)?.int64Value ?? -1)
        }
        let input = try FileHandle(forReadingFrom: url)
        defer { try? input.close() }
        var hash = SHA256()
        while let data = try input.read(upToCount: 1_048_576), !data.isEmpty { hash.update(data: data) }
        guard hash.finalize().map({ String(format: "%02x", $0) }).joined() == file.sha256 else {
            throw RemoteModelStore.StoreError.fileHashMismatch(fileName: "asset")
        }
        try await store.resetFile("asset")
        if let etag { try await store.recordETag(etag, for: "asset") }
        for (index, chunk) in file.chunks.enumerated() {
            try input.seek(toOffset: UInt64(chunk.offset))
            let data = try input.read(upToCount: Int(chunk.size)) ?? Data()
            let temporary = url.deletingLastPathComponent().appendingPathComponent("narration-chunk-\(UUID().uuidString)")
            do {
                try data.write(to: temporary, options: .atomic)
                try await store.commitChunk(fileName: "asset", index: index, from: temporary)
                try FileManager.default.removeItem(at: temporary)
            } catch {
                try? FileManager.default.removeItem(at: temporary)
                throw error
            }
        }
    }
}
