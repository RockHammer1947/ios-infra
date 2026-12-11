package com.rockhammerlabs.zhuangzi

import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance
import org.junit.Assert.assertTrue
import org.junit.Test

class ZhuangziThemeTest {
    private fun contrast(a: Color, b: Color): Float {
        val light = maxOf(a.luminance(), b.luminance())
        val dark = minOf(a.luminance(), b.luminance())
        return (light + 0.05f) / (dark + 0.05f)
    }

    @Test fun darkReaderUsesLegibleButtonsAndNavigation() {
        val scheme = ZhuangziColorScheme
        for ((name, foreground, background) in listOf(
            Triple("reader", scheme.onBackground, scheme.background),
            Triple("inactive navigation", scheme.onSurfaceVariant, scheme.surface),
            Triple("selected navigation", scheme.onSecondaryContainer, scheme.secondaryContainer),
            Triple("play button", scheme.onPrimary, scheme.primary),
        )) {
            val ratio = contrast(foreground, background)
            assertTrue("$name contrast is $ratio; expected at least 4.5:1", ratio >= 4.5f)
        }
    }
}
