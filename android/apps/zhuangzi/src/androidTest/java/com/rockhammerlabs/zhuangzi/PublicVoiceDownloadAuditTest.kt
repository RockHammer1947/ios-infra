package com.rockhammerlabs.zhuangzi

import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.util.Log
import androidx.test.platform.app.InstrumentationRegistry
import com.rockhammerlabs.changdao.platform.*
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withContext
import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Test

/** Opt-in public transfer audit. Never replaces the reader's ready model or clears its data.
 * Run separate instrumentation processes against the same audit root to verify resume.
 */
class PublicVoiceDownloadAuditTest {
    @Test fun canonicalDownloadPersistsAcrossRuns() = runBlocking<Unit> {
        val args = InstrumentationRegistry.getArguments()
        assumeTrue("Explicit opt-in required for public model traffic", args.getString("publicVoiceAudit") == "true")
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val network = context.getSystemService(ConnectivityManager::class.java)
        fun onWifi() = network.getNetworkCapabilities(network.activeNetwork)
            ?.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) == true
        assumeTrue("Public transfer audit is Wi-Fi only", onWifi())
        val manifest = RemoteModelManifestAsset.load(context.assets, RemoteModelManager.MANIFEST_ASSET)
        val root = context.noBackupFilesDir.resolve("launch-public-voice-audit")
        val store = RemoteModelStore(root, manifest)
        val before = store.scan()
        val minimum = args.getString("minimumVerifiedBytes")?.toLong() ?: 0L
        assertTrue("A previous process's verified chunks must survive", before.downloadedBytes >= minimum)
        val budget = (args.getString("chunkBudget")?.toInt() ?: 1).coerceIn(1, 30)
        var requests = 0
        val transport = HttpUrlConnectionRemoteModelClient()
        val client = RemoteModelHttpClient { url, start, end, etag ->
            check(onWifi()) { "Wi-Fi no longer available; retain chunks for the next run" }
            requests++
            Log.i("ZhuangziVoiceAudit", "request=$requests offset=$start end=$end")
            transport.get(url, start, end, etag)
        }
        val step = RemoteModelDownloadStep(store, manifest, client, FileRemoteModelETags(root.resolve("metadata")))
        withContext(Dispatchers.IO) {
            repeat(budget) {
                if (!store.isReady()) {
                    val result = step.run()
                    check(result is RemoteModelDownloadStep.Result.Progressed || result == RemoteModelDownloadStep.Result.Ready) {
                        "Public transfer did not complete a valid chunk: ${result::class.simpleName}"
                    }
                    Log.i("ZhuangziVoiceAudit", "verified=${store.snapshot().downloadedBytes} total=${manifest.installedSize}")
                }
            }
            store.publishIfComplete()
        }
        val after = store.scan()
        assertTrue("This audit must transfer new bytes unless already complete", before.ready || after.downloadedBytes > before.downloadedBytes)
        val reopened = RemoteModelStore(root, manifest).scan()
        assertEquals(after, reopened)
        if (after.ready) {
            assertEquals(manifest.installedSize, after.downloadedBytes)
            assertNotNull(store.readyDirectory())
        }
        Log.i("ZhuangziVoiceAudit", "before=${before.downloadedBytes} after=${after.downloadedBytes} ready=${after.ready} requests=$requests")
    }
}
