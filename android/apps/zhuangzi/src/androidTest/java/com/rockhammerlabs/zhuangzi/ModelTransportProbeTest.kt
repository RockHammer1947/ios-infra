package com.rockhammerlabs.zhuangzi

import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.os.SystemClock
import android.util.Log
import androidx.test.platform.app.InstrumentationRegistry
import com.rockhammerlabs.changdao.platform.HttpUrlConnectionRemoteModelClient
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withContext
import org.junit.Assert.assertEquals
import org.junit.Assume.assumeTrue
import org.junit.Test

/** Small, read-only network diagnostic; never installs or marks a model ready. */
class ModelTransportProbeTest {
    @Test fun canonicalRangeTransfersOnDevice() = runBlocking<Unit> {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val network = context.getSystemService(ConnectivityManager::class.java)
        assumeTrue("Probe uses Wi-Fi only", network.getNetworkCapabilities(network.activeNetwork)
            ?.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) == true)
        val start = 8_388_608L
        val length = 262_144L
        val began = SystemClock.elapsedRealtime()
        val response = HttpUrlConnectionRemoteModelClient().get(
            "https://models.rockhammerlabs.com/tts/melo-en/fp32-v1/5f72fbbc4105b008d-model.onnx",
            start, start + length - 1, null,
        )
        response.use {
            assertEquals(206, it.statusCode)
            assertEquals(length, it.contentLength)
            assertEquals("bytes $start-${start + length - 1}/170604201", it.contentRange)
            val bytes = withContext(Dispatchers.IO) {
                val buffer = ByteArray(16_384)
                var count = 0L
                while (true) {
                    val read = it.body.read(buffer)
                    if (read < 0) break
                    count += read
                }
                count
            }
            assertEquals(length, bytes)
            Log.i("ZhuangziTransportProbe", "bytes=$bytes elapsed_ms=${SystemClock.elapsedRealtime() - began}")
        }
    }
}
