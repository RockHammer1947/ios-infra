package com.rockhammerlabs.changdao.platform

import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class RemoteModelManifestTest {
    @Test
    fun `production manifest is valid and pins every resumable chunk`() {
        val manifestFile = File(requireNotNull(System.getProperty("user.dir")))
            .resolve("../../../RemoteModels/melo-en-fp32-v1.json")
            .canonicalFile
        val manifest = RemoteModelManifest.decode(manifestFile.readText()).validated()

        assertEquals("melo-en-fp32-v1", manifest.release)
        assertEquals(23, manifest.files.sumOf { it.chunks.size })
        assertEquals(175_420_465L, manifest.installedSize)
    }

    @Test
    fun `valid manifest parses and validates aggregate size`() {
        val manifest = RemoteModelManifest.decode(validJson)

        assertEquals(1, manifest.schemaVersion)
        assertEquals("melo-en-fp32-v1", manifest.release)
        assertEquals(3, manifest.files.size)
        assertEquals(1, manifest.files.first().chunks.size)
        assertEquals(175_420_465L, manifest.installedSize)
        assertEquals(manifest.release, manifest.validated().release)
    }

    @Test
    fun `manifest rejects chunk gap`() {
        val manifest = RemoteModelManifest.decode(
            validJson.replace(
                "\"offset\": 0, \"size\": 170604201",
                "\"offset\": 1, \"size\": 170604201",
            ),
        )

        assertThrows(RemoteModelManifest.ValidationException::class.java) {
            manifest.validated()
        }
    }

    @Test
    fun `manifest rejects unsafe object path`() {
        val manifest = RemoteModelManifest.decode(
            validJson.replace("5f72fbbc4105b008d-model.onnx", "../model.onnx"),
        )

        assertThrows(RemoteModelManifest.ValidationException::class.java) {
            manifest.validated()
        }
    }

    @Test
    fun `manifest rejects invalid digest and mismatched total`() {
        assertThrows(RemoteModelManifest.ValidationException::class.java) {
            RemoteModelManifest.decode(
                validJson.replace(
                    "5f72fbbc4105b008de8141049c0535b7a99a527ddb80fcbc0c0ac8a046997544",
                    "not-a-sha",
                ),
            ).validated()
        }
        assertThrows(RemoteModelManifest.ValidationException::class.java) {
            RemoteModelManifest.decode(
                validJson.replace("\"installedSize\": 175420465", "\"installedSize\": 1"),
            ).validated()
        }
    }

    private val validJson = """
        {
          "schemaVersion": 1,
          "release": "melo-en-fp32-v1",
          "engine": "melo",
          "locale": "en",
          "baseURL": "https://models.rockhammerlabs.com/tts/melo-en/fp32-v1/",
          "files": [
            {
              "name": "model.onnx",
              "object": "5f72fbbc4105b008d-model.onnx",
              "size": 170604201,
              "sha256": "5f72fbbc4105b008de8141049c0535b7a99a527ddb80fcbc0c0ac8a046997544",
              "chunks": [
                {"offset": 0, "size": 170604201, "sha256": "5f72fbbc4105b008de8141049c0535b7a99a527ddb80fcbc0c0ac8a046997544"}
              ]
            },
            {
              "name": "lexicon.txt",
              "object": "d9180223df27dc6a-lexicon.txt",
              "size": 4814824,
              "sha256": "d9180223df27dc6addafbcc2a4236388ebd170d22df89ac7008a24448d37906b",
              "chunks": [
                {"offset": 0, "size": 4814824, "sha256": "d9180223df27dc6addafbcc2a4236388ebd170d22df89ac7008a24448d37906b"}
              ]
            },
            {
              "name": "tokens.txt",
              "object": "96026b19956133d2-tokens.txt",
              "size": 1440,
              "sha256": "96026b19956133d23b7048c0e75466d061f31dea4e848315689259876b531376",
              "chunks": [
                {"offset": 0, "size": 1440, "sha256": "96026b19956133d23b7048c0e75466d061f31dea4e848315689259876b531376"}
              ]
            }
          ],
          "installedSize": 175420465
        }
    """.trimIndent()
}
