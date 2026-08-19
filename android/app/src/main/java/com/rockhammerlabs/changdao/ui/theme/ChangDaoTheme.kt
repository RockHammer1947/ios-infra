package com.rockhammerlabs.changdao.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.ColorScheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import com.rockhammerlabs.changdao.platform.AppTheme

private val Ink = Color(0xFF1B1B17)
private val Paper = Color(0xFFF3EFE4)
private val PaperRaised = Color(0xFFFBF8F0)
private val Gold = Color(0xFFA57A39)
private val GoldBright = Color(0xFFC79D56)
private val Night = Color(0xFF171713)
private val NightRaised = Color(0xFF23231E)
private val NightText = Color(0xFFE9E2D3)

private val LightColors = lightColorScheme(
    primary = Gold,
    onPrimary = Color.White,
    primaryContainer = Color(0xFFEAD9B8),
    onPrimaryContainer = Ink,
    background = Paper,
    onBackground = Ink,
    surface = PaperRaised,
    onSurface = Ink,
    surfaceVariant = Color(0xFFE8E1D2),
    onSurfaceVariant = Color(0xFF625D53),
    outline = Color(0xFFC8BEAA),
)

private val DarkColors = darkColorScheme(
    primary = GoldBright,
    onPrimary = Night,
    primaryContainer = Color(0xFF4B3B24),
    onPrimaryContainer = NightText,
    background = Night,
    onBackground = NightText,
    surface = NightRaised,
    onSurface = NightText,
    surfaceVariant = Color(0xFF30302A),
    onSurfaceVariant = Color(0xFFBEB6A8),
    outline = Color(0xFF5B574F),
)

@Composable
fun ChangDaoTheme(theme: AppTheme, content: @Composable () -> Unit) {
    val dark = when (theme) {
        AppTheme.System -> isSystemInDarkTheme()
        AppTheme.Light -> false
        AppTheme.Dark -> true
    }
    MaterialTheme(
        colorScheme = if (dark) DarkColors else LightColors,
        typography = MaterialTheme.typography,
        content = content,
    )
}

val ColorScheme.highlight: Color
    get() = if (background == Night) GoldBright else Color(0xFF8A5E1F)
