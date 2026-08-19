package com.rockhammerlabs.changdao.platform

import android.app.ApplicationExitInfo
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Test

class ProcessExitDiagnosticsTest {
    @Test
    fun `platform exit reasons map to a controlled diagnostic vocabulary`() {
        assertEquals(ProcessExitCategory.Crash, ProcessExitClassifier.classify(ApplicationExitInfo.REASON_CRASH))
        assertEquals(ProcessExitCategory.Anr, ProcessExitClassifier.classify(ApplicationExitInfo.REASON_ANR))
        assertEquals(ProcessExitCategory.LowMemory, ProcessExitClassifier.classify(ApplicationExitInfo.REASON_LOW_MEMORY))
        assertEquals(
            ProcessExitCategory.NativeCrash,
            ProcessExitClassifier.classify(ApplicationExitInfo.REASON_CRASH_NATIVE),
        )
        assertEquals(
            ProcessExitCategory.InitializationFailure,
            ProcessExitClassifier.classify(ApplicationExitInfo.REASON_INITIALIZATION_FAILURE),
        )
        assertEquals(
            ProcessExitCategory.ExcessiveResourceUse,
            ProcessExitClassifier.classify(ApplicationExitInfo.REASON_EXCESSIVE_RESOURCE_USAGE),
        )
        assertEquals(ProcessExitCategory.Signal, ProcessExitClassifier.classify(ApplicationExitInfo.REASON_SIGNALED))
        assertEquals(
            ProcessExitCategory.DependencyFailure,
            ProcessExitClassifier.classify(ApplicationExitInfo.REASON_DEPENDENCY_DIED),
        )
        assertEquals(ProcessExitCategory.Freezer, ProcessExitClassifier.classify(ApplicationExitInfo.REASON_FREEZER))
    }

    @Test
    fun `benign and unknown exits are not diagnosed`() {
        listOf(
            ApplicationExitInfo.REASON_UNKNOWN,
            ApplicationExitInfo.REASON_EXIT_SELF,
            ApplicationExitInfo.REASON_USER_REQUESTED,
            ApplicationExitInfo.REASON_USER_STOPPED,
            ApplicationExitInfo.REASON_PACKAGE_STATE_CHANGE,
            ApplicationExitInfo.REASON_PACKAGE_UPDATED,
            10_000,
        ).forEach { reason ->
            assertNull(ProcessExitClassifier.classify(reason))
        }
    }

    @Test
    fun `structured diagnostic contains only controlled non identifying fields`() {
        val line = ProcessExitDiagnostic(
            category = ProcessExitCategory.LowMemory,
            count = 2,
        ).structuredLine()

        assertEquals("event=historical_process_exit category=low_memory count=2", line)
        assertEquals(
            setOf("event", "category", "count"),
            line.split(' ').map { it.substringBefore('=') }.toSet(),
        )
        listOf("description", "trace", "path", "content", "user", "device", "identifier", "timestamp")
            .forEach { forbiddenField -> assertFalse(line.contains(forbiddenField)) }
    }

    @Test
    fun `reporter emits only new actionable exits and advances its checkpoint`() {
        val source = FakeProcessExitSource(
            records = listOf(
                RawProcessExit(timestampMillis = 400, reason = ApplicationExitInfo.REASON_USER_REQUESTED),
                RawProcessExit(timestampMillis = 300, reason = ApplicationExitInfo.REASON_CRASH),
                RawProcessExit(timestampMillis = 250, reason = ApplicationExitInfo.REASON_ANR),
                RawProcessExit(timestampMillis = 200, reason = ApplicationExitInfo.REASON_CRASH),
                RawProcessExit(timestampMillis = 100, reason = ApplicationExitInfo.REASON_LOW_MEMORY),
            ),
        )
        val checkpoint = FakeProcessExitCheckpoint(initialTimestampMillis = 150)
        val logger = RecordingProcessExitLogger()
        val reporter = HistoricalProcessExitReporter(source, checkpoint, logger)

        reporter.reportNewExits()

        assertEquals(
            listOf(
                ProcessExitDiagnostic(ProcessExitCategory.Crash, count = 2),
                ProcessExitDiagnostic(ProcessExitCategory.Anr, count = 1),
            ),
            logger.events,
        )
        assertEquals(400, checkpoint.timestampMillis)
        assertEquals(1, checkpoint.writeCount)

        reporter.reportNewExits()

        assertEquals(2, logger.events.size)
        assertEquals(1, checkpoint.writeCount)
    }

    @Test
    fun `ignored exits still advance the checkpoint so they are not reconsidered`() {
        val checkpoint = FakeProcessExitCheckpoint(initialTimestampMillis = 100)
        val logger = RecordingProcessExitLogger()
        val reporter = HistoricalProcessExitReporter(
            source = FakeProcessExitSource(
                listOf(RawProcessExit(200, ApplicationExitInfo.REASON_PACKAGE_UPDATED)),
            ),
            checkpoint = checkpoint,
            logger = logger,
        )

        reporter.reportNewExits()

        assertEquals(emptyList<ProcessExitDiagnostic>(), logger.events)
        assertEquals(200, checkpoint.timestampMillis)
        assertEquals(1, checkpoint.writeCount)
    }

    @Test
    fun `stale history neither logs nor rewrites the checkpoint`() {
        val checkpoint = FakeProcessExitCheckpoint(initialTimestampMillis = 300)
        val logger = RecordingProcessExitLogger()
        val reporter = HistoricalProcessExitReporter(
            source = FakeProcessExitSource(
                listOf(
                    RawProcessExit(300, ApplicationExitInfo.REASON_CRASH),
                    RawProcessExit(200, ApplicationExitInfo.REASON_ANR),
                ),
            ),
            checkpoint = checkpoint,
            logger = logger,
        )

        reporter.reportNewExits()

        assertEquals(emptyList<ProcessExitDiagnostic>(), logger.events)
        assertEquals(0, checkpoint.writeCount)
    }

    private class FakeProcessExitSource(
        private val records: List<RawProcessExit>,
    ) : ProcessExitSource {
        override fun historicalExits(): List<RawProcessExit> = records
    }

    private class FakeProcessExitCheckpoint(
        initialTimestampMillis: Long,
    ) : ProcessExitCheckpoint {
        var timestampMillis = initialTimestampMillis
        var writeCount = 0

        override fun lastProcessedTimestampMillis(): Long = timestampMillis

        override fun markProcessedThrough(timestampMillis: Long) {
            this.timestampMillis = timestampMillis
            writeCount += 1
        }
    }

    private class RecordingProcessExitLogger : ProcessExitLogger {
        val events = mutableListOf<ProcessExitDiagnostic>()

        override fun log(event: ProcessExitDiagnostic) {
            events += event
        }
    }
}
