import Foundation

extension RemoteModelManager {
    func consumeFullObject(
        _ descriptor: RemoteModelTransferDescriptor,
        etag: String?,
        fileURL: URL,
        manifest: RemoteModelManifest,
        store: RemoteModelStore
    ) async throws {
        try await Self.verifyFullObject(
            source: fileURL,
            file: manifest.files[descriptor.fileIndex]
        )
        let retryCount = currentRetryCount(for: descriptor)
        let duration = takeTransferDuration(for: descriptor)
        AudioDiagnostics.remoteModel(
            "model_full_object_verified",
            release: descriptor.release,
            object: objectName(for: descriptor),
            status: 200,
            bytes: descriptor.objectSize,
            retry: retryCount,
            durationMilliseconds: duration,
            result: "hash_passed"
        )
        logResumeSuccessIfNeeded(
            descriptor,
            status: 200,
            bytes: descriptor.objectSize,
            retry: retryCount,
            durationMilliseconds: duration
        )
        try await store.resetFile(descriptor.fileName)
        if let etag {
            try await store.recordETag(etag, for: descriptor.fileName)
        }
        try await commitFullObjectChunks(
            descriptor,
            source: fileURL,
            manifest: manifest,
            store: store
        )
        validationFailureCounts[descriptor.fileName] = nil
        try? FileManager.default.removeItem(at: fileURL)
        try await scheduleNext()
    }

    private func commitFullObjectChunks(
        _ descriptor: RemoteModelTransferDescriptor,
        source: URL,
        manifest: RemoteModelManifest,
        store: RemoteModelStore
    ) async throws {
        for chunkIndex in manifest.files[descriptor.fileIndex].chunks.indices {
            let chunkDescriptor = try RemoteModelTransferDescriptor(
                manifest: manifest,
                fileIndex: descriptor.fileIndex,
                chunkIndex: chunkIndex
            )
            let candidate = try await Self.extractCandidate(
                source: source,
                descriptor: chunkDescriptor
            )
            do {
                try await store.commitChunk(
                    fileName: chunkDescriptor.fileName,
                    index: chunkDescriptor.chunkIndex,
                    from: candidate
                )
                try? FileManager.default.removeItem(at: candidate)
            } catch {
                try? FileManager.default.removeItem(at: candidate)
                throw error
            }
            retryCounts[chunkDescriptor] = nil
            connectivityRetryCounts[chunkDescriptor] = nil
        }
    }

    func retryOrFail(
        _ descriptor: RemoteModelTransferDescriptor,
        failure: ModelDownloadFailure,
        minimumDelaySeconds: Int = 0
    ) {
        let attempts = retryCounts[descriptor, default: 0] + 1
        retryCounts[descriptor] = attempts
        let status = Self.statusCode(for: failure)
        let duration = takeTransferDuration(for: descriptor)
        guard attempts <= 2 else {
            state.transition(to: .failed(failure))
            finishModelDownloadMeasurement()
            AudioDiagnostics.remoteModel(
                "model_retry_exhausted",
                release: descriptor.release,
                object: objectName(for: descriptor),
                status: status,
                bytes: state.bytes,
                retry: attempts,
                durationMilliseconds: duration,
                result: Self.resultLabel(for: failure),
                failure: true
            )
            return
        }
        let exponentialSeconds = 1 << (attempts - 1)
        let delaySeconds = max(exponentialSeconds, min(60, minimumDelaySeconds))
        AudioDiagnostics.remoteModel(
            "model_retry_scheduled",
            release: descriptor.release,
            object: objectName(for: descriptor),
            status: status,
            bytes: state.bytes,
            retry: attempts,
            durationMilliseconds: duration,
            result: "\(Self.resultLabel(for: failure))_in_\(delaySeconds)s"
        )
        scheduleRetry(
            descriptor,
            delay: .seconds(delaySeconds)
        )
    }

