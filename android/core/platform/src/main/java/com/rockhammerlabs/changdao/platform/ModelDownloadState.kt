package com.rockhammerlabs.changdao.platform

enum class ModelDownloadPhase {
    Missing,
    Queued,
    WaitingForNetwork,
    Downloading,
    Verifying,
    Ready,
    InsufficientStorage,
    Failed,
}

data class ModelDownloadState(
    val phase: ModelDownloadPhase = ModelDownloadPhase.Missing,
    val downloadedBytes: Long = 0,
    val totalBytes: Long = 0,
    val requiredStorageBytes: Long? = null,
    val availableStorageBytes: Long? = null,
    val error: String? = null,
) {
    val progress: Float
        get() = if (totalBytes <= 0) 0f else {
            (downloadedBytes.toDouble() / totalBytes.toDouble()).toFloat().coerceIn(0f, 1f)
        }

    val ready: Boolean get() = phase == ModelDownloadPhase.Ready
}
