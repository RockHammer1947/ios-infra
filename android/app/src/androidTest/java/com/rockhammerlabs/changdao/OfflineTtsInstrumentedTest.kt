package com.rockhammerlabs.changdao

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.rockhammerlabs.changdao.platform.EntitlementRepository
import com.rockhammerlabs.changdao.platform.MeloSpeechController
import com.rockhammerlabs.changdao.platform.ModelDeliveryLogEvent
import com.rockhammerlabs.changdao.platform.ModelDeliveryLogResult
import com.rockhammerlabs.changdao.platform.ModelDeliveryLogStatus
import com.rockhammerlabs.changdao.platform.ModelDeliveryLogger
import com.rockhammerlabs.changdao.platform.ModelDownloadPhase
import com.rockhammerlabs.changdao.platform.ModelDownloadState
import com.rockhammerlabs.changdao.platform.RemoteModelAvailability
import com.rockhammerlabs.changdao.platform.RemoteModelManager
import com.rockhammerlabs.changdao.platform.RemoteModelManifest
import com.rockhammerlabs.changdao.platform.RemoteModelManifestAsset
import com.rockhammerlabs.changdao.platform.SpeechPhase
import java.io.File
import java.util.concurrent.CopyOnWriteArrayList
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withTimeout
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class OfflineTtsInstrumentedTest {
    @Test
    fun verifiedEntitlementCacheIsExcludedFromBackupAndDeviceTransfer() = runBlocking {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val noBackupFile = context.noBackupFilesDir.resolve("billing_entitlement.preferences_pb")
        val backupEligibleFile = context.filesDir
            .resolve("datastore")
            .resolve("billing_entitlement.preferences_pb")

        backupEligibleFile.delete()

        val application = context.applicationContext as ChangDaoApplication
        val repository: EntitlementRepository = application.container.entitlements
        repository.cacheFullAccess(true)

        assertTrue(repository.cachedFullAccess.first())
        assertTrue(noBackupFile.exists())
        assertFalse(backupEligibleFile.exists())
    }

    @Test
    fun packageContainsDeliveryManifestButNotMeloPayload() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val manifest = RemoteModelManifestAsset.load(context.assets, RemoteModelManager.MANIFEST_ASSET)

        assertEquals("melo-en-fp32-v1", manifest.release)
        assertEquals(175_420_465L, manifest.installedSize)
        assertEquals(23, manifest.files.sumOf { it.chunks.size })
        assertTrue(context.assets.list("tts").orEmpty().isEmpty())
        assertTrue(runCatching { context.assets.open("tts/melo-en/model.onnx").close() }.isFailure)
    }

    @Test
    fun waitingPlaybackCanBeCancelledWhileBackgroundDownloadContinues() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val manifest = RemoteModelManifestAsset.load(context.assets, RemoteModelManager.MANIFEST_ASSET)
        val models = WaitingModelAvailability(manifest)
        val controller = MeloSpeechController(context, models)
        try {
            controller.setPlaybackForeground(true)
            controller.previewVoice(
                id = "en-us",
                sample = "The way begins in stillness.",
                rate = 1f,
            )
            assertEquals(SpeechPhase.Loading, controller.state.value.phase)
            assertFalse(controller.state.value.modelDownload.ready)

            controller.togglePause()

            assertEquals(SpeechPhase.Idle, controller.state.value.phase)
            assertTrue(models.ensureCalls >= 1)
        } finally {
            controller.close()
        }
    }

    @Test
    fun verifiedModelEngineFailureIsVisibleAndNeverFallsBackToSystemSpeech() = runBlocking {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val manifest = RemoteModelManifestAsset.load(context.assets, RemoteModelManager.MANIFEST_ASSET)
        val directory = context.cacheDir.resolve("failing-melo-engine-test").apply { mkdirs() }
        val models = ReadyModelAvailability(manifest, directory)
        val logEvents = CopyOnWriteArrayList<ModelDeliveryLogEvent>()
        val controller = MeloSpeechController(context, models, ModelDeliveryLogger { logEvents.add(it) }) {
            throw IllegalStateException("forced engine initialization failure")
        }
        try {
            controller.setPlaybackForeground(true)
            controller.previewVoice("en-us", "The way begins in stillness.", 1f)

            val failed = withTimeout(5_000) {
                controller.state.first { it.phase == SpeechPhase.Error }
            }
            assertEquals(context.getString(R.string.voice_engine_failed), failed.error)
            assertTrue(failed.modelDownload.ready)
            assertEquals(setOf("en-us", "en-br", "en-in", "en-au"), failed.voices.mapTo(mutableSetOf()) { it.id })
            assertTrue(
                logEvents.any { event ->
                    event.status == ModelDeliveryLogStatus.NativeEngine &&
                        event.result == ModelDeliveryLogResult.Failed &&
                        event.verifiedBytes == manifest.installedSize
                },
            )
        } finally {
            controller.close()
            directory.deleteRecursively()
        }
    }

    private class WaitingModelAvailability(
        override val manifest: RemoteModelManifest,
    ) : RemoteModelAvailability {
        private val mutableState = MutableStateFlow(
            ModelDownloadState(totalBytes = manifest.installedSize),
        )
        override val state: StateFlow<ModelDownloadState> = mutableState
        var ensureCalls = 0

        override fun ensureDownload() {
            ensureCalls += 1
        }

        override fun retry() = Unit

        override fun readyDirectory(): File? = null
    }

    private class ReadyModelAvailability(
        override val manifest: RemoteModelManifest,
        private val directory: File,
    ) : RemoteModelAvailability {
        override val state: StateFlow<ModelDownloadState> = MutableStateFlow(
            ModelDownloadState(
                phase = ModelDownloadPhase.Ready,
                downloadedBytes = manifest.installedSize,
                totalBytes = manifest.installedSize,
            ),
        )

        override fun ensureDownload() = Unit

        override fun retry() = Unit

        override fun readyDirectory(): File = directory
    }
}
