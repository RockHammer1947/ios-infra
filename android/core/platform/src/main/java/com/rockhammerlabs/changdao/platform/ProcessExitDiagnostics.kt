package com.rockhammerlabs.changdao.platform

import android.app.ActivityManager
import android.app.Application
import android.app.ApplicationExitInfo
import android.content.Context
import android.os.Build
import android.util.Log
import androidx.annotation.RequiresApi
import androidx.core.content.edit

/**
 * Records a privacy-minimized diagnostic for actionable historical process exits.
 *
 * Android supplies richer [ApplicationExitInfo], but this implementation reads only
 * the reason and timestamp. The timestamp is used solely as an on-device checkpoint;
 * it is never logged. Descriptions, traces, paths, process names, PIDs, status values,
 * memory samples, and identifiers are deliberately excluded.
 */
object ProcessExitDiagnostics {
    fun recordNewExits(application: Application) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) return

        runCatching {
            Thread(
                {
                    runCatching {
                        android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_BACKGROUND)
                        recordNewExitsOnBackgroundThread(application)
                    }
                },
                THREAD_NAME,
            ).start()
        }
    }

    @RequiresApi(Build.VERSION_CODES.R)
    private fun recordNewExitsOnBackgroundThread(application: Application) {
        val activityManager = application.getSystemService(ActivityManager::class.java)
        HistoricalProcessExitReporter(
            source = AndroidProcessExitSource(activityManager),
            checkpoint = SharedPreferencesProcessExitCheckpoint(application),
            logger = AndroidProcessExitLogger,
        ).reportNewExits()
    }

    private const val THREAD_NAME = "process-exit-diagnostics"
}

internal data class RawProcessExit(
    val timestampMillis: Long,
    val reason: Int,
)

internal enum class ProcessExitCategory(val wireValue: String) {
    Crash("crash"),
    Anr("anr"),
    LowMemory("low_memory"),
    NativeCrash("native_crash"),
    InitializationFailure("initialization_failure"),
    ExcessiveResourceUse("excessive_resource_use"),
    Signal("signal"),
    DependencyFailure("dependency_failure"),
    Freezer("freezer"),
}

internal object ProcessExitClassifier {
    fun classify(reason: Int): ProcessExitCategory? = when (reason) {
        ApplicationExitInfo.REASON_CRASH -> ProcessExitCategory.Crash
        ApplicationExitInfo.REASON_ANR -> ProcessExitCategory.Anr
        ApplicationExitInfo.REASON_LOW_MEMORY -> ProcessExitCategory.LowMemory
        ApplicationExitInfo.REASON_CRASH_NATIVE -> ProcessExitCategory.NativeCrash
        ApplicationExitInfo.REASON_INITIALIZATION_FAILURE -> ProcessExitCategory.InitializationFailure
        ApplicationExitInfo.REASON_EXCESSIVE_RESOURCE_USAGE -> ProcessExitCategory.ExcessiveResourceUse
        ApplicationExitInfo.REASON_SIGNALED -> ProcessExitCategory.Signal
        ApplicationExitInfo.REASON_DEPENDENCY_DIED -> ProcessExitCategory.DependencyFailure
        REASON_FREEZER_COMPAT -> ProcessExitCategory.Freezer
        else -> null
    }

    // REASON_FREEZER was added in API 33. Its stable value avoids a field reference
    // when this classifier runs on the API 30-32 devices supported by the collector.
    private const val REASON_FREEZER_COMPAT = 14
}

internal data class ProcessExitDiagnostic(
    val category: ProcessExitCategory,
    val count: Int,
) {
    fun structuredLine(): String =
        "event=historical_process_exit category=${category.wireValue} count=${count.coerceAtLeast(1)}"
}

internal fun interface ProcessExitSource {
    fun historicalExits(): List<RawProcessExit>
}

internal interface ProcessExitCheckpoint {
    fun lastProcessedTimestampMillis(): Long
    fun markProcessedThrough(timestampMillis: Long)
}

internal fun interface ProcessExitLogger {
    fun log(event: ProcessExitDiagnostic)
}

internal class HistoricalProcessExitReporter(
    private val source: ProcessExitSource,
    private val checkpoint: ProcessExitCheckpoint,
    private val logger: ProcessExitLogger,
) {
    fun reportNewExits() {
        val lastProcessedTimestamp = checkpoint.lastProcessedTimestampMillis().coerceAtLeast(0L)
        val newExits = source.historicalExits()
            .filter { it.timestampMillis > lastProcessedTimestamp }

        if (newExits.isEmpty()) return

        val counts = newExits
            .mapNotNull { ProcessExitClassifier.classify(it.reason) }
            .groupingBy { it }
            .eachCount()

        ProcessExitCategory.entries.forEach { category ->
            counts[category]?.let { count ->
                logger.log(ProcessExitDiagnostic(category, count))
            }
        }

        checkpoint.markProcessedThrough(newExits.maxOf { it.timestampMillis })
    }
}

@RequiresApi(Build.VERSION_CODES.R)
private class AndroidProcessExitSource(
    private val activityManager: ActivityManager,
) : ProcessExitSource {
    override fun historicalExits(): List<RawProcessExit> =
        activityManager.getHistoricalProcessExitReasons(null, 0, MAX_HISTORICAL_EXITS)
            .map { exit ->
                RawProcessExit(
                    timestampMillis = exit.timestamp,
                    reason = exit.reason,
                )
            }

    private companion object {
        const val MAX_HISTORICAL_EXITS = 32
    }
}

private class SharedPreferencesProcessExitCheckpoint(context: Context) : ProcessExitCheckpoint {
    private val preferences = context.getSharedPreferences(PREFERENCES_NAME, Context.MODE_PRIVATE)

    override fun lastProcessedTimestampMillis(): Long =
        preferences.getLong(KEY_LAST_PROCESSED_TIMESTAMP, 0L)

    override fun markProcessedThrough(timestampMillis: Long) {
        preferences.edit(commit = true) {
            putLong(KEY_LAST_PROCESSED_TIMESTAMP, timestampMillis.coerceAtLeast(0L))
        }
    }

    private companion object {
        const val PREFERENCES_NAME = "process_exit_diagnostics"
        const val KEY_LAST_PROCESSED_TIMESTAMP = "last_processed_timestamp_ms"
    }
}

private object AndroidProcessExitLogger : ProcessExitLogger {
    override fun log(event: ProcessExitDiagnostic) {
        runCatching { Log.i(TAG, event.structuredLine()) }
    }

    private const val TAG = "ProcessExit"
}
