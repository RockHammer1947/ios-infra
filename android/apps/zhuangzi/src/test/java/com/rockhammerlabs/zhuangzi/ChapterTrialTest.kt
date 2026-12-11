package com.rockhammerlabs.zhuangzi

import org.junit.Assert.*
import org.junit.Test

class ChapterTrialTest {
    @Test fun arbitraryThreeChaptersStayOpen() {
        val ids = listOf(27, 4, 19).map { "zhuangzi.chapter.%02d".format(java.util.Locale.ROOT, it) }
        val trial = ids.fold(ChapterTrial()) { state, id -> state.select(id) }
        assertEquals(0, trial.remaining)
        ids.forEach { assertTrue(trial.canRead(it, false)) }
        assertEquals(trial, trial.select(ids.first()))
        assertEquals(trial, trial.select("zhuangzi.chapter.01"))
        assertFalse(trial.canRead("zhuangzi.chapter.01", false))
        assertTrue(trial.canRead("zhuangzi.chapter.01", true))
        assertFalse(trial.canRead("zhuangzi.chapter.99", true))
        assertEquals(ChapterTrial(), ChapterTrial().select("zhuangzi.chapter.99"))
    }
}
