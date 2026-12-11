package com.rockhammerlabs.classics.modeldelivery

import android.content.SharedPreferences

interface NarrationConsentStore {
    fun state(key: NarrationConsentKey): ConsentState
    fun set(key: NarrationConsentKey, state: ConsentState)
    fun remove(key: NarrationConsentKey)
}

class SharedPreferencesNarrationConsentStore(
    private val preferences: SharedPreferences,
    private val namespace: String,
) : NarrationConsentStore {
    override fun state(key: NarrationConsentKey): ConsentState =
        preferences.getString(storageKey(key), null)
            ?.let { raw -> ConsentState.entries.firstOrNull { it.name == raw } }
            ?: ConsentState.NotDecided

    override fun set(key: NarrationConsentKey, state: ConsentState) {
        preferences.edit().putString(storageKey(key), state.name).apply()
    }

    override fun remove(key: NarrationConsentKey) {
        preferences.edit().remove(storageKey(key)).apply()
    }

    private fun storageKey(key: NarrationConsentKey): String = listOf(
        namespace,
        "narration-consent",
        key.resourcePackId.rawValue,
        key.modelRelease,
        key.installedSize.toString(),
    ).joinToString(".")
}

class NarrationConsentController(
    val key: NarrationConsentKey,
    private val store: NarrationConsentStore,
) {
    val state: ConsentState
        get() = store.state(key)

    fun action(
        trigger: PreparationTrigger,
        network: NarrationNetwork,
        isReady: Boolean,
    ): PreparationAction = NarrationPreparationPolicy.action(state, trigger, network, isReady)

    fun approveWifi() = store.set(key, ConsentState.WifiApproved)
    fun approveCellular() = store.set(key, ConsentState.CellularApproved)
    fun deferPreparation() = store.set(key, ConsentState.Deferred)
    fun reset() = store.remove(key)
}
