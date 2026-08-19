package com.rockhammerlabs.classics.modeldelivery

import com.rockhammerlabs.classics.contracts.ProductId
import com.rockhammerlabs.classics.contracts.ReadingModeId
import com.rockhammerlabs.classics.contracts.ResourcePackId
import com.rockhammerlabs.classics.contracts.SectionId
import com.rockhammerlabs.classics.contracts.UnitId
import java.time.Duration
import java.time.Instant
import java.util.UUID
import kotlinx.serialization.Serializable

@Serializable
data class NarrationConsentKey(
    val resourcePackId: ResourcePackId,
    val modelRelease: String,
    val installedSize: Long,
)

@Serializable
enum class ConsentState {
    NotDecided,
    Deferred,
    WifiApproved,
    CellularApproved,
}

enum class PreparationTrigger {
    AppLaunch,
    ListenIntent,
    SettingsPrepare,
    Resume,
    ;

    val isExplicitUserIntent: Boolean
        get() = this == ListenIntent || this == SettingsPrepare
}

enum class NarrationNetwork { Wifi, Cellular, Offline }

enum class PreparationAction {
    Idle,
    Ready,
    ShowInitialDisclosure,
    StartOrResume,
    PauseForCellularConsent,
    WaitForNetwork,
}

object NarrationPreparationPolicy {
    fun action(
        consent: ConsentState,
        trigger: PreparationTrigger,
        network: NarrationNetwork,
        isReady: Boolean,
    ): PreparationAction {
        if (isReady) return PreparationAction.Ready
        return when (consent) {
            ConsentState.NotDecided,
            ConsentState.Deferred,
            -> if (trigger.isExplicitUserIntent) PreparationAction.ShowInitialDisclosure else PreparationAction.Idle
            ConsentState.WifiApproved -> when (network) {
                NarrationNetwork.Wifi -> PreparationAction.StartOrResume
                NarrationNetwork.Cellular -> PreparationAction.PauseForCellularConsent
                NarrationNetwork.Offline -> PreparationAction.WaitForNetwork
            }
            ConsentState.CellularApproved ->
                if (network == NarrationNetwork.Offline) PreparationAction.WaitForNetwork else PreparationAction.StartOrResume
        }
    }
}

class PendingNarrationRequest private constructor(
    val id: UUID,
    val productId: ProductId,
    val unitId: UnitId,
    val sectionId: SectionId,
    val mode: ReadingModeId,
    val styleId: String,
    val createdAt: Instant,
) {
    fun isValidAt(now: Instant): Boolean {
        val age = Duration.between(createdAt, now)
        return !age.isNegative && age <= TIME_TO_LIVE
    }

    companion object {
        val TIME_TO_LIVE: Duration = Duration.ofMinutes(30)

        fun fromExplicitListen(
            productId: ProductId,
            unitId: UnitId,
            sectionId: SectionId,
            mode: ReadingModeId,
            styleId: String,
            createdAt: Instant = Instant.now(),
            id: UUID = UUID.randomUUID(),
        ) = PendingNarrationRequest(id, productId, unitId, sectionId, mode, styleId, createdAt)
    }
}
