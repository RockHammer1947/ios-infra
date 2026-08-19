package com.rockhammerlabs.changdao.platform

import android.content.Context
import androidx.datastore.preferences.core.doublePreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.intPreferencesKey
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.core.stringSetPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

private val Context.readerDataStore by preferencesDataStore(name = "reader_preferences")

enum class AppTheme { System, Light, Dark }

data class ReaderPreferences(
    val bookmarks: Set<Int> = emptySet(),
    val lastChapter: Int = 1,
    val fontScale: Double = 1.0,
    val speechRate: Double = 1.0,
    val theme: AppTheme = AppTheme.System,
    val selectedVoiceId: String? = null,
)

class ReaderPreferencesRepository(context: Context) {
    private val store = context.applicationContext.readerDataStore

    val preferences: Flow<ReaderPreferences> = store.data.map { values ->
        ReaderPreferences(
            bookmarks = values[Keys.Bookmarks].orEmpty().mapNotNull(String::toIntOrNull).toSet(),
            lastChapter = values[Keys.LastChapter] ?: 1,
            fontScale = values[Keys.FontScale] ?: 1.0,
            speechRate = values[Keys.SpeechRate] ?: 1.0,
            theme = values[Keys.Theme]?.let { runCatching { AppTheme.valueOf(it) }.getOrNull() }
                ?: AppTheme.System,
            selectedVoiceId = values[Keys.SelectedVoice],
        )
    }

    suspend fun toggleBookmark(chapterNumber: Int): Boolean {
        var added = false
        store.edit { values ->
            val current = values[Keys.Bookmarks].orEmpty().toMutableSet()
            val key = chapterNumber.toString()
            added = if (key in current) {
                current.remove(key)
                false
            } else {
                current.add(key)
                true
            }
            values[Keys.Bookmarks] = current
        }
        return added
    }

    suspend fun setLastChapter(chapterNumber: Int) {
        store.edit { it[Keys.LastChapter] = chapterNumber.coerceIn(1, 81) }
    }

    suspend fun setFontScale(scale: Double) {
        store.edit { it[Keys.FontScale] = scale.coerceIn(0.85, 1.3) }
    }

    suspend fun setSpeechRate(rate: Double) {
        store.edit { it[Keys.SpeechRate] = rate.coerceIn(0.75, 1.35) }
    }

    suspend fun setTheme(theme: AppTheme) {
        store.edit { it[Keys.Theme] = theme.name }
    }

    suspend fun setSelectedVoice(id: String?) {
        store.edit { values ->
            if (id == null) values.remove(Keys.SelectedVoice) else values[Keys.SelectedVoice] = id
        }
    }

    private object Keys {
        val Bookmarks = stringSetPreferencesKey("bookmarks")
        val LastChapter = intPreferencesKey("last_chapter")
        val FontScale = doublePreferencesKey("font_scale")
        val SpeechRate = doublePreferencesKey("speech_rate")
        val Theme = stringPreferencesKey("theme")
        val SelectedVoice = stringPreferencesKey("tts_voice_en_us")
    }
}
