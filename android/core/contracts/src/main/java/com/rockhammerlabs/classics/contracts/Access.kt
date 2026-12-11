package com.rockhammerlabs.classics.contracts

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
enum class ReadingModeId {
    @SerialName("story") Story,
    @SerialName("fullText") FullText,
    @SerialName("insight") Insight,
    @SerialName("narration") Narration,
}

@Serializable
data class AccessRange(
    val unitId: UnitId,
    val sectionId: SectionId,
    val startBlockId: BlockId? = null,
    val endBlockId: BlockId? = null,
)

@Serializable
data class AccessGrant(
    val id: AccessGrantId,
    val productId: ProductId,
    val ranges: List<AccessRange>,
    val allowedBlockKinds: Set<ContentBlockKind>,
    val allowedModes: Set<ReadingModeId>,
)

sealed interface EntitlementSnapshot {
    data object Unknown : EntitlementSnapshot
    data class Known(val entitlementIds: Set<EntitlementId>) : EntitlementSnapshot
}

data class AccessContext(
    val productId: ProductId,
    val entitlement: EntitlementSnapshot,
    val activeGrantIds: Set<AccessGrantId> = emptySet(),
)

class AccessAuthorizer(
    val productId: ProductId,
    val fullEntitlementId: EntitlementId,
    grants: List<AccessGrant>,
) {
    private val grantsById = grants.associateBy(AccessGrant::id)

    fun canAccess(
        blockId: BlockId,
        unit: ReadingUnit,
        mode: ReadingModeId,
        context: AccessContext,
    ): Boolean {
        if (context.productId != productId) return false
        val entitlement = context.entitlement as? EntitlementSnapshot.Known ?: return false
        if (fullEntitlementId in entitlement.entitlementIds) return true

        val located = unit.sections.firstNotNullOfOrNull { section ->
            section.blocks.firstOrNull { it.id == blockId }?.let { section to it }
        } ?: return false
        val (section, block) = located
        return context.activeGrantIds.any { grantId ->
            val grant = grantsById[grantId] ?: return@any false
            grant.productId == productId &&
                mode in grant.allowedModes &&
                block.kind in grant.allowedBlockKinds &&
                grant.ranges.any { it.contains(unit, section, block) }
        }
    }

    fun accessState(unit: ReadingUnit, context: AccessContext): UnitAccessState {
        if (context.productId != productId) return UnitAccessState.Unknown
        val entitlement = context.entitlement as? EntitlementSnapshot.Known ?: return UnitAccessState.Unknown
        if (fullEntitlementId in entitlement.entitlementIds) return UnitAccessState.Unlocked
        val blocks = unit.sections.flatMap(ReadingSection::blocks)
        if (blocks.isEmpty()) return UnitAccessState.Locked
        val accessible = blocks.count { block ->
            canAccess(block.id, unit, block.kind.defaultReadingMode(), context)
        }
        return when {
            accessible == blocks.size -> UnitAccessState.Unlocked
            accessible > 0 -> UnitAccessState.PartiallyUnlocked
            else -> UnitAccessState.Locked
        }
    }
}

private fun AccessRange.contains(
    unit: ReadingUnit,
    section: ReadingSection,
    block: ContentBlock,
): Boolean {
    if (unitId != unit.id || sectionId != section.id) return false
    if (startBlockId == null && endBlockId == null) return true
    if (startBlockId == null || endBlockId == null) return false
    val start = section.blocks.firstOrNull { it.id == startBlockId } ?: return false
    val end = section.blocks.firstOrNull { it.id == endBlockId } ?: return false
    return block.ordinal in start.ordinal..end.ordinal
}

private fun ContentBlockKind.defaultReadingMode(): ReadingModeId = when (this) {
    ContentBlockKind.Insight, ContentBlockKind.ReflectionPrompt -> ReadingModeId.Insight
    ContentBlockKind.Original -> ReadingModeId.FullText
    else -> ReadingModeId.Story
}
