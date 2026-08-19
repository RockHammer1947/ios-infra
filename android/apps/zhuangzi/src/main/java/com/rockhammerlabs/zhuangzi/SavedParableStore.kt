package com.rockhammerlabs.zhuangzi

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

data class SavedParableState(val ids: Set<String> = emptySet()) {
    fun toggling(id: String): SavedParableState =
        copy(ids = if (id in ids) ids - id else ids + id)
}

class SavedParableStore(context: Context) {
    private val preferences = context.applicationContext.getSharedPreferences(
        "zhuangzi-saved",
        Context.MODE_PRIVATE,
    )

    var state by mutableStateOf(
        SavedParableState(preferences.getStringSet(SAVED_IDS, emptySet()).orEmpty().toSet()),
    )
        private set

    fun toggle(parable: ParableSummary) {
        state = state.toggling(parable.id)
        preferences.edit().putStringSet(SAVED_IDS, state.ids).apply()
    }

    companion object {
        private const val SAVED_IDS = "parable-ids"
    }
}
