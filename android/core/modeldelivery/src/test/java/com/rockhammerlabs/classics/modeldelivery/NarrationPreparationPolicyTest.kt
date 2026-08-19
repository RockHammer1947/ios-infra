package com.rockhammerlabs.classics.modeldelivery

import com.rockhammerlabs.classics.contracts.ProductId
import com.rockhammerlabs.classics.contracts.ReadingModeId
import com.rockhammerlabs.classics.contracts.ResourcePackId
import com.rockhammerlabs.classics.contracts.SectionId
import com.rockhammerlabs.classics.contracts.UnitId
import java.time.Instant
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class NarrationPreparationPolicyTest {
    private val key = NarrationConsentKey(ResourcePackId("base-narration"), "melo-en-fp32-v1", 175_420_465)

    @Test
    fun `launch stays idle before consent and after Not Now`() {
        assertEquals(
            PreparationAction.Idle,
            NarrationPreparationPolicy.action(ConsentState.NotDecided, PreparationTrigger.AppLaunch, NarrationNetwork.Wifi, false),
        )
        assertEquals(
            PreparationAction.Idle,
            NarrationPreparationPolicy.action(ConsentState.Deferred, PreparationTrigger.AppLaunch, NarrationNetwork.Wifi, false),
        )
    }

    @Test
    fun `explicit intent discloses on wifi and cellular`() {
        listOf(NarrationNetwork.Wifi, NarrationNetwork.Cellular).forEach { network ->
            assertEquals(
                PreparationAction.ShowInitialDisclosure,
                NarrationPreparationPolicy.action(ConsentState.NotDecided, PreparationTrigger.ListenIntent, network, false),
            )
        }
    }

    @Test
    fun `wifi consent does not authorize cellular`() {
        assertEquals(
            PreparationAction.StartOrResume,
            NarrationPreparationPolicy.action(ConsentState.WifiApproved, PreparationTrigger.Resume, NarrationNetwork.Wifi, false),
        )
        assertEquals(
            PreparationAction.PauseForCellularConsent,
            NarrationPreparationPolicy.action(ConsentState.WifiApproved, PreparationTrigger.Resume, NarrationNetwork.Cellular, false),
        )
    }

    @Test
    fun `release or installed size changes invalidate a consent key`() {
        assertNotEquals(key, key.copy(modelRelease = "melo-en-fp32-v2"))
        assertNotEquals(key, key.copy(installedSize = key.installedSize + 1))
    }

    @Test
    fun `pending narration expires after thirty minutes`() {
        val now = Instant.ofEpochSecond(1_000)
        val pending = PendingNarrationRequest.fromExplicitListen(
            ProductId("zhuangzi"),
            UnitId("zhuangzi.chapter.02"),
            SectionId("zhuangzi.chapter.02.section.butterfly-dream"),
            ReadingModeId.Narration,
            "single-narrator",
            createdAt = now,
        )

        assertTrue(pending.isValidAt(now.plusSeconds(1_799)))
        assertFalse(pending.isValidAt(now.plusSeconds(1_801)))
    }
}
