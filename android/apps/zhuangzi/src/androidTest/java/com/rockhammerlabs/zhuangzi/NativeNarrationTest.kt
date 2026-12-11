package com.rockhammerlabs.zhuangzi

import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import androidx.test.platform.app.InstrumentationRegistry
import com.rockhammerlabs.changdao.platform.*
import kotlinx.coroutines.delay
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withTimeout
import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Test

class NativeNarrationTest {
    @Test fun localVoicePreviewReplacesReadingAndCanSwitchAccents() = runBlocking {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val models = RemoteModelRuntime.manager(context)
        assumeTrue("Use the already verified model; do not trigger another download", models.state.value.ready)
        val speech = MeloSpeechController(context, models)
        try {
            speech.setPlaybackForeground(true)
            speech.play(93004, "Text", listOf("A long journey begins beside the river, where the birds are waiting for the wind."), 1f)
            for ((id, sample) in listOf(
                "en-us" to "A bird is waiting for the wind.",
                "en-in" to "The river follows its own course.",
                "en-br" to "Listen to the river.",
                "en-au" to "Watch the clouds.",
            )) {
                speech.previewVoice(id, sample, 1f)
                withTimeout(60_000) {
                    while (speech.state.value.phase != SpeechPhase.Playing) {
                        check(speech.state.value.phase != SpeechPhase.Error) { "Preview synthesis failed" }
                        delay(20)
                    }
                }
                assertEquals(id, speech.state.value.selectedVoiceId)
                assertEquals("Preview", speech.state.value.mode)
                assertEquals(listOf(sample), speech.state.value.segments)
            }
            speech.stop()
            assertTrue(speech.state.value.segments.isEmpty())
            assertFalse(speech.selectVoice("unknown-voice"))
            assertEquals("en-au", speech.state.value.selectedVoiceId)
        } finally { speech.close() }
    }

    @Test fun verifiedLocalModelPlaysWithoutSystemSpeech() = runBlocking {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val models = RemoteModelRuntime.manager(context)
        if (!models.state.value.ready) {
            val connection = context.getSystemService(ConnectivityManager::class.java)
            val wifi = connection.getNetworkCapabilities(connection.activeNetwork)
                ?.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) == true
            assumeTrue("Native test will not download 175 MB over cellular", wifi)
            models.retry()
            withTimeout(720_000) {
                while (!models.state.value.ready) {
                    check(models.state.value.phase != ModelDownloadPhase.Failed) { models.state.value.error ?: "Preparation failed" }
                    delay(250)
                }
            }
        }
        assertNotNull(models.readyDirectory())
        val speech = MeloSpeechController(context, models)
        try {
            speech.setPlaybackForeground(true)
            speech.play(93003, "native-test", listOf("The bird flies over the water."), 1f)
            withTimeout(60_000) {
                while (speech.state.value.phase != SpeechPhase.Playing) {
                    check(speech.state.value.phase != SpeechPhase.Error) { speech.state.value.error ?: "Native speech failed" }
                    delay(20)
                }
            }
            assertEquals("en-us", speech.state.value.selectedVoiceId)
            assertTrue(speech.state.value.segments.isNotEmpty())
            withTimeout(10_000) {
                while (speech.state.value.rangeEnd == 0) delay(20)
            }
            speech.togglePause()
            assertEquals(SpeechPhase.Paused, speech.state.value.phase)
            // Exercise several 40 ms progress publications while paused: none
            // may overwrite the control state with an older Playing snapshot.
            repeat(15) {
                delay(40)
                assertEquals(SpeechPhase.Paused, speech.state.value.phase)
            }
            val pausedRange = speech.state.value.rangeEnd
            delay(200)
            assertEquals("Paused text progress must stop", pausedRange, speech.state.value.rangeEnd)
            speech.togglePause()
            withTimeout(25_000) {
                while (speech.state.value.phase != SpeechPhase.Idle) {
                    check(speech.state.value.phase != SpeechPhase.Error) { "Playback failed" }
                    delay(50)
                }
            }
            speech.stop()
            assertTrue(speech.state.value.segments.isEmpty())
        } finally { speech.close() }
    }
}
