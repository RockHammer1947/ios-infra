package com.rockhammerlabs.changdao.ui.screens

import com.rockhammerlabs.changdao.content.ReadingMode
import org.junit.Assert.assertEquals
import org.junit.Test

class ReaderModeSwipeTest {
    @Test
    fun `left swipe selects interpretation`() {
        assertEquals(
            ReadingMode.Interpretation,
            readingModeAfterSwipe(ReadingMode.Text, horizontalDrag = -57f, threshold = 56f),
        )
    }

    @Test
    fun `right swipe selects text`() {
        assertEquals(
            ReadingMode.Text,
            readingModeAfterSwipe(ReadingMode.Interpretation, horizontalDrag = 57f, threshold = 56f),
        )
    }

    @Test
    fun `short swipe keeps the current mode`() {
        assertEquals(
            ReadingMode.Text,
            readingModeAfterSwipe(ReadingMode.Text, horizontalDrag = -55f, threshold = 56f),
        )
        assertEquals(
            ReadingMode.Interpretation,
            readingModeAfterSwipe(ReadingMode.Interpretation, horizontalDrag = 55f, threshold = 56f),
        )
    }
}
