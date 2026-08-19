package com.rockhammerlabs.changdao.platform

import java.io.ByteArrayInputStream
import java.io.Closeable
import java.io.File
import java.io.FileOutputStream
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.URL
import java.nio.file.AtomicMoveNotSupportedException
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.security.MessageDigest
import java.time.ZonedDateTime
import java.time.format.DateTimeFormatter
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

class RemoteModelHttpResponse(
    val statusCode: Int,
    val contentRange: String? = null,
    val contentLength: Long? = null,
    val etag: String? = null,
    val retryAfterMillis: Long? = null,
    val body: InputStream,
    private val onClose: () -> Unit = {},
) : Closeable {
    override fun close() {
        runCatching { body.close() }
        onClose()
    }
}

fun interface RemoteModelHttpClient {
    suspend fun get(
        url: String,
        start: Long,
        endInclusive: Long,
        ifRangeETag: String?,
    ): RemoteModelHttpResponse
}

class HttpUrlConnectionRemoteModelClient : RemoteModelHttpClient {
    override suspend fun get(
        url: String,
        start: Long,
        endInclusive: Long,
        ifRangeETag: String?,
    ): RemoteModelHttpResponse = withContext(Dispatchers.IO) {
        val connection = URL(url).openConnection() as HttpURLConnection
        connection.connectTimeout = CONNECT_TIMEOUT_MS
        connection.readTimeout = READ_TIMEOUT_MS
        connection.useCaches = false
        connection.setRequestProperty("Accept-Encoding", "identity")
        connection.setRequestProperty("Range", "bytes=$start-$endInclusive")
        ifRangeETag?.let { connection.setRequestProperty("If-Range", it) }
        connection.connect()
        val status = connection.responseCode
        val stream = if (status in 200..299) {
            connection.inputStream
        } else {
            connection.errorStream ?: ByteArrayInputStream(ByteArray(0))
        }
        RemoteModelHttpResponse(
            statusCode = status,
            contentRange = connection.getHeaderField("Content-Range"),
            contentLength = connection.getHeaderFieldLong("Content-Length", -1).takeIf { it >= 0 },
            etag = connection.getHeaderField("ETag"),
            retryAfterMillis = parseRetryAfterMillis(connection.getHeaderField("Retry-After")),
            body = stream,
            onClose = connection::disconnect,
        )
    }

    private companion object {
        const val CONNECT_TIMEOUT_MS = 30_000
        const val READ_TIMEOUT_MS = 60_000

        fun parseRetryAfterMillis(value: String?): Long? {
            val raw = value?.trim()?.takeIf(String::isNotEmpty) ?: return null
            raw.toLongOrNull()?.takeIf { it >= 0 }?.let { seconds ->
                return seconds.coerceAtMost(Long.MAX_VALUE / 1_000L) * 1_000L
            }
            return runCatching {
                (ZonedDateTime.parse(raw, DateTimeFormatter.RFC_1123_DATE_TIME).toInstant().toEpochMilli() -
                    System.currentTimeMillis()).coerceAtLeast(0L)
            }.getOrNull()
        }
    }
}

interface RemoteModelETags {
    fun get(fileName: String): String?
    fun put(fileName: String, etag: String)
    fun clear(fileName: String)
}

class InMemoryRemoteModelETags : RemoteModelETags {
    private val values = mutableMapOf<String, String>()

    override fun get(fileName: String): String? = synchronized(values) { values[fileName] }

    override fun put(fileName: String, etag: String) {
        synchronized(values) { values[fileName] = etag }
    }

    override fun clear(fileName: String) {
        synchronized(values) { values.remove(fileName) }
    }
}

class FileRemoteModelETags(private val directory: File) : RemoteModelETags {
    override fun get(fileName: String): String? = runCatching {
        file(fileName).takeIf(File::isFile)?.readText()
    }.getOrNull()

