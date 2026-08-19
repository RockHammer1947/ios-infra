package com.rockhammerlabs.changdao.platform

import android.util.Log

/**
 * Low-volume diagnostics for the model delivery lifecycle.
 *
 * The event type intentionally has no free-form message field. This keeps
 * reader text, chapter context, account details, and device identifiers out of
 * logs by construction. Values derived from the signed manifest are bounded
 * and normalized before being written.
 */
data class ModelDeliveryLogEvent(
    val release: String,
    val objectKey: String?,
    val status: ModelDeliveryLogStatus,
    val verifiedBytes: Long,
    val retry: Int,
    val result: ModelDeliveryLogResult,
) {
    fun structuredLine(): String = listOf(
        "release=${release.logToken()}",
        "object=${objectKey?.logToken() ?: "none"}",
        "status=${status.wireValue}",
        "verified_bytes=${verifiedBytes.coerceAtLeast(0L)}",
        "retry=${retry.coerceAtLeast(0)}",
        "result=${result.wireValue}",
    ).joinToString(" ")

    private fun String.logToken(): String =
        take(MAX_TOKEN_LENGTH).map { character ->
            if (character.isLetterOrDigit() || character in SAFE_TOKEN_PUNCTUATION) character else '_'
        }.joinToString("").ifBlank { "none" }

    private companion object {
        const val MAX_TOKEN_LENGTH = 160
        val SAFE_TOKEN_PUNCTUATION = setOf('.', '-', '_', '/')
    }
}

enum class ModelDeliveryLogStatus(val wireValue: String) {
    Enqueue("enqueue"),
    ChunkComplete("chunk_complete"),
    Retry("retry"),
    HashCheck("hash_check"),
    Ready("ready"),
    Storage("storage"),
    Failed("failed"),
    NativeEngine("native_engine"),
}

enum class ModelDeliveryLogResult(val wireValue: String) {
    Enqueued("enqueued"),
    Replaced("replaced"),
    WaitingForNetwork("waiting_for_network"),
    HashVerified("hash_verified"),
    HashRejected("hash_rejected"),
    RangeRejected("range_rejected"),
    WillRetry("will_retry"),
    RetryExhausted("retry_exhausted"),
    Published("published"),
    AlreadyReady("already_ready"),
    InsufficientStorage("insufficient_storage"),
    Failed("failed"),
}

fun interface ModelDeliveryLogger {
    fun log(event: ModelDeliveryLogEvent)
}

object AndroidModelDeliveryLogger : ModelDeliveryLogger {
    override fun log(event: ModelDeliveryLogEvent) {
        runCatching { Log.i(TAG, event.structuredLine()) }
    }

    private const val TAG = "ModelDelivery"
}
