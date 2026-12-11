import Foundation

extension RemoteModelManager {
    func handle(_ event: RemoteModelTransferEvent) {
        switch event {
        case let .progress(descriptor, bytesReceived):
            handleProgress(descriptor, bytesReceived: bytesReceived)

        case let .waitingForNetwork(descriptor):
            handleWaitingForNetwork(descriptor)

        case let .completed(descriptor, response, fileURL):
            handleCompletion(descriptor, response: response, fileURL: fileURL)

        case let .failed(descriptor, failure):
            handleFailure(descriptor, failure: failure)

        case .finishedBackgroundEvents:
            didFinishBackgroundEvents = true
            finishBackgroundEventsIfPossible()
        }
    }

    private func handleProgress(
        _ descriptor: RemoteModelTransferDescriptor,
        bytesReceived: Int64
    ) {
        guard descriptor == activeTransfer, let manifest else { return }
        state.transition(
            to: .downloading,
            downloadedBytes: activeVerifiedBytes + min(max(0, bytesReceived), descriptor.size),
            totalBytes: manifest.installedSize
        )
    }

    private func handleWaitingForNetwork(_ descriptor: RemoteModelTransferDescriptor) {
        guard descriptor == activeTransfer else { return }
        state.transition(to: .waitingForNetwork)
        enableCellularForWaitingTransfer()
        AudioDiagnostics.remoteModel(
            "model_waiting_for_network",
            release: descriptor.release,
            object: objectName(for: descriptor),
            bytes: state.bytes,
            retry: currentRetryCount(for: descriptor),
            result: "system_wait"
        )
    }

    private func handleCompletion(
        _ descriptor: RemoteModelTransferDescriptor,
        response: RemoteModelTransferResponse,
        fileURL: URL
    ) {
        guard descriptor == activeTransfer else {
            try? FileManager.default.removeItem(at: fileURL)
            return
        }
        activeTransfer = nil
        pendingCompletedTransferCount += 1
        Task { [weak self] in
            guard let self else { return }
            await self.consumeCompletedTransfer(descriptor, response: response, fileURL: fileURL)
            self.completedTransferProcessingFinished()
        }
    }

    private func handleFailure(
        _ descriptor: RemoteModelTransferDescriptor,
        failure: RemoteModelTransferFailure
    ) {
        guard descriptor == activeTransfer else { return }
        activeTransfer = nil
        guard failure.isConnectivityFailure else {
            retryOrFail(descriptor, failure: .network)
            return
        }
        state.transition(to: .waitingForNetwork)
        let retry = nextConnectivityRetry(for: descriptor)
        AudioDiagnostics.remoteModel(
            "model_waiting_for_network",
            release: descriptor.release,
            object: objectName(for: descriptor),
            bytes: state.bytes,
            retry: retry.attempt,
            durationMilliseconds: takeTransferDuration(for: descriptor),
            result: "retry_in_\(retry.delaySeconds)s"
        )
        scheduleRetry(descriptor, delay: .seconds(retry.delaySeconds))
    }

    private func consumeCompletedTransfer(
        _ descriptor: RemoteModelTransferDescriptor,
        response: RemoteModelTransferResponse,
        fileURL: URL
    ) async {
        guard let manifest, let store,
              manifest.files.indices.contains(descriptor.fileIndex),
              manifest.files[descriptor.fileIndex].chunks.indices.contains(descriptor.chunkIndex)
        else {
            try? FileManager.default.removeItem(at: fileURL)
            fail(ModelDownloadFailure.manifest)
            return
        }
        let chunk = manifest.files[descriptor.fileIndex].chunks[descriptor.chunkIndex]

        if handleHTTPFailure(descriptor, response: response, fileURL: fileURL) { return }

        do {
            let expectedETag = try await store.recordedETag(for: descriptor.fileName)
            let decision = try RemoteModelHTTPPolicy.decision(
                statusCode: response.statusCode,
                contentRange: response.contentRange,
                etag: response.etag,
                expectedETag: expectedETag,
                localChunkBytes: 0,
                chunk: chunk,
                objectSize: descriptor.objectSize
            )
            if try await handle(
                decision,
                descriptor: descriptor,
                response: response,
                expectedETag: expectedETag,
                fileURL: fileURL
            ) {
                return
            }
            try await commitChunk(
                descriptor,
                response: response,
                decision: decision,
                fileURL: fileURL,
                store: store
            )
        } catch {
            await handleCompletedTransferError(
                error,
                descriptor,
                response: response,
                fileURL: fileURL
            )
        }
    }

    private func handleHTTPFailure(
        _ descriptor: RemoteModelTransferDescriptor,
        response: RemoteModelTransferResponse,
        fileURL: URL
    ) -> Bool {
        if response.statusCode == 403 || response.statusCode == 404 {
            try? FileManager.default.removeItem(at: fileURL)
            state.transition(to: .failed(.server(statusCode: response.statusCode)))
            finishModelDownloadMeasurement()
            AudioDiagnostics.remoteModel(
                "model_http_terminal_failure",
                release: descriptor.release,
                object: objectName(for: descriptor),
                status: response.statusCode,
                bytes: state.bytes,
                retry: currentRetryCount(for: descriptor),
                durationMilliseconds: takeTransferDuration(for: descriptor),
                result: "terminal_http_status",
                failure: true
            )
            return true
        }
        if response.statusCode == 429 || (500 ... 599).contains(response.statusCode) {
            try? FileManager.default.removeItem(at: fileURL)
            state.transition(to: .waitingForNetwork)
            retryOrFail(
                descriptor,
                failure: .server(statusCode: response.statusCode),
                minimumDelaySeconds: Self.retryDelay(from: response.retryAfter) ?? 0
            )
            return true
        }
        return false
    }

