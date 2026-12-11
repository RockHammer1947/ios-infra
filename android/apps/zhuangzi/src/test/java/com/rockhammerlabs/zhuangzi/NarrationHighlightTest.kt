package com.rockhammerlabs.zhuangzi

import org.junit.Assert.*
import org.junit.Test
import com.rockhammerlabs.changdao.platform.SpeechSegmenter

class NarrationHighlightTest {
    @Test fun repeatedTextBelongsOnlyToItsOwnLine() {
        val lines = listOf("A bird.", "A bird.", "The end.")
        assertEquals(0, NarrationHighlight.prefix(lines, 1, 0, 4))
        assertEquals(4, NarrationHighlight.prefix(lines, 0, 0, 4))
        assertEquals(7, NarrationHighlight.prefix(lines, 0, 1, 0))
        assertEquals(4, NarrationHighlight.prefix(lines, 1, 1, 4))
        assertEquals(0, NarrationHighlight.prefix(lines, 2, 1, 4))
    }
    @Test fun completedSentencesStayHighlightedAndOutOfRangeIsSafe() {
        val lines = listOf("Here is the first sentence. Here is the second sentence.")
        val segments = SpeechSegmenter.segments(lines)
        assertTrue(segments.size >= 2)
        assertEquals(lines[0].indexOf(segments[1]), NarrationHighlight.prefix(lines, 0, 1, 0))
        assertEquals(lines[0].length, NarrationHighlight.prefix(lines, 0, segments.size, 0))
        assertEquals(0, NarrationHighlight.prefix(lines, 9, 1, 99))
    }
}
