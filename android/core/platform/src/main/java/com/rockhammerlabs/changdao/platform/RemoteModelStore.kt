package com.rockhammerlabs.changdao.platform

import java.io.File
import java.io.FileInputStream
import java.io.FileOutputStream
import java.io.InputStream
import java.io.RandomAccessFile
import java.nio.file.AtomicMoveNotSupportedException
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.security.MessageDigest

/**
 * Durable, version-scoped storage for a remote model manifest.
 *
 * Chunks are appended to files under staging. A killed process can leave only
 * the final chunk incomplete; [scan] drops that incomplete suffix while keeping
 * every chunk whose exact size and digest are valid. Once all chunk and complete
 * file digests pass, the whole staging directory is renamed into releases. The
 * ready marker therefore becomes visible together with every model file.
 */
class RemoteModelStore(
    private val root: File,
    manifest: RemoteModelManifest,
) {
    val manifest: RemoteModelManifest = manifest.validated()

    data class ChunkKey(val fileName: String, val offset: Long)

    data class Snapshot(
        val completedChunks: Set<ChunkKey>,
        val nextChunk: ChunkKey?,
        val downloadedBytes: Long,
        val ready: Boolean,
    )

    sealed interface CommitResult {
        data object Committed : CommitResult
        data object Reused : CommitResult
        data class Rejected(val reason: String) : CommitResult
    }

    private val stagingDirectory = root.resolve("staging").resolve(this.manifest.release)
    private val releaseDirectory = root.resolve("releases").resolve(this.manifest.release)
    private var cachedSnapshot: Snapshot? = null

    @Synchronized
    fun scan(): Snapshot = scanFresh().also { cachedSnapshot = it }

    @Synchronized
    fun snapshot(): Snapshot = cachedSnapshot ?: scanFresh().also { cachedSnapshot = it }

    @Synchronized
    fun commitChunk(
        fileName: String,
        offset: Long,
        input: InputStream,
        onProgress: (Long) -> Unit = {},
    ): CommitResult {
        val file = manifest.files.firstOrNull { it.name == fileName }
            ?: return CommitResult.Rejected("Unknown model file: $fileName")
        val chunk = file.chunks.firstOrNull { it.offset == offset }
            ?: return CommitResult.Rejected("Unknown chunk at $fileName:$offset")
        val key = ChunkKey(fileName, offset)
        val current = cachedSnapshot ?: scanFresh().also { cachedSnapshot = it }
        if (current.ready || key in current.completedChunks) return CommitResult.Reused
        if (current.nextChunk != key) {
            return CommitResult.Rejected("Chunks must be committed in manifest order")
        }

        val target = stagingFile(fileName)
        target.parentFile?.mkdirs()
        val digest = MessageDigest.getInstance(SHA_256)
        val buffer = ByteArray(IO_BUFFER_BYTES)
        var written = 0L
        RandomAccessFile(target, "rw").use { output ->
            if (output.length() != chunk.offset) {
                return CommitResult.Rejected("Staging length changed before chunk commit")
            }
            output.seek(chunk.offset)
            while (written <= chunk.size) {
                val maximum = minOf(buffer.size.toLong(), chunk.size - written + 1).toInt()
                val count = input.read(buffer, 0, maximum)
                if (count < 0) break
                if (count == 0) continue
                output.write(buffer, 0, count)
                digest.update(buffer, 0, count)
                written += count
                onProgress(written)
            }
            output.fd.sync()
            val actualHash = digest.digest().hex()
            if (written != chunk.size || actualHash != chunk.sha256) {
                output.setLength(chunk.offset)
                output.fd.sync()
                cachedSnapshot = null
                return CommitResult.Rejected(
                    if (written != chunk.size) "Chunk size mismatch" else "Chunk SHA-256 mismatch",
                )
            }
        }

        val completed = LinkedHashSet(current.completedChunks).apply { add(key) }
        cachedSnapshot = snapshotFromCompleted(completed, ready = false)
        return CommitResult.Committed
    }

    @Synchronized
    fun publishIfComplete(): Boolean {
        if (isReady()) {
            cachedSnapshot = completeSnapshot(ready = true)
            return true
        }
        val snapshot = scanFresh()
        cachedSnapshot = snapshot
        if (snapshot.nextChunk != null) return false
        if (!manifest.files.all { file -> validCompleteFile(stagingFile(file.name), file) }) return false

        stagingDirectory.mkdirs()
        writeReadyMarker(stagingDirectory.resolve(READY_MARKER))
        releaseDirectory.parentFile?.mkdirs()
        if (releaseDirectory.exists() && !releaseDirectory.deleteRecursively()) return false
        moveAtomically(stagingDirectory, releaseDirectory)

        val ready = isReady()
        cachedSnapshot = if (ready) completeSnapshot(ready = true) else null
        return ready
    }

    @Synchronized
    fun isReady(): Boolean {
        val marker = readyMarker()
        if (!marker.isFile || runCatching { marker.readText() }.getOrNull() != markerContents()) return false
        return manifest.files.all { file ->
            releaseDirectory.resolve(file.name).let { candidate ->
                candidate.isFile && candidate.length() == file.size
            }
        }
    }

    @Synchronized
    fun resetFile(fileName: String): Boolean {
        if (manifest.files.none { it.name == fileName } || isReady()) return false
        val file = stagingFile(fileName)
        val removed = !file.exists() || file.delete()
        cachedSnapshot = null
        return removed
    }

    fun readyDirectory(): File? = releaseDirectory.takeIf { isReady() }

    fun availableSpaceBytes(): Long {
        root.mkdirs()
        return root.usableSpace
    }

    /** Lightweight launch-time estimate; the worker performs chunk recovery off the UI thread. */
    fun estimatedDownloadedBytes(): Long {
        if (isReady()) return manifest.installedSize
        return manifest.files.sumOf { file ->
            stagingFile(file.name).takeIf(File::isFile)?.length()?.coerceAtMost(file.size) ?: 0L
        }.coerceAtMost(manifest.installedSize)
    }

    fun readyMarker(): File = releaseDirectory.resolve(READY_MARKER)

    internal fun stagingFile(fileName: String): File = stagingDirectory.resolve(fileName)

    private fun scanFresh(): Snapshot {
        if (isReady()) return completeSnapshot(ready = true)
        val completed = linkedSetOf<ChunkKey>()
        manifest.files.forEach { file ->
            val staged = stagingFile(file.name)
            if (!staged.isFile) return@forEach
            RandomAccessFile(staged, "rw").use { input ->
                var validLength = 0L
                for (chunk in file.chunks) {
                    val endExclusive = chunk.offset + chunk.size
                    if (input.length() < endExclusive) {
                        if (input.length() > chunk.offset) {
                            input.setLength(chunk.offset)
                            input.fd.sync()
                        }
                        break
                    }
                    if (sha256(input, chunk.offset, chunk.size) != chunk.sha256) {
                        input.setLength(chunk.offset)
                        input.fd.sync()
                        break
                    }
                    completed += ChunkKey(file.name, chunk.offset)
                    validLength = endExclusive
                }
                if (input.length() > validLength) {
                    input.setLength(validLength)
                    input.fd.sync()
                }
            }
        }
        return snapshotFromCompleted(completed, ready = false)
    }

    private fun snapshotFromCompleted(completed: Set<ChunkKey>, ready: Boolean): Snapshot {
        val next = manifest.files.asSequence().flatMap { file ->
            file.chunks.asSequence().map { chunk -> ChunkKey(file.name, chunk.offset) }
        }.firstOrNull { it !in completed }
        val downloaded = manifest.files.sumOf { file ->
            file.chunks.filter { ChunkKey(file.name, it.offset) in completed }.sumOf { it.size }
        }
        return Snapshot(completed.toSet(), next, downloaded, ready)
    }

    private fun completeSnapshot(ready: Boolean): Snapshot {
        val all = manifest.files.flatMapTo(linkedSetOf()) { file ->
            file.chunks.map { chunk -> ChunkKey(file.name, chunk.offset) }
        }
        return Snapshot(all, null, manifest.installedSize, ready)
    }

    private fun validCompleteFile(candidate: File, expected: RemoteModelManifest.File): Boolean =
        candidate.isFile && candidate.length() == expected.size && sha256(candidate) == expected.sha256

    private fun writeReadyMarker(marker: File) {
        val temporary = marker.resolveSibling("$READY_MARKER.tmp")
        FileOutputStream(temporary).use { output ->
            output.write(markerContents().toByteArray(Charsets.UTF_8))
            output.fd.sync()
        }
        moveAtomically(temporary, marker)
    }

    private fun markerContents(): String = buildString {
        appendLine("remote-model-ready-v1")
        appendLine("release=${manifest.release}")
        appendLine("installedSize=${manifest.installedSize}")
    }

    private fun moveAtomically(source: File, destination: File) {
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

    private fun sha256(file: File): String {
        val digest = MessageDigest.getInstance(SHA_256)
        FileInputStream(file).use { input ->
            val buffer = ByteArray(IO_BUFFER_BYTES)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                if (count > 0) digest.update(buffer, 0, count)
            }
        }
        return digest.digest().hex()
    }

    private fun sha256(file: RandomAccessFile, offset: Long, size: Long): String {
        val digest = MessageDigest.getInstance(SHA_256)
        val buffer = ByteArray(IO_BUFFER_BYTES)
        var remaining = size
        file.seek(offset)
        while (remaining > 0) {
            val count = file.read(buffer, 0, minOf(buffer.size.toLong(), remaining).toInt())
            if (count < 0) return ""
            if (count == 0) continue
            digest.update(buffer, 0, count)
            remaining -= count
        }
        return digest.digest().hex()
    }

    private fun ByteArray.hex(): String = joinToString("") { "%02x".format(it) }

    companion object {
        const val CHUNK_BYTES = 8 * 1024 * 1024
        private const val IO_BUFFER_BYTES = 64 * 1024
        private const val READY_MARKER = ".ready"
        private const val SHA_256 = "SHA-256"
    }
}
