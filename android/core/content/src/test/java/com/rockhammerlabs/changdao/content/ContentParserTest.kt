package com.rockhammerlabs.changdao.content

import java.security.MessageDigest
import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ContentParserTest {
    @Test
    fun `shared English edition is complete and aligned`() {
        val manifest = ContentParser.parseManifest(resource("manifest.json"))
        val edition = manifest.edition("en-US")
        val chapters = ContentParser.parseChapters(resource(edition.file)).chapters

        assertEquals(1, manifest.schemaVersion)
        assertEquals(81, chapters.size)
        assertEquals((1..81).toList(), chapters.map(Chapter::number))
        assertTrue(chapters.all { it.original.isNotEmpty() })
        assertTrue(chapters.all { it.original.size == it.vernacular.size })
        assertTrue(chapters.all { it.interpretation.isNotEmpty() })
        assertFalse(chapters.joinToString().contains(Regex("[\\u3400-\\u9fff]")))
    }

    @Test
    fun `manifest hash identifies the exact shared English payload`() {
        val manifest = ContentParser.parseManifest(resource("manifest.json"))
        val edition = manifest.edition("en-US")
        val bytes = resourceBytes(edition.file)
        val digest = MessageDigest.getInstance("SHA-256")
            .digest(bytes)
            .joinToString("") { "%02x".format(it) }

        assertEquals(edition.sha256, digest)
    }

    @Test
    fun `interpretation speech includes the localized quote transition`() {
        val manifest = ContentParser.parseManifest(resource("manifest.json"))
        val edition = manifest.edition("en-US")
        val chapter = ContentParser.parseChapters(resource(edition.file)).chapters.first()
        val speech = chapter.interpretationSpeechLines(edition.speech.quotePrefix)

        assertTrue(speech.any { it.startsWith("The original passage reads: ") })
    }

    private fun resource(path: String): String = resourceBytes(path).toString(Charsets.UTF_8)

    private fun resourceBytes(path: String): ByteArray {
        val root = checkNotNull(System.getProperty("sharedContentDir"))
        return File(root, path).readBytes()
    }
}
