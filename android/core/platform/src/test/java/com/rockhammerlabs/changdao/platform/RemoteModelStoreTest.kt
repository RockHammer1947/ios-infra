package com.rockhammerlabs.changdao.platform

import java.io.ByteArrayInputStream
import java.io.File
import java.security.MessageDigest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class RemoteModelStoreTest {
    @get:Rule
    val temporaryFolder = TemporaryFolder()

    @Test
    fun `completed 8 MiB chunk is discovered and reused after restart`() {
        val payload = payload(RemoteModelStore.CHUNK_BYTES, seed = 7)
        val tail = payload(3, seed = 11)
        val manifest = manifest(file("model.onnx", listOf(payload, tail)))
        val root = temporaryFolder.newFolder("restart")
        val first = RemoteModelStore(root, manifest)

        assertEquals(
            RemoteModelStore.CommitResult.Committed,
            first.commitChunk("model.onnx", 0, ByteArrayInputStream(payload)),
        )

        val restarted = RemoteModelStore(root, manifest)
        val snapshot = restarted.scan()
        assertEquals(setOf(RemoteModelStore.ChunkKey("model.onnx", 0)), snapshot.completedChunks)
        assertEquals(RemoteModelStore.ChunkKey("model.onnx", RemoteModelStore.CHUNK_BYTES.toLong()), snapshot.nextChunk)
        assertEquals(
            RemoteModelStore.CommitResult.Reused,
            restarted.commitChunk("model.onnx", 0, ByteArrayInputStream(payload)),
        )
    }

    @Test
    fun `wrong chunk size or hash is rejected without advancing persistent state`() {
        val payload = payload(1024, seed = 1)
        val manifest = manifest(file("tokens.txt", listOf(payload)))
        val store = RemoteModelStore(temporaryFolder.newFolder("bad-chunk"), manifest)

        assertTrue(
            store.commitChunk(
                "tokens.txt",
                0,
                ByteArrayInputStream(payload.copyOf(payload.size - 1)),
            ) is RemoteModelStore.CommitResult.Rejected,
        )
        assertTrue(
            store.commitChunk(
                "tokens.txt",
                0,
                ByteArrayInputStream(payload.copyOf().also { it[0] = (it[0] + 1).toByte() }),
            ) is RemoteModelStore.CommitResult.Rejected,
        )
        assertTrue(store.scan().completedChunks.isEmpty())
        assertEquals(0L, store.stagingFile("tokens.txt").length())
    }

    @Test
    fun `all files publish together and marker is absent before completion`() {
        val model = payload(4096, seed = 2)
        val lexicon = payload(2048, seed = 3)
        val manifest = manifest(
            file("model.onnx", listOf(model)),
            file("lexicon.txt", listOf(lexicon)),
        )
        val store = RemoteModelStore(temporaryFolder.newFolder("publish"), manifest)

        store.commitChunk("model.onnx", 0, ByteArrayInputStream(model))
        assertFalse(store.publishIfComplete())
        assertNull(store.readyDirectory())
        assertFalse(store.readyMarker().exists())

        store.commitChunk("lexicon.txt", 0, ByteArrayInputStream(lexicon))
        assertTrue(store.publishIfComplete())
        assertTrue(store.isReady())
        assertTrue(store.readyMarker().isFile)
        assertTrue(store.readyDirectory()?.resolve("model.onnx")?.isFile == true)
        assertTrue(store.readyDirectory()?.resolve("lexicon.txt")?.isFile == true)
    }

    @Test
    fun `valid chunks with wrong whole-file hash never become ready`() {
        val payload = payload(4096, seed = 4)
        val validFile = file("model.onnx", listOf(payload))
        val manifest = manifest(validFile.copy(sha256 = "0".repeat(64)))
        val store = RemoteModelStore(temporaryFolder.newFolder("whole-hash"), manifest)

        assertEquals(
            RemoteModelStore.CommitResult.Committed,
            store.commitChunk("model.onnx", 0, ByteArrayInputStream(payload)),
        )
        assertFalse(store.publishIfComplete())
        assertFalse(store.isReady())
        assertFalse(store.readyMarker().exists())
    }

    @Test
    fun `ready checks trust the installed marker and sizes instead of rehashing 175 MB`() {
        val payload = payload(4096, seed = 5)
        val manifest = manifest(file("model.onnx", listOf(payload)))
        val store = RemoteModelStore(temporaryFolder.newFolder("light-ready"), manifest)
        store.commitChunk("model.onnx", 0, ByteArrayInputStream(payload))
        assertTrue(store.publishIfComplete())

        val installed = requireNotNull(store.readyDirectory()).resolve("model.onnx")
        installed.writeBytes(payload.copyOf().also { it[0] = (it[0] + 1).toByte() })

        assertEquals(payload.size.toLong(), installed.length())
        assertTrue(store.isReady())
    }

    @Test
    fun `a corrupt old release directory can be replaced after a clean redownload`() {
        val payload = payload(4096, seed = 6)
        val manifest = manifest(file("model.onnx", listOf(payload)))
        val store = RemoteModelStore(temporaryFolder.newFolder("replace-corrupt-release"), manifest)
        val corruptRelease = requireNotNull(store.readyMarker().parentFile)
        corruptRelease.mkdirs()
        corruptRelease.resolve("model.onnx").writeBytes(byteArrayOf(1, 2, 3))
        store.readyMarker().writeText("invalid-marker")
        assertFalse(store.isReady())

        store.commitChunk("model.onnx", 0, ByteArrayInputStream(payload))

        assertTrue(store.publishIfComplete())
        assertTrue(store.isReady())
        assertEquals(payload.size.toLong(), requireNotNull(store.readyDirectory()).resolve("model.onnx").length())
    }

    private fun manifest(vararg files: RemoteModelManifest.File): RemoteModelManifest =
        RemoteModelManifest(
            schemaVersion = 1,
            release = "test-release",
            engine = "melo",
            locale = "en",
            baseURL = "https://models.example.com/test/",
            files = files.toList(),
            installedSize = files.sumOf { it.size },
        ).validated()

    private fun file(name: String, chunks: List<ByteArray>): RemoteModelManifest.File {
        var offset = 0L
        val manifestChunks = chunks.map { bytes ->
            RemoteModelManifest.Chunk(
                offset = offset,
                size = bytes.size.toLong(),
                sha256 = sha256(bytes),
            ).also { offset += bytes.size }
        }
        val complete = ByteArray(offset.toInt())
        var cursor = 0
        chunks.forEach { bytes ->
            bytes.copyInto(complete, cursor)
            cursor += bytes.size
        }
        return RemoteModelManifest.File(
            name = name,
            objectKey = "$name.object",
            size = complete.size.toLong(),
            sha256 = sha256(complete),
            chunks = manifestChunks,
        )
    }

    private fun payload(size: Int, seed: Int): ByteArray =
        ByteArray(size) { index -> ((index * 31 + seed) and 0xff).toByte() }

    private fun sha256(bytes: ByteArray): String =
        MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
}