    private func handle(
        _ decision: RemoteModelHTTPDecision,
        descriptor: RemoteModelTransferDescriptor,
        response: RemoteModelTransferResponse,
        expectedETag: String?,
        fileURL: URL
    ) async throws -> Bool {
        switch decision {
        case .restart:
            handleRangeUnsatisfied(
                descriptor,
                response: response,
                fileURL: fileURL,
                result: "restart"
            )
            return true
        case .verifyLocal:
            handleRangeUnsatisfied(
                descriptor,
                response: response,
                fileURL: fileURL,
                result: "verify_local"
            )
            return true
        case let .append(etag):
            if expectedETag == nil {
                guard let store else {
                    throw RemoteModelManifestLoader.LoaderError.missingResource("store")
                }
                try await store.recordETag(etag, for: descriptor.fileName)
            }
            return false
        case let .reset(etag):
            guard let manifest, let store else {
                throw RemoteModelManifestLoader.LoaderError.missingResource("manifest")
            }
            AudioDiagnostics.remoteModel(
                "model_range_not_honored",
                release: descriptor.release,
                object: objectName(for: descriptor),
                status: response.statusCode,
                bytes: descriptor.objectSize,
                retry: currentRetryCount(for: descriptor),
                result: "verify_full_object"
            )
            try await consumeFullObject(
                descriptor,
                etag: etag,
                fileURL: fileURL,
                manifest: manifest,
                store: store
            )
            return true
        }
    }

    private func handleCompletedTransferError(
        _ error: any Error,
        _ descriptor: RemoteModelTransferDescriptor,
        response: RemoteModelTransferResponse,
        fileURL: URL
    ) async {
        let isPolicyFailure = error is RemoteModelHTTPPolicy.ValidationError
        logIntegrityFailure(
            descriptor,
            response: response,
            fileURL: fileURL,
            result: isPolicyFailure ? "http_policy" : "chunk_or_full_object"
        )
        if isPolicyFailure {
            guard let manifest, let store else {
                fail(ModelDownloadFailure.manifest)
                return
            }
            await restartFileAfterValidationFailure(descriptor, store: store, manifest: manifest)
        } else {
            retryOrFail(descriptor, failure: .integrity)
        }
    }

    private func handleRangeUnsatisfied(
        _ descriptor: RemoteModelTransferDescriptor,
        response: RemoteModelTransferResponse,
        fileURL: URL,
        result: String
    ) {
        try? FileManager.default.removeItem(at: fileURL)
        AudioDiagnostics.remoteModel(
            "model_range_unsatisfied",
            release: descriptor.release,
            object: objectName(for: descriptor),
            status: response.statusCode,
            bytes: state.bytes,
            retry: currentRetryCount(for: descriptor),
            result: result
        )
        scheduleRetry(descriptor, delay: .zero)
    }

    private func commitChunk(
        _ descriptor: RemoteModelTransferDescriptor,
        response: RemoteModelTransferResponse,
        decision: RemoteModelHTTPDecision,
        fileURL: URL,
        store: RemoteModelStore
    ) async throws {
        let candidate = try await Self.materializeCandidate(
            source: fileURL,
            decision: decision,
            descriptor: descriptor
        )
        defer {
            try? FileManager.default.removeItem(at: candidate)
            if candidate != fileURL { try? FileManager.default.removeItem(at: fileURL) }
        }
        try await store.commitChunk(
            fileName: descriptor.fileName,
            index: descriptor.chunkIndex,
            from: candidate
        )
        let retryCount = currentRetryCount(for: descriptor)
        retryCounts[descriptor] = nil
        connectivityRetryCounts[descriptor] = nil
        let duration = takeTransferDuration(for: descriptor)
        AudioDiagnostics.remoteModel(
            "model_chunk_verified",
            release: descriptor.release,
            object: objectName(for: descriptor),
            status: response.statusCode,
            bytes: activeVerifiedBytes + descriptor.size,
            retry: retryCount,
            durationMilliseconds: duration,
            result: "hash_passed"
        )
        logResumeSuccessIfNeeded(
            descriptor,
            status: response.statusCode,
            bytes: activeVerifiedBytes + descriptor.size,
            retry: retryCount,
            durationMilliseconds: duration
        )
        try await scheduleNext()
    }

    private func logIntegrityFailure(
        _ descriptor: RemoteModelTransferDescriptor,
        response: RemoteModelTransferResponse,
        fileURL: URL,
        result: String
    ) {
        try? FileManager.default.removeItem(at: fileURL)
        AudioDiagnostics.remoteModel(
            "model_integrity_failed",
            release: descriptor.release,
            object: objectName(for: descriptor),
            status: response.statusCode,
            bytes: state.bytes,
            retry: currentRetryCount(for: descriptor),
            durationMilliseconds: takeTransferDuration(for: descriptor),
            result: result,
            failure: true
        )
    }
}
