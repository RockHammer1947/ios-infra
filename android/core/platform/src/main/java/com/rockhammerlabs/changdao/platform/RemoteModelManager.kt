package com.rockhammerlabs.changdao.platform

import android.content.Context
import android.content.res.AssetManager
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import androidx.work.CoroutineWorker
import androidx.work.ExistingWorkPolicy
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import androidx.work.workDataOf
import java.io.File
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.delay
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

interface RemoteModelAvailability {
    val manifest: RemoteModelManifest
    val state: StateFlow<ModelDownloadState>
    fun ensureDownload()
    fun retry()
    fun readyDirectory(): File?
}

class RemoteModelManager private constructor(
    private val appContext: Context,
    override val manifest: RemoteModelManifest,
    private val store: RemoteModelStore,
    private val workManager: WorkManager,
    private val step: RemoteModelDownloadStep,
    private val deliveryLogger: ModelDeliveryLogger,
) : RemoteModelAvailability {
    private val _state = MutableStateFlow(stateFromStore())
    override val state: StateFlow<ModelDownloadState> = _state.asStateFlow()

    override fun ensureDownload() {
        if (store.isReady()) {
            _state.value = readyState()
            logDelivery(
                status = ModelDeliveryLogStatus.Ready,
                verifiedBytes = manifest.installedSize,
                result = ModelDeliveryLogResult.AlreadyReady,
            )
            return
        }
        if (
            _state.value.phase == ModelDownloadPhase.Failed ||
            _state.value.phase == ModelDownloadPhase.InsufficientStorage
        ) return
        val downloadedBytes = store.estimatedDownloadedBytes()
        val networkAvailable = hasNetwork()
        _state.value = ModelDownloadState(
            phase = if (networkAvailable) ModelDownloadPhase.Queued else ModelDownloadPhase.WaitingForNetwork,
            downloadedBytes = downloadedBytes,
            totalBytes = manifest.installedSize,
        )
        logDelivery(
            status = ModelDeliveryLogStatus.Enqueue,
            verifiedBytes = downloadedBytes,
            result = if (networkAvailable) {
                ModelDeliveryLogResult.Enqueued
            } else {
                ModelDeliveryLogResult.WaitingForNetwork
            },
        )
        ModelDownloadWorkPlan.enqueue(workManager, manifest, ExistingWorkPolicy.KEEP)
    }

    override fun retry() {
        if (store.isReady()) {
            _state.value = readyState()
            logDelivery(
                status = ModelDeliveryLogStatus.Ready,
                verifiedBytes = manifest.installedSize,
                result = ModelDeliveryLogResult.AlreadyReady,
            )
            return
        }
        val downloadedBytes = store.estimatedDownloadedBytes()
        val networkAvailable = hasNetwork()
        _state.value = ModelDownloadState(
            phase = if (networkAvailable) ModelDownloadPhase.Queued else ModelDownloadPhase.WaitingForNetwork,
            downloadedBytes = downloadedBytes,
            totalBytes = manifest.installedSize,
        )
        logDelivery(
            status = ModelDeliveryLogStatus.Enqueue,
            verifiedBytes = downloadedBytes,
            retry = 1,
            result = if (networkAvailable) {
                ModelDeliveryLogResult.Replaced
            } else {
                ModelDeliveryLogResult.WaitingForNetwork
            },
        )
        ModelDownloadWorkPlan.enqueue(workManager, manifest, ExistingWorkPolicy.REPLACE)
    }

    override fun readyDirectory(): File? = store.readyDirectory()

    internal suspend fun runOneStep(
        retryAttempt: Int = 0,
        onProgress: (downloadedBytes: Long, totalBytes: Long) -> Unit = { _, _ -> },
    ): RemoteModelDownloadStep.Result {
        val before = store.snapshot()
        val objectKey = objectKey(before.nextChunk)
        _state.value = ModelDownloadState(
            phase = if (before.nextChunk == null) ModelDownloadPhase.Verifying else ModelDownloadPhase.Downloading,
            downloadedBytes = before.downloadedBytes,
            totalBytes = manifest.installedSize,
        )
        return step.run { downloadedBytes, totalBytes ->
            _state.value = ModelDownloadState(
                phase = ModelDownloadPhase.Downloading,
                downloadedBytes = downloadedBytes,
                totalBytes = totalBytes,
            )
            onProgress(downloadedBytes, totalBytes)
        }.also { result ->
            _state.value = when (result) {
                is RemoteModelDownloadStep.Result.Progressed -> {
                    logDelivery(
                        status = ModelDeliveryLogStatus.ChunkComplete,
                        objectKey = objectKey,
                        verifiedBytes = result.downloadedBytes,
                        retry = retryAttempt,
                        result = ModelDeliveryLogResult.HashVerified,
                    )
                    ModelDownloadState(
                        phase = ModelDownloadPhase.Downloading,
                        downloadedBytes = result.downloadedBytes,
                        totalBytes = result.totalBytes,
                    )
                }
                RemoteModelDownloadStep.Result.Ready -> {
                    logDelivery(
                        status = ModelDeliveryLogStatus.Ready,
                        objectKey = objectKey,
                        verifiedBytes = manifest.installedSize,
                        retry = retryAttempt,
                        result = ModelDeliveryLogResult.Published,
                    )
                    readyState()
                }
                is RemoteModelDownloadStep.Result.Retry -> ModelDownloadState(
                    phase = if (hasNetwork()) ModelDownloadPhase.Queued else ModelDownloadPhase.WaitingForNetwork,
                    downloadedBytes = store.snapshot().downloadedBytes,
                    totalBytes = manifest.installedSize,
                    error = result.reason,
                )
                is RemoteModelDownloadStep.Result.Failed -> {
                    logDelivery(
                        status = if (result.reason.isIntegrityFailure()) {
                            ModelDeliveryLogStatus.HashCheck
                        } else {
                            ModelDeliveryLogStatus.Failed
                        },
                        objectKey = objectKey,
                        verifiedBytes = store.snapshot().downloadedBytes,
                        retry = retryAttempt,
                        result = if (result.reason.isIntegrityFailure()) {
                            ModelDeliveryLogResult.HashRejected
                        } else if (result.reason.isRangeFailure()) {
                            ModelDeliveryLogResult.RangeRejected
                        } else {
                            ModelDeliveryLogResult.Failed
                        },
                    )
                    failedState(result.reason)
                }
                is RemoteModelDownloadStep.Result.InsufficientStorage -> {
                    val verifiedBytes = store.snapshot().downloadedBytes
                    logDelivery(
                        status = ModelDeliveryLogStatus.Storage,
                        objectKey = objectKey,
                        verifiedBytes = verifiedBytes,
                        retry = retryAttempt,
                        result = ModelDeliveryLogResult.InsufficientStorage,
                    )
                    ModelDownloadState(
                        phase = ModelDownloadPhase.InsufficientStorage,
                        downloadedBytes = verifiedBytes,
                        totalBytes = manifest.installedSize,
                        requiredStorageBytes = result.requiredBytes,
                        availableStorageBytes = result.availableBytes,
                    )
                }
            }
        }
    }

    internal fun recordRetry(reason: String?, retry: Int, exhausted: Boolean) {
        val snapshot = store.snapshot()
        val integrityFailure = reason?.isIntegrityFailure() == true
        logDelivery(
            status = if (integrityFailure) ModelDeliveryLogStatus.HashCheck else ModelDeliveryLogStatus.Retry,
            objectKey = objectKey(snapshot.nextChunk),
            verifiedBytes = snapshot.downloadedBytes,
            retry = retry,
            result = when {
                integrityFailure -> ModelDeliveryLogResult.HashRejected
                exhausted -> ModelDeliveryLogResult.RetryExhausted
                !hasNetwork() -> ModelDeliveryLogResult.WaitingForNetwork
                else -> ModelDeliveryLogResult.WillRetry
            },
        )
    }

    internal fun markFailed(message: String) {
        _state.value = failedState(message)
    }

    private fun stateFromStore(): ModelDownloadState {
        if (store.isReady()) return readyState()
        val downloadedBytes = store.estimatedDownloadedBytes()
        return run {
            ModelDownloadState(
                phase = if (downloadedBytes == 0L) {
                    ModelDownloadPhase.Missing
                } else {
                    ModelDownloadPhase.Queued
                },
                downloadedBytes = downloadedBytes,
                totalBytes = manifest.installedSize,
            )
        }
    }

    private fun readyState() = ModelDownloadState(
        phase = ModelDownloadPhase.Ready,
        downloadedBytes = manifest.installedSize,
        totalBytes = manifest.installedSize,
    )

    private fun failedState(message: String) = ModelDownloadState(
        phase = ModelDownloadPhase.Failed,
        downloadedBytes = store.snapshot().downloadedBytes,
        totalBytes = manifest.installedSize,
        error = message,
    )

    private fun hasNetwork(): Boolean {
        val connectivity = appContext.getSystemService(ConnectivityManager::class.java) ?: return false
        val active = connectivity.activeNetwork ?: return false
        val capabilities = connectivity.getNetworkCapabilities(active) ?: return false
        return capabilities.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET) &&
            capabilities.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)
    }

    private fun objectKey(chunk: RemoteModelStore.ChunkKey?): String? = chunk?.let { key ->
        manifest.files.firstOrNull { it.name == key.fileName }?.objectKey
    }

    private fun logDelivery(
        status: ModelDeliveryLogStatus,
        verifiedBytes: Long,
        result: ModelDeliveryLogResult,
        objectKey: String? = null,
        retry: Int = 0,
    ) {
        runCatching {
            deliveryLogger.log(
                ModelDeliveryLogEvent(
                    release = manifest.release,
                    objectKey = objectKey,
                    status = status,
                    verifiedBytes = verifiedBytes,
                    retry = retry,
                    result = result,
                ),
            )
        }
    }

    private fun String.isIntegrityFailure(): Boolean =
        contains("SHA-256", ignoreCase = true) || contains("integrity", ignoreCase = true)

    private fun String.isRangeFailure(): Boolean = contains("byte ranges", ignoreCase = true)

    companion object {
        const val MANIFEST_ASSET = "melo-en-fp32-v1.json"

        fun create(context: Context): RemoteModelManager {
            val appContext = context.applicationContext
            val manifest = RemoteModelManifestAsset.load(appContext.assets, MANIFEST_ASSET)
            val root = appContext.noBackupFilesDir.resolve("tts-models")
            val store = RemoteModelStore(root, manifest)
            val etags = FileRemoteModelETags(root.resolve("metadata").resolve(manifest.release))
            return RemoteModelManager(
                appContext = appContext,
                manifest = manifest,
                store = store,
                workManager = WorkManager.getInstance(appContext),
                step = RemoteModelDownloadStep(
                    store = store,
                    manifest = manifest,
                    client = HttpUrlConnectionRemoteModelClient(),
                    etags = etags,
                ),
                deliveryLogger = AndroidModelDeliveryLogger,
            )
        }
    }
}