    override fun put(fileName: String, etag: String) {
        directory.mkdirs()
        val destination = file(fileName)
        val temporary = destination.resolveSibling("${destination.name}.tmp")
        FileOutputStream(temporary).use { output ->
            output.write(etag.toByteArray(Charsets.UTF_8))
            output.fd.sync()
        }
        move(temporary, destination)
    }

    override fun clear(fileName: String) {
        file(fileName).delete()
    }

    private fun file(fileName: String): File {
        val digest = MessageDigest.getInstance("SHA-256")
            .digest(fileName.toByteArray(Charsets.UTF_8))
            .joinToString("") { "%02x".format(it) }
        return directory.resolve("$digest.etag")
    }

    private fun move(source: File, destination: File) {
        try {
            Files.move(
                source.toPath(),
                destination.toPath(),
                StandardCopyOption.ATOMIC_MOVE,
                StandardCopyOption.REPLACE_EXISTING,
            )
        } catch (_: AtomicMoveNotSupportedException) {
            Files.move(source.toPath(), destination.toPath(), StandardCopyOption.REPLACE_EXISTING)
        }
    }
}

class RemoteModelDownloadStep(
    private val store: RemoteModelStore,
    private val manifest: RemoteModelManifest,
    private val client: RemoteModelHttpClient,
    private val etags: RemoteModelETags,
    private val availableSpaceBytes: () -> Long = store::availableSpaceBytes,
    private val nanoTime: () -> Long = System::nanoTime,
) {
    sealed interface Result {
        data class Progressed(val downloadedBytes: Long, val totalBytes: Long) : Result
        data object Ready : Result
        data class Retry(val reason: String, val retryAfterMillis: Long? = null) : Result
        data class Failed(val reason: String) : Result
        data class InsufficientStorage(val requiredBytes: Long, val availableBytes: Long) : Result
    }

    suspend fun run(onProgress: (downloadedBytes: Long, totalBytes: Long) -> Unit = { _, _ -> }): Result {
        val snapshot = store.snapshot()
        if (snapshot.ready) return Result.Ready
        val key = snapshot.nextChunk
        if (key == null) {
            return if (store.publishIfComplete()) Result.Ready else Result.Failed("Model integrity verification failed")
        }
        val remainingBytes = (manifest.installedSize - snapshot.downloadedBytes).coerceAtLeast(0)
        val requiredBytes = remainingBytes + STORAGE_SAFETY_BYTES
        val availableBytes = availableSpaceBytes().coerceAtLeast(0)
        if (availableBytes < requiredBytes) {
            return Result.InsufficientStorage(requiredBytes, availableBytes)
        }
        val file = manifest.files.first { it.name == key.fileName }
        val chunk = file.chunks.first { it.offset == key.offset }
        val storedETag = etags.get(file.name)
        val response = try {
            client.get(
                url = manifest.remoteUrl(file).toString(),
                start = chunk.offset,
                endInclusive = chunk.offset + chunk.size - 1,
                ifRangeETag = storedETag,
            )
        } catch (error: CancellationException) {
            throw error
        } catch (error: Exception) {
            return Result.Retry(error.message ?: "Network request failed")
        }

        response.use { remote ->
            val decision = RemoteModelHttpRange.decide(
                RemoteModelHttpRange.Request(
                    localBytes = chunk.offset,
                    totalBytes = file.size,
                    requestedEndInclusive = chunk.offset + chunk.size - 1,
                    ifRangeETag = storedETag,
                ),
                RemoteModelHttpRange.Response(
                    statusCode = remote.statusCode,
                    contentRange = remote.contentRange,
                    contentLength = remote.contentLength,
                    etag = remote.etag,
                ),
            )
            return when (decision) {
                is RemoteModelHttpRange.Decision.Append,
                is RemoteModelHttpRange.Decision.WriteFresh,
                -> commit(file, chunk, remote, snapshot.downloadedBytes, onProgress)

                is RemoteModelHttpRange.Decision.Reset -> {
                    store.resetFile(file.name)
                    etags.clear(file.name)
                    if (remote.statusCode == 200) {
                        Result.Failed("The download server did not honor byte ranges")
                    } else {
                        Result.Retry(decision.reason)
                    }
                }
                RemoteModelHttpRange.Decision.VerifyComplete -> {
                    if (store.publishIfComplete()) Result.Ready else Result.Retry("Local file requires verification")
                }
                is RemoteModelHttpRange.Decision.Retry -> Result.Retry(decision.reason, remote.retryAfterMillis)
                is RemoteModelHttpRange.Decision.InvalidResponse -> {
                    // A successful response that violates Range semantics is never
                    // committed. A full 200 is surfaced for manual retry instead of
                    // risking repeated downloads of the whole 170 MB object.
                    if (remote.statusCode == 200) {
                        store.resetFile(file.name)
                        etags.clear(file.name)
                        Result.Failed("The download server did not honor byte ranges")
                    } else if (remote.statusCode in 200..299 || remote.statusCode == 416) {
                        Result.Retry(decision.reason)
                    } else {
                        Result.Failed(decision.reason)
                    }
                }
            }
        }
    }

    companion object {
        const val STORAGE_SAFETY_BYTES: Long = 64L * 1024L * 1024L
        private const val PROGRESS_INTERVAL_BYTES = 256L * 1024L
        private const val PROGRESS_INTERVAL_NANOS = 100L * 1_000_000L
    }

    private fun commit(
        file: RemoteModelManifest.File,
        chunk: RemoteModelManifest.Chunk,
        response: RemoteModelHttpResponse,
        verifiedBytes: Long,
        onProgress: (downloadedBytes: Long, totalBytes: Long) -> Unit,
    ): Result {
        val reporter = TransferProgressReporter(
            verifiedBytes = verifiedBytes,
            chunkBytes = chunk.size,
            totalBytes = manifest.installedSize,
            publish = onProgress,
            nanoTime = nanoTime,
        )
        return try {
            when (
                val committed = store.commitChunk(file.name, chunk.offset, response.body) { currentChunkBytes ->
                    reporter.report(currentChunkBytes)
                }
            ) {
                RemoteModelStore.CommitResult.Committed,
                RemoteModelStore.CommitResult.Reused,
                -> {
                    response.etag?.let { etags.put(file.name, it) }
                    val snapshot = store.snapshot()
                    Result.Progressed(snapshot.downloadedBytes, manifest.installedSize)
                }
                is RemoteModelStore.CommitResult.Rejected -> Result.Retry(committed.reason)
            }
        } catch (error: CancellationException) {
            throw error
        } catch (error: Exception) {
            // A killed socket can leave only the current chunk incomplete. A
            // recovery scan truncates that suffix while preserving verified chunks.
            runCatching { store.scan() }
            Result.Retry(error.message ?: "The chunk transfer was interrupted")
        }
    }

    private class TransferProgressReporter(
        private val verifiedBytes: Long,
        private val chunkBytes: Long,
        private val totalBytes: Long,
        private val publish: (Long, Long) -> Unit,
        private val nanoTime: () -> Long,
    ) {
        private var lastBytes = 0L
        private var lastNanos = nanoTime()

        fun report(currentChunkBytes: Long) {
            val now = nanoTime()
            val enoughBytes = currentChunkBytes - lastBytes >= PROGRESS_INTERVAL_BYTES
            val enoughTime = now - lastNanos >= PROGRESS_INTERVAL_NANOS
            if ((!enoughBytes && !enoughTime) && currentChunkBytes < chunkBytes) return
            lastBytes = currentChunkBytes
            lastNanos = now
            runCatching {
                publish((verifiedBytes + currentChunkBytes).coerceAtMost(totalBytes), totalBytes)
            }
        }
    }
}
