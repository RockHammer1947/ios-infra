package com.rockhammerlabs.zhuangzi

import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.*
import org.junit.Test

class FullBookAssetsTest {
    @Test fun installedBackupRulesExcludePurchaseCacheButKeepReaderState() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        for (name in listOf("backup_rules", "data_extraction_rules")) {
            val id = context.resources.getIdentifier(name, "xml", context.packageName)
            assertTrue("Backup resource must be packaged: $name", id != 0)
            val excluded = mutableListOf<Pair<String?, String?>>()
            context.resources.getXml(id).use { xml ->
                while (xml.eventType != org.xmlpull.v1.XmlPullParser.END_DOCUMENT) {
                    if (xml.eventType == org.xmlpull.v1.XmlPullParser.START_TAG && xml.name == "exclude") {
                        excluded += xml.getAttributeValue(null, "domain") to xml.getAttributeValue(null, "path")
                    }
                    xml.next()
                }
            }
            assertEquals(if (name == "backup_rules") 1 else 2, excluded.size)
            assertTrue(excluded.all { it == ("sharedpref" to "zhuangzi-purchases.xml") })
        }
    }

    @Test fun installedPackageExcludesMarketingAndModelPayloads() {
        val assets = InstrumentationRegistry.getInstrumentation().targetContext.assets
        fun leaves(path: String = ""): List<String> = assets.list(path).orEmpty().flatMap { name ->
            val child = if (path.isEmpty()) name else "$path/$name"
            if (assets.list(child).orEmpty().isEmpty()) listOf(child) else leaves(child)
        }
        val files = leaves()
        assertTrue("The voice delivery manifest is required", "melo-en-fp32-v1.json" in files)
        assertTrue("Model license must remain bundled", "melo-en-fp32-v1/LICENSE-MeloTTS.txt" in files)
        assertTrue("Native notices must be readable offline", "Legal/THIRD_PARTY_NOTICES-Android.txt" in files)
        assertTrue("ONNX transitive notices must be bundled", "Legal/ONNXRUNTIME_THIRD_PARTY_NOTICES.txt" in files)
        assertFalse("Store artwork and production notes are not runtime assets", files.any { it.startsWith("Store/Artwork/") })
        assertFalse("Voice payloads must be delivered after consent", files.any { it.endsWith(".onnx") })
    }

    @Test fun installedPackageContainsBothCompleteEditions() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        assertEquals("com.rockhammerlabs.zhuangzi", context.packageName)
        val chapters = FullBookCatalog.load(context.assets)
        assertEquals((1..33).toList(), chapters.map { it.number })
        assertEquals(79, chapters.sumOf { it.stories.size })
        for (c in chapters) {
            assertTrue(c.zh.plain.isNotBlank())
            assertTrue(c.en.text.isNotBlank())
            assertTrue(c.en.reflection.isNotBlank())
            assertEquals(c.stories.size, c.stories.map { it.id }.toSet().size)
            for (s in c.stories) for (e in listOf(s.zh, s.en)) {
                assertTrue(e.title.isNotBlank())
                assertTrue(e.paragraphs.size >= 2)
                assertTrue(e.wisdom.isNotEmpty())
            }
        }
    }
}
