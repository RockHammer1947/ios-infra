package com.rockhammerlabs.classics.contracts

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ProductContractsTest {
    @Test
    fun `product analytics uses closed coarse buckets`() {
        val event = ProductAnalyticsEvent.readingSession(
            unitId = UnitId("zhuangzi.chapter.02"),
            mode = ReadingModeId.Story,
            activeSeconds = 187,
            completionFraction = 0.62,
        )

        assertEquals(AnalyticsDurationBucket.TwoToTenMinutes, event.duration)
        assertEquals(AnalyticsCompletionBucket.Half, event.completion)
    }

    private val productId = ProductId("zhuangzi")
    private val entitlementId = EntitlementId("zhuangzi-full-access")
    private val grantId = AccessGrantId("zhuangzi.free.butterfly-dream")

    @Test
    fun `stable identifiers encode as plain JSON strings`() {
        val encoded = Json.encodeToString(ProductId.serializer(), productId)

        assertEquals("\"zhuangzi\"", encoded)
        assertEquals(productId, Json.decodeFromString(ProductId.serializer(), encoded))
    }

    @Test
    fun `unknown entitlement and cross-product access fail closed`() {
        val fixture = fixture()

        assertFalse(
            fixture.authorizer.canAccess(
                fixture.translation.id,
                fixture.unit,
                ReadingModeId.Story,
                AccessContext(productId, EntitlementSnapshot.Unknown),
            ),
        )
        assertFalse(
            fixture.authorizer.canAccess(
                fixture.translation.id,
                fixture.unit,
                ReadingModeId.Story,
                AccessContext(ProductId("changdao"), EntitlementSnapshot.Known(emptySet()), setOf(grantId)),
            ),
        )
    }

    @Test
    fun `free grant exposes only its declared block range and mode`() {
        val fixture = fixture()
        val context = AccessContext(productId, EntitlementSnapshot.Known(emptySet()), setOf(grantId))

        assertTrue(
            fixture.authorizer.canAccess(
                fixture.translation.id,
                fixture.unit,
                ReadingModeId.Story,
                context,
            ),
        )
        assertFalse(
            fixture.authorizer.canAccess(
                fixture.original.id,
                fixture.unit,
                ReadingModeId.FullText,
                context,
            ),
        )
    }

    @Test
    fun `full entitlement unlocks all content`() {
        val fixture = fixture()
        val context = AccessContext(productId, EntitlementSnapshot.Known(setOf(entitlementId)))

        assertTrue(
            fixture.authorizer.canAccess(
                fixture.original.id,
                fixture.unit,
                ReadingModeId.FullText,
                context,
            ),
        )
    }

    @Test
    fun `reading recovery prefers anchor then quote then section start`() {
        val fixture = fixture()
        val saved = ReadingPosition(
            productId = productId,
            unitId = fixture.unit.id,
            sectionId = fixture.unit.sections.first().id,
            blockId = BlockId("zhuangzi.old.block"),
            semanticAnchorId = fixture.translation.semanticAnchorId,
            tokenOrCharacterOffset = 5,
            quoteHash = "quote-hash",
            contentRevision = "v1",
        )
        val resolver = ReadingPositionResolver()

        assertEquals(fixture.translation.id, resolver.resolve(saved, fixture.unit)?.blockId)

        val quoteBlock = fixture.translation.copy(
            id = BlockId("zhuangzi.quote.block"),
            semanticAnchorId = SemanticAnchorId("zhuangzi.anchor.changed"),
        )
        assertEquals(
            quoteBlock.id,
            resolver.resolve(saved, fixture.unit.copy(sections = listOf(fixture.unit.sections.first().copy(blocks = listOf(quoteBlock)))))?.blockId,
        )

        val sectionBlock = quoteBlock.copy(id = BlockId("zhuangzi.section.start"), quoteHash = "different")
        assertEquals(
            sectionBlock.id,
            resolver.resolve(saved, fixture.unit.copy(sections = listOf(fixture.unit.sections.first().copy(blocks = listOf(sectionBlock)))))?.blockId,
        )
    }

    private fun fixture(): Fixture {
        val unitId = UnitId("zhuangzi.chapter.02")
        val sectionId = SectionId("zhuangzi.chapter.02.section.butterfly-dream")
        val translation = ContentBlock(
            id = BlockId("zhuangzi.chapter.02.section.butterfly-dream.block.translation"),
            ordinal = 1,
            kind = ContentBlockKind.Translation,
            text = "Once Zhuang Zhou dreamed he was a butterfly.",
            semanticAnchorId = SemanticAnchorId("zhuangzi.anchor.butterfly.01"),
            quoteHash = "quote-hash",
        )
        val original = ContentBlock(
            id = BlockId("zhuangzi.chapter.02.section.butterfly-dream.block.original"),
            ordinal = 2,
            kind = ContentBlockKind.Original,
            text = "昔者庄周梦为胡蝶。",
            semanticAnchorId = translation.semanticAnchorId,
        )
        val unit = ReadingUnit(
            id = unitId,
            divisionId = DivisionId("zhuangzi.division.inner"),
            ordinal = 2,
            title = "The Equality of Things",
            synopsis = "Development fixture",
            estimatedDurationSeconds = 600,
            contentRevision = "draft-0",
            sections = listOf(ReadingSection(sectionId, 1, "The Butterfly Dream", listOf(translation, original))),
        )
        val grant = AccessGrant(
            id = grantId,
            productId = productId,
            ranges = listOf(AccessRange(unitId, sectionId, translation.id, translation.id)),
            allowedBlockKinds = setOf(ContentBlockKind.Translation),
            allowedModes = setOf(ReadingModeId.Story, ReadingModeId.Narration),
        )
        return Fixture(
            unit,
            translation,
            original,
            AccessAuthorizer(productId, entitlementId, listOf(grant)),
        )
    }

    private data class Fixture(
        val unit: ReadingUnit,
        val translation: ContentBlock,
        val original: ContentBlock,
        val authorizer: AccessAuthorizer,
    )
}
