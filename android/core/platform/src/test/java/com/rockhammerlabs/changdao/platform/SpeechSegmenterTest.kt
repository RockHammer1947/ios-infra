package com.rockhammerlabs.changdao.platform

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class SpeechSegmenterTest {
    @Test
    fun `English paragraphs split at sentence boundaries`() {
        assertEquals(
            listOf("The Way begins here.", "It does not end here."),
            SpeechSegmenter.segments(listOf("The Way begins here. It does not end here.")),
        )
    }

    @Test
    fun `long clauses remain bounded for first audio latency`() {
        val long = "The nameless source remains open, " + "quiet and inexhaustible ".repeat(8)
        val segments = SpeechSegmenter.segments(listOf(long))
        assertTrue(segments.size > 1)
        assertTrue(segments.all { it.length <= 120 })
    }

    @Test
    fun `Melo normalization preserves words while replacing unsupported pauses`() {
        assertEquals(
            "Act without forcing, remain centered, and listen to Lao Tzu's words.",
            MeloSpeechText.normalize("Act without forcing; remain centered — and listen to Lao Tzu’s words."),
        )
    }
}
