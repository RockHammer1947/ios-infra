package com.rockhammerlabs.changdao.content

import android.content.res.AssetManager

interface ContentRepository {
    val manifest: ContentManifest
    val edition: ContentEdition
    fun allChapters(): List<Chapter>
    fun chapter(number: Int): Chapter?
}

class AssetContentRepository(
    private val assets: AssetManager,
    locale: String = "en-US",
) : ContentRepository {
    override val manifest: ContentManifest by lazy {
        ContentParser.parseManifest(assets.readUtf8("content/manifest.json"))
    }

    override val edition: ContentEdition by lazy {
        manifest.edition(locale)
    }

    private val chapters: List<Chapter> by lazy {
        val parsed = ContentParser.parseChapters(
            assets.readUtf8("content/${edition.file}"),
        ).chapters.sortedBy(Chapter::number)
        check(parsed.size == edition.chapterCount) {
            "${edition.locale} contains ${parsed.size} chapters; expected ${edition.chapterCount}"
        }
        check(parsed.map(Chapter::number) == (1..edition.chapterCount).toList()) {
            "${edition.locale} chapter numbers are not contiguous"
        }
        parsed
    }

    override fun allChapters(): List<Chapter> = chapters

    override fun chapter(number: Int): Chapter? = chapters.getOrNull(number - 1)
        ?.takeIf { it.number == number }
}

private fun AssetManager.readUtf8(path: String): String =
    open(path).bufferedReader(Charsets.UTF_8).use { it.readText() }
