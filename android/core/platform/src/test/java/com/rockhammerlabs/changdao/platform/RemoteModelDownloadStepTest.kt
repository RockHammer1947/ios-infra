package com.rockhammerlabs.changdao.platform

import java.io.ByteArrayInputStream
import java.io.IOException
import java.io.InputStream
import java.security.MessageDigest
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class RemoteModelDownloadStepTest {
    @get:Rule
    val temporaryFolder = TemporaryFolder()

    @Test
    fun `a new step instance resumes at the first unverified chunk`() = runBlocking {
        val first = bytes(1024, 1)
        val second = bytes(512, 2)
        val manifest = manifest(first, second)
        val root = temporaryFolder.newFolder("resume-step")
        val client = FakeClient(first, second)

        assertTrue(
            RemoteModelDownloadStep(
                RemoteModelStore(root, manifest),
                manifest,
                client,
                InMemoryRemoteModelETags(),
            ).run() is RemoteModelDownloadStep.Result.Progressed,
        )
        assertTrue(
            RemoteModelDownloadStep(
                RemoteModelStore(root, manifest),
                manifest,
                client,
                InMemoryRemoteModelETags(),
            ).run() is RemoteModelDownloadStep.Result.Progressed,
        )

        assertEquals(listOf(0L..1023L, 1024L..1535L), client.ranges)
    }

    @Test
    fun `ignored range response clears partial file and fails without automatic full-object retries`() = runBlocking {
        val first = bytes(1024, 3)
        val second = bytes(512, 4)
        val manifest = manifest(first, second)
        val root = temporaryFolder.newFolder("ignored-range")
        val store = RemoteModelStore(root, manifest)
        val etags = InMemoryRemoteModelETags()
        val normal = FakeClient(first, second)
        RemoteModelDownloadStep(store, manifest, normal, etags).run()
        val fullObject = first + second
        val ignoredRange = FakeClient(first, second).apply {
            overrideResponse = RemoteModelHttpResponse(
                statusCode = 200,
                contentLength = fullObject.size.toLong(),
                etag = "\"v1\"",
                body = ByteArrayInputStream(fullObject),
            )
        }

        val result = RemoteModelDownloadStep(store, manifest, ignoredRange, etags).run()

        assertTrue(result is RemoteModelDownloadStep.Result.Failed)
        assertTrue(store.scan().completedChunks.isEmpty())
        assertEquals(0L, store.stagingFile("model.onnx").length())
        assertEquals(1, ignoredRange.ranges.size)
    }

    @Test
    fun `chunk hash failure never advances progress or readiness`() = runBlocking {
        val first = bytes(1024, 5)
        val manifest = manifest(first)
        val store = RemoteModelStore(temporaryFolder.newFolder("bad-download"), manifest)
        val bad = first.copyOf().also { it[0] = (it[0] + 1).toByte() }
        val client = FakeClient(bad)

        val result = RemoteModelDownloadStep(
            store,
            manifest,
            client,
            InMemoryRemoteModelETags(),
        ).run()

        assertTrue(result is RemoteModelDownloadStep.Result.Retry)
        assertEquals(0L, store.scan().downloadedBytes)
        assertFalse(store.isReady())
    }

    @Test
    fun `download does not start without remaining bytes plus safety reserve`() = runBlocking {
        val first = bytes(1024, 6)
        val manifest = manifest(first)
        val store = RemoteModelStore(temporaryFolder.newFolder("low-storage"), manifest)
        val client = FakeClient(first)
        val required = manifest.installedSize + RemoteModelDownloadStep.STORAGE_SAFETY_BYTES

        val result = RemoteModelDownloadStep(
            store = store,
            manifest = manifest,
            client = client,
            etags = InMemoryRemoteModelETags(),
            availableSpaceBytes = { required - 1 },
        ).run()

        assertEquals(
            RemoteModelDownloadStep.Result.InsufficientStorage(
                requiredBytes = required,
                availableBytes = required - 1,
            ),
            result,
        )
        assertTrue(client.ranges.isEmpty())
        assertEquals(0L, store.scan().downloadedBytes)
    }

    @Test
    fun `connection loss while reading a chunk is recoverable and retries from its boundary`() = runBlocking {
        val payload = bytes(1024, 7)
        val manifest = manifest(payload)
        val store = RemoteModelStore(temporaryFolder.newFolder("mid-stream-loss"), manifest)
        val client = FakeClient(payload).apply {
            overrideResponse = RemoteModelHttpResponse(
                statusCode = 206,
                contentRange = "bytes 0-1023/1024",
                contentLength = 1024,
                etag = "\"v1\"",
                body = FailingInputStream(payload, failAfter = 256),
            )
        }

        val result = RemoteModelDownloadStep(
            store,
            manifest,
            client,
            InMemoryRemoteModelETags(),
        ).run()

        assertTrue(result is RemoteModelDownloadStep.Result.Retry)
        assertEquals(0L, store.scan().downloadedBytes)
        assertEquals(0L, store.stagingFile("model.onnx").length())
    }

    @Test
    fun `rate limit response is retryable and preserves retry-after`() = runBlocking {
        val payload = bytes(1024, 8)
        val manifest = manifest(payload)
        val client = FakeClient(payload).apply {
            overrideResponse = RemoteModelHttpResponse(
                statusCode = 429,
                retryAfterMillis = 12_000,
                body = ByteArrayInputStream(ByteArray(0)),
            )
        }

        val result = RemoteModelDownloadStep(
            RemoteModelStore(temporaryFolder.newFolder("rate-limited"), manifest),
            manifest,
            client,
            InMemoryRemoteModelETags(),
        ).run()

        assertEquals(
            RemoteModelDownloadStep.Result.Retry("Remote server asked the app to wait", 12_000),
            result,
        )
    }

    @Test
    fun `large chunk reports throttled in-flight bytes before verification completes`() = runBlocking {
        val payload = bytes(1024 * 1024, 9)
        val manifest = manifest(payload)
        val observed = mutableListOf<Long>()
        var fakeNanos = 0L

        val result = RemoteModelDownloadStep(
            RemoteModelStore(temporaryFolder.newFolder("streaming-progress"), manifest),
            manifest,
            FakeClient(payload),
            InMemoryRemoteModelETags(),
            nanoTime = {
                fakeNanos += 25L * 1_000_000L
                fakeNanos
            },
        ).run { downloadedBytes, totalBytes ->
            assertEquals(manifest.installedSize, totalBytes)
            observed += downloadedBytes
        }

        assertTrue(result is RemoteModelDownloadStep.Result.Progressed)
        assertTrue(observed.any { it in 1 until manifest.installedSize })
        assertTrue("progress must be throttled", observed.size in 2..8)
        assertEquals(manifest.installedSize, observed.last())
    }

    @Test
    fun `slow transfer reports when time threshold is reached before byte threshold`() = runBlocking {
        val payload = bytes(192 * 1024, 10)
        val manifest = manifest(payload)
        val observed = mutableListOf<Long>()
        var fakeNanos = 0L

        val result = RemoteModelDownloadStep(
            RemoteModelStore(temporaryFolder.newFolder("slow-progress"), manifest),
            manifest,
            FakeClient(payload),
            InMemoryRemoteModelETags(),
            nanoTime = {
                fakeNanos += 110L * 1_000_000L
                fakeNanos
            },
        ).run { downloadedBytes, _ ->
            observed += downloadedBytes
        }

        assertTrue(result is RemoteModelDownloadStep.Result.Progressed)
        assertTrue(
            "100 ms must publish progress even before 256 KiB is transferred",
            observed.any { it in 1 until manifest.installedSize },
        )
        assertEquals(manifest.installedSize, observed.last())
    }

    @Test
    fun `fast transfer reports when byte threshold is reached before time threshold`() = runBlocking {
        val payload = bytes(512 * 1024, 11)
        val manifest = manifest(payload)
        val observed = mutableListOf<Long>()
        var fakeNanos = 0L

        val result = RemoteModelDownloadStep(
            RemoteModelStore(temporaryFolder.newFolder("fast-progress"), manifest),
            manifest,
            FakeClient(payload),
            InMemoryRemoteModelETags(),
            nanoTime = {
                fakeNanos += 1L * 1_000_000L
                fakeNanos
            },
        ).run { downloadedBytes, _ ->
            observed += downloadedBytes
        }

        assertTrue(result is RemoteModelDownloadStep.Result.Progressed)
        assertTrue(
            "256 KiB must publish progress even before 100 ms elapses",
            observed.any { it in 256L * 1024L until manifest.installedSize },
        )
        assertEquals(manifest.installedSize, observed.last())
    }

    private class FakeClient(vararg private val payloads: ByteArray) : RemoteModelHttpClient {
        val ranges = mutableListOf<LongRange>()
        var overrideResponse: RemoteModelHttpResponse? = null

        override suspend fun get(
            url: String,
            start: Long,
            endInclusive: Long,
            ifRangeETag: String?,
        ): RemoteModelHttpResponse {
            ranges += start..endInclusive
            overrideResponse?.let { return it }
            val index = ranges.lastIndex.coerceAtMost(payloads.lastIndex)
            val payload = payloads[index]
            val total = payloads.sumOf { it.size }
            return RemoteModelHttpResponse(
                statusCode = 206,
                contentRange = "bytes $start-$endInclusive/$total",
                contentLength = payload.size.toLong(),
                etag = "\"v1\"",
                body = ByteArrayInputStream(payload),
            )
        }
    }

    private class FailingInputStream(
        private val bytes: ByteArray,
        private val failAfter: Int,
    ) : InputStream() {
        private var index = 0

        override fun read(): Int {
            if (index >= failAfter) throw IOException("connection lost")
            return bytes[index++].toInt() and 0xff
        }

        override fun read(buffer: ByteArray, offset: Int, length: Int): Int {
            if (index >= failAfter) throw IOException("connection lost")
            val count = minOf(length, failAfter - index)
            bytes.copyInto(buffer, offset, index, index + count)
            index += count
            return count
        }
    }

    private fun manifest(vararg chunks: ByteArray): RemoteModelManifest {
        var offset = 0L
        val manifestChunks = chunks.map { chunk ->
            RemoteModelManifest.Chunk(offset, chunk.size.toLong(), sha256(chunk)).also {
                offset += chunk.size
            }
        }
        val whole = chunks.fold(ByteArray(0)) { result, chunk -> result + chunk }
        return RemoteModelManifest(
            schemaVersion = 1,
            release = "download-test",
            engine = "melo",
            locale = "en",
            baseURL = "https://models.example.com/test/",
            files = listOf(
                RemoteModelManifest.File(
                    name = "model.onnx",
                    objectKey = "model.onnx",
                    size = whole.size.toLong(),
                    sha256 = sha256(whole),
                    chunks = manifestChunks,
                ),
            ),
            installedSize = whole.size.toLong(),
        ).validated()
    }

    private fun bytes(size: Int, seed: Int): ByteArray =
        ByteArray(size) { ((it * 17 + seed) and 0xff).toByte() }

    private fun sha256(bytes: ByteArray): String =
        MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
}
