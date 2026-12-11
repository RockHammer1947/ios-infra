package com.rockhammerlabs.classics.contracts

import kotlinx.serialization.Serializable

@Serializable
data class ReadingPosition(
    val productId: ProductId,
    val unitId: UnitId,
    val sectionId: SectionId,
    val blockId: BlockId? = null,
    val semanticAnchorId: SemanticAnchorId,
    val tokenOrCharacterOffset: Int? = null,
    val quoteHash: String? = null,
    val contentRevision: String,
)

@Serializable
data class ReadingProgress(
    val productId: ProductId,
    val unitId: UnitId,
    val lastPosition: ReadingPosition?,
    val highestFraction: Double,
    val completedSectionIds: Set<SectionId>,
    val readCount: Int,
    val listenSeconds: Int,
    val contentRevision: String,
) {
    init {
        require(highestFraction in 0.0..1.0)
        require(readCount >= 0)
        require(listenSeconds >= 0)
    }
}

class ReadingPositionResolver {
    fun resolve(position: ReadingPosition, unit: ReadingUnit): ReadingPosition? {
        if (unit.id != position.unitId) return null
        val sections = unit.sections.sortedBy(ReadingSection::ordinal)

        val anchorMatch = sections
            .sortedWith(compareBy<ReadingSection> { it.id != position.sectionId }.thenBy(ReadingSection::ordinal))
            .firstNotNullOfOrNull { section ->
                section.blocks.sortedBy(ContentBlock::ordinal)
                    .firstOrNull { it.semanticAnchorId == position.semanticAnchorId }
                    ?.let { section to it }
            }
        if (anchorMatch != null) return recovered(position, unit, anchorMatch.first, anchorMatch.second)

        val preferredSection = sections.firstOrNull { it.id == position.sectionId }
        val quoteMatch = position.quoteHash?.let { quoteHash ->
            preferredSection?.blocks?.sortedBy(ContentBlock::ordinal)?.firstOrNull { it.quoteHash == quoteHash }
        }
        if (preferredSection != null && quoteMatch != null) {
            return recovered(position, unit, preferredSection, quoteMatch)
        }

        preferredSection?.blocks?.minByOrNull(ContentBlock::ordinal)?.let {
            return recovered(position, unit, preferredSection, it)
        }
        val firstSection = sections.firstOrNull() ?: return null
        val firstBlock = firstSection.blocks.minByOrNull(ContentBlock::ordinal) ?: return null
        return recovered(position, unit, firstSection, firstBlock)
    }

    private fun recovered(
        old: ReadingPosition,
        unit: ReadingUnit,
        section: ReadingSection,
        block: ContentBlock,
    ) = ReadingPosition(
        productId = old.productId,
        unitId = unit.id,
        sectionId = section.id,
        blockId = block.id,
        semanticAnchorId = block.semanticAnchorId,
        tokenOrCharacterOffset = old.tokenOrCharacterOffset,
        quoteHash = block.quoteHash,
        contentRevision = unit.contentRevision.ifEmpty { old.contentRevision },
    )
}