object RemoteModelManifestAsset {
    fun load(assets: AssetManager, name: String): RemoteModelManifest =
        assets.open(name).bufferedReader(Charsets.UTF_8).use { reader ->
            RemoteModelManifest.decode(reader.readText()).validated()
        }
}

object RemoteModelRuntime {
    @Volatile private var shared: RemoteModelManager? = null

    fun manager(context: Context): RemoteModelManager = shared ?: synchronized(this) {
        shared ?: RemoteModelManager.create(context).also { shared = it }
    }
}

class RemoteModelDownloadWorker(
    appContext: Context,
    parameters: WorkerParameters,
) : CoroutineWorker(appContext, parameters) {
    override suspend fun doWork(): Result {
        val manager = RemoteModelRuntime.manager(applicationContext)
        val current = manager.state.value
        setProgress(
            workDataOf(
                PROGRESS_BYTES to current.downloadedBytes,
                PROGRESS_TOTAL to current.totalBytes,
                PROGRESS_PHASE to current.phase.name,
            ),
        )
        return when (
            val step = manager.runOneStep(retryAttempt = runAttemptCount) { downloadedBytes, totalBytes ->
                setProgressAsync(
                    workDataOf(
                        PROGRESS_BYTES to downloadedBytes,
                        PROGRESS_TOTAL to totalBytes,
                        PROGRESS_PHASE to ModelDownloadPhase.Downloading.name,
                    ),
                )
            }
        ) {
            is RemoteModelDownloadStep.Result.Progressed -> {
                setProgress(
                    workDataOf(
                        PROGRESS_BYTES to step.downloadedBytes,
                        PROGRESS_TOTAL to step.totalBytes,
                        PROGRESS_PHASE to ModelDownloadPhase.Downloading.name,
                    ),
                )
                when (ModelDownloadWorkPlan.nextAction(step)) {
                    ModelDownloadWorkPlan.NextAction.AppendOne -> {
                        try {
                            withContext(Dispatchers.IO) {
                                ModelDownloadWorkPlan.append(
                                    WorkManager.getInstance(applicationContext),
                                    manager.manifest,
                                ).result.get()
                            }
                            Result.success()
                        } catch (error: kotlinx.coroutines.CancellationException) {
                            throw error
                        } catch (_: Exception) {
                            // The completed chunk is durable. Retrying this worker
                            // safely resumes from the next chunk and re-attempts append.
                            manager.recordRetry(
                                reason = null,
                                retry = runAttemptCount + 1,
                                exhausted = false,
                            )
                            Result.retry()
                        }
                    }
                    ModelDownloadWorkPlan.NextAction.Stop -> Result.success()
                }
            }
            RemoteModelDownloadStep.Result.Ready -> Result.success()
            is RemoteModelDownloadStep.Result.Retry -> {
                val exhausted = runAttemptCount >= MAX_RETRIES
                manager.recordRetry(
                    reason = step.reason,
                    retry = runAttemptCount + 1,
                    exhausted = exhausted,
                )
                if (!exhausted) {
                    step.retryAfterMillis?.takeIf { it > 0L }?.let { delay(it) }
                    Result.retry()
                } else {
                    manager.markFailed(step.reason)
                    Result.failure(workDataOf(ERROR_MESSAGE to step.reason))
                }
            }
            is RemoteModelDownloadStep.Result.Failed -> {
                manager.markFailed(step.reason)
                Result.failure(workDataOf(ERROR_MESSAGE to step.reason))
            }
            is RemoteModelDownloadStep.Result.InsufficientStorage -> {
                Result.failure(
                    workDataOf(
                        ERROR_MESSAGE to "Insufficient storage",
                        REQUIRED_STORAGE_BYTES to step.requiredBytes,
                        AVAILABLE_STORAGE_BYTES to step.availableBytes,
                    ),
                )
            }
        }
    }

    companion object {
        const val PROGRESS_BYTES = "downloaded_bytes"
        const val PROGRESS_TOTAL = "total_bytes"
        const val PROGRESS_PHASE = "phase"
        const val ERROR_MESSAGE = "error_message"
        const val REQUIRED_STORAGE_BYTES = "required_storage_bytes"
        const val AVAILABLE_STORAGE_BYTES = "available_storage_bytes"
        private const val MAX_RETRIES = 6
    }
}