    func scheduleRetry(_ descriptor: RemoteModelTransferDescriptor, delay: Duration) {
        retryGeneration += 1
        let generation = retryGeneration
        let sleepBeforeRetry = sleepBeforeRetry
        Task { [weak self] in
            await sleepBeforeRetry(delay)
            guard let self, generation == self.retryGeneration,
                  self.activeTransfer == nil,
                  self.state.phase != .ready
            else { return }
            self.activeTransfer = descriptor
            self.state.transition(to: .downloading)
            self.startTransfer(
                descriptor,
                downloadedBytes: self.state.bytes,
                result: "retry_started"
            )
        }
    }

    func nextConnectivityRetry(
        for descriptor: RemoteModelTransferDescriptor
    ) -> (attempt: Int, delaySeconds: Int) {
        let attempts = connectivityRetryCounts[descriptor, default: 0] + 1
        connectivityRetryCounts[descriptor] = attempts
        let cappedExponent = min(attempts, 6)
        return (attempts, min(60, 1 << cappedExponent))
    }

    func restartFileAfterValidationFailure(
        _ descriptor: RemoteModelTransferDescriptor,
        store: RemoteModelStore,
        manifest: RemoteModelManifest
    ) async {
        do {
            try await store.resetFile(descriptor.fileName)
            retryCounts = retryCounts.filter { $0.key.fileName != descriptor.fileName }
            let attempts = validationFailureCounts[descriptor.fileName, default: 0] + 1
            validationFailureCounts[descriptor.fileName] = attempts
            guard attempts <= 2 else {
                state.transition(to: .failed(.integrity))
                finishModelDownloadMeasurement()
                AudioDiagnostics.remoteModel(
                    "model_retry_exhausted",
                    release: descriptor.release,
                    object: objectName(for: descriptor),
                    bytes: state.bytes,
                    retry: attempts,
                    result: "validation",
                    failure: true
                )
                return
            }
            let scan = try await store.scan()
            guard let first = allDescriptors(manifest: manifest).first(where: {
                $0.fileName == descriptor.fileName
            }) else {
                throw RemoteModelManifestLoader.LoaderError.missingResource(descriptor.fileName)
            }
            activeVerifiedBytes = scan.verifiedBytes
            state.transition(
                to: .waitingForNetwork,
                downloadedBytes: scan.verifiedBytes,
                totalBytes: manifest.installedSize
            )
            let delaySeconds = 1 << (attempts - 1)
            AudioDiagnostics.remoteModel(
                "model_retry_scheduled",
                release: descriptor.release,
                object: objectName(for: descriptor),
                bytes: scan.verifiedBytes,
                retry: attempts,
                result: "validation_in_\(delaySeconds)s"
            )
            scheduleRetry(first, delay: .seconds(delaySeconds))
        } catch {
            fail(error)
        }
    }

    func completedTransferProcessingFinished() {
        pendingCompletedTransferCount = max(0, pendingCompletedTransferCount - 1)
        finishBackgroundEventsIfPossible()
    }

    func finishBackgroundEventsIfPossible() {
        guard didFinishBackgroundEvents,
              pendingCompletedTransferCount == 0,
              let completion = backgroundCompletion
        else { return }
        didFinishBackgroundEvents = false
        backgroundCompletion = nil
        completion()
    }

    func fail(_ error: any Error) {
        let result: String
        if let failure = error as? ModelDownloadFailure {
            state.transition(to: .failed(failure))
            result = Self.resultLabel(for: failure)
        } else if error is RemoteModelStore.StoreError {
            state.transition(to: .failed(.integrity))
            result = "integrity"
        } else if error is CocoaError {
            state.transition(to: .failed(.insufficientStorage))
            result = "storage"
        } else {
            state.transition(to: .failed(.unknown))
            result = "unknown"
        }
        finishModelDownloadMeasurement()
        AudioDiagnostics.remoteModel(
            "model_failed",
            release: manifest?.release ?? "unknown",
            object: activeTransfer.map(objectName(for:)) ?? "all",
            bytes: state.bytes,
            result: result,
            failure: true
        )
    }
}
