package com.rockhammerlabs.changdao.platform

import androidx.work.BackoffPolicy
import androidx.work.Constraints
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.Operation
import androidx.work.OneTimeWorkRequest
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import java.time.Duration

object ModelDownloadWorkPlan {
    const val TAG = "remote-model-download"

    enum class NextAction { AppendOne, Stop }

    fun uniqueName(manifest: RemoteModelManifest): String = "remote-model-${manifest.release}"

    fun request(): OneTimeWorkRequest {
        val constraints = Constraints.Builder()
            .setRequiredNetworkType(NetworkType.CONNECTED)
            .setRequiresStorageNotLow(true)
            .build()
        return OneTimeWorkRequestBuilder<RemoteModelDownloadWorker>()
            .setConstraints(constraints)
            .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, Duration.ofSeconds(10))
            .addTag(TAG)
            .build()
    }

    fun enqueue(
        workManager: WorkManager,
        manifest: RemoteModelManifest,
        policy: ExistingWorkPolicy,
    ): Operation = workManager.enqueueUniqueWork(uniqueName(manifest), policy, request())

    fun append(workManager: WorkManager, manifest: RemoteModelManifest): Operation =
        workManager.enqueueUniqueWork(uniqueName(manifest), ExistingWorkPolicy.APPEND_OR_REPLACE, request())

    internal fun nextAction(result: RemoteModelDownloadStep.Result): NextAction =
        if (result is RemoteModelDownloadStep.Result.Progressed) NextAction.AppendOne else NextAction.Stop
}
