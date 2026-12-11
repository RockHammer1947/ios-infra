package com.rockhammerlabs.classics.contracts

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class WorkDescriptor(
    val productId: ProductId,
    val id: WorkId,
    val title: String,
    val defaultLocale: String,
    val contentRevision: String,
)

@Serializable
data class Division(
    val id: DivisionId,
    val workId: WorkId,
    val ordinal: Int,
    val title: String,
)

@Serializable
enum class ContentBlockKind {
    @SerialName("translation") Translation,
    @SerialName("original") Original,
    @SerialName("insight") Insight,
    @SerialName("dialogue") Dialogue,
    @SerialName("quotation") Quotation,
    @SerialName("context") Context,
    @SerialName("glossary") Glossary,
    @SerialName("reflectionPrompt") ReflectionPrompt,
    @SerialName("illustration") Illustration,
}

@Serializable
data class ContentBlock(
    val id: BlockId,
    val ordinal: Int,
    val kind: ContentBlockKind,
    val text: String,
    val semanticAnchorId: SemanticAnchorId,
    val quoteHash: String? = null,
)

@Serializable
data class ReadingSection(
    val id: SectionId,
    val ordinal: Int,
    val title: String,
    val blocks: List<ContentBlock>,
)

@Serializable
data class ReadingUnit(
    val id: UnitId,
    val divisionId: DivisionId,
    val ordinal: Int,
    val title: String,
    val synopsis: String,
    val estimatedDurationSeconds: Int,
    val contentRevision: String = "",
    val sections: List<ReadingSection>,
)

@Serializable
enum class UnitAccessState {
    @SerialName("unlocked") Unlocked,
    @SerialName("partiallyUnlocked") PartiallyUnlocked,
    @SerialName("locked") Locked,
    @SerialName("unknown") Unknown,
}

/** Directory payload. Protected sections and blocks are intentionally absent. */
@Serializable
data class AuthorizedReadingUnitSummary(
    val id: UnitId,
    val divisionId: DivisionId,
    val ordinal: Int,
    val title: String,
    val synopsis: String,
    val estimatedDurationSeconds: Int,
    val accessState: UnitAccessState,
)
