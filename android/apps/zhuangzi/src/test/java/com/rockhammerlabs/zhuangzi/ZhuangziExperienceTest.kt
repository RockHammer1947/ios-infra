package com.rockhammerlabs.zhuangzi

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ZhuangziExperienceTest {
    @Test
    fun `saved state toggles stable parable identifiers`() {
        val parable = DevelopmentCatalog.featured.first()

        val saved = SavedParableState().toggling(parable.id)
        val removed = saved.toggling(parable.id)

        assertTrue(parable.id in saved.ids)
        assertTrue(parable.id !in removed.ids)
    }

    @Test
    fun `original text starts collapsed`() {
        val disclosure = OriginalTextDisclosure()
        assertFalse(disclosure.isExpanded)
        assertTrue(disclosure.toggled().isExpanded)
    }

    @Test
    fun `atlas searches common aliases and composes filters`() {
        assertEquals(
            listOf("Cook Ding"),
            ParableAtlas.filter(DevelopmentCatalog.featured, AtlasQuery(text = "Butcher Ding")).map { it.title },
        )
        assertEquals(
            listOf("The Happy Fish"),
            ParableAtlas.filter(
                DevelopmentCatalog.featured,
                AtlasQuery(theme = "Perspective", person = "Huizi", division = Division.Outer),
            ).map { it.title },
        )
    }

    @Test
    fun `approved free sample contains exactly five parables`() {
        assertEquals(5, DevelopmentCatalog.featured.size)
        assertTrue(DevelopmentCatalog.featured.all { it.isFree })
    }
}
