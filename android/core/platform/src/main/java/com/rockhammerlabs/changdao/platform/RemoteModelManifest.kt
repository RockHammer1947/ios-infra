package com.rockhammerlabs.changdao.platform

import java.net.URI
import kotlinx.serialization.Serializable
import kotlinx.serialization.SerialName
import kotlinx.serialization.json.Json

/** App-signed contract for one immutable remote TTS model release. */
@Serializable
data class RemoteModelManifest(
    val schemaVersion: Int,
    val release: String,
    val engine: String,
    val locale: String,
    val baseURL: String,
    val files: List<File>,
    val installedSize: Long,
) {
    @Serializable
    data class Chunk(
        val offset: Long,
        val size: Long,
        val sha256: String,
    )

    @Serializable
    data class File(
        val name: String,
        @SerialName("object") val objectKey: String,
        val size: Long,
        val sha256: String,
        val chunks: List<Chunk>,
    )

    class ValidationException(message: String) : IllegalArgumentException(message)

    fun validated(): RemoteModelManifest {
        if (schemaVersion != 1) invalid("Unsupported schema: $schemaVersion")
        if (release.isBlank() || engine.isBlank() || locale.isBlank()) invalid("Missing metadata")
        val base = runCatching { URI(baseURL) }.getOrNull()
        if (
            base?.scheme?.lowercase() != "https" || base.host.isNullOrBlank() ||
            base.query != null || base.fragment != null
        ) invalid("baseURL must be an HTTPS origin path")
        if (files.isEmpty()) invalid("Manifest has no files")

        val names = mutableSetOf<String>()
        val objects = mutableSetOf<String>()
        var total = 0L
        files.forEach { file ->
            if (!safeRelativePath(file.name) || !safeRelativePath(file.objectKey)) {
                invalid("Unsafe path: ${file.name}")
            }
            if (!names.add(file.name)) invalid("Duplicate file name: ${file.name}")
            if (!objects.add(file.objectKey)) invalid("Duplicate object: ${file.objectKey}")
            if (file.size <= 0) invalid("Invalid size: ${file.name}")
            if (!Sha256.matches(file.sha256)) invalid("Invalid SHA-256: ${file.name}")

            if (file.chunks.isEmpty()) invalid("Missing chunks: ${file.name}")
            var chunkCursor = 0L
            file.chunks.forEach { chunk ->
                if (
                    chunk.offset != chunkCursor || chunk.size <= 0 ||
                    !Sha256.matches(chunk.sha256) || Long.MAX_VALUE - chunkCursor < chunk.size
                ) invalid("Invalid chunks: ${file.name}")
                chunkCursor += chunk.size
            }
            if (chunkCursor != file.size) invalid("Chunk size mismatch: ${file.name}")
            if (Long.MAX_VALUE - total < file.size) invalid("Installed size overflow")
            total += file.size
        }
        if (installedSize != total) invalid("installedSize $installedSize does not match $total")
        return this
    }

    fun remoteUrl(file: File): URI {
        validated()
        return URI(baseURL).resolve(file.objectKey)
    }

    companion object {
        private val JsonCodec = Json { ignoreUnknownKeys = false }
        private val Sha256 = Regex("^[0-9a-f]{64}$")

        fun decode(json: String): RemoteModelManifest =
            JsonCodec.decodeFromString<RemoteModelManifest>(json)

        private fun safeRelativePath(path: String): Boolean {
            if (
                path.isBlank() || path.startsWith('/') || path.startsWith('~') ||
                '\\' in path || runCatching { URI(path).isAbsolute }.getOrDefault(true)
            ) return false
            return path.split('/').all { it.isNotEmpty() && it != "." && it != ".." }
        }

        private fun invalid(message: String): Nothing = throw ValidationException(message)
    }
}
