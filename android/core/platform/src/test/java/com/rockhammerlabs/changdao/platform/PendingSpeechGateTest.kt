package com.rockhammerlabs.changdao.platform

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class PendingSpeechGateTest {
    @Test
    fun `latest request wins and ready consumes it exactly once`() {
        val gate = PendingSpeechGate<String>()

        gate.replace("chapter-one")
        gate.replace("chapter-two")

        assertEquals("chapter-two", gate.takeWhenReadyIf { it == "chapter-two" })
        assertNull(gate.takeWhenReadyIf { true })
    }

    @Test
    fun `stop or mode change clears pending playback without affecting download`() {
        val gate = PendingSpeechGate<String>()
        gate.replace("preview")

        gate.cancel()

        assertNull(gate.takeWhenReadyIf { true })
    }

    @Test
    fun `ready drops pending playback when foreground or reader context is no longer valid`() {
        val backgrounded = PendingSpeechGate<String>()
        backgrounded.replace("chapter-one-text")

        assertNull(backgrounded.takeWhenReadyIf { false })
        assertNull(backgrounded.takeWhenReadyIf { true })

        val changedMode = PendingSpeechGate<String>()
        changedMode.replace("chapter-one-text")

        assertNull(changedMode.takeWhenReadyIf { it == "chapter-one-interpretation" })
        assertNull(changedMode.takeWhenReadyIf { true })
    }
}
