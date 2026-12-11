package com.rockhammerlabs.classics.modeldelivery

import com.rockhammerlabs.classics.contracts.ResourcePackId
import org.junit.Assert.assertEquals
import org.junit.Test

class NarrationConsentStoreTest {
    @Test
    fun `consent is scoped to exact resource release and size`() {
        val store = MemoryConsentStore()
        val first = key(release = "v1", bytes = 100)
        val replacement = key(release = "v2", bytes = 120)

        store.set(first, ConsentState.WifiApproved)

        assertEquals(ConsentState.WifiApproved, store.state(first))
        assertEquals(ConsentState.NotDecided, store.state(replacement))
    }

    @Test
    fun `controller persists deferral and cellular approval`() {
        val controller = NarrationConsentController(key(), MemoryConsentStore())

        controller.deferPreparation()
        assertEquals(ConsentState.Deferred, controller.state)
        assertEquals(
            PreparationAction.ShowInitialDisclosure,
            controller.action(PreparationTrigger.ListenIntent, NarrationNetwork.Wifi, isReady = false),
        )

        controller.approveCellular()
        assertEquals(
            PreparationAction.StartOrResume,
            controller.action(PreparationTrigger.Resume, NarrationNetwork.Cellular, isReady = false),
        )
    }

    private fun key(release: String = "v1", bytes: Long = 100) = NarrationConsentKey(
        resourcePackId = ResourcePackId("base-narration"),
        modelRelease = release,
        installedSize = bytes,
    )
}

private class MemoryConsentStore : NarrationConsentStore {
    private val values = mutableMapOf<NarrationConsentKey, ConsentState>()

    override fun state(key: NarrationConsentKey): ConsentState = values[key] ?: ConsentState.NotDecided
    override fun set(key: NarrationConsentKey, state: ConsentState) {
        values[key] = state
    }

    override fun remove(key: NarrationConsentKey) {
        values.remove(key)
    }
}
