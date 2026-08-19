package com.rockhammerlabs.changdao.content

import kotlinx.serialization.Serializable

@Serializable
data class ContentManifest(
    val schemaVersion: Int,
    val contentVersion: String,
    val defaultLocale: String,
    val editions: List<ContentEdition>,
) {
    fun edition(locale: String): ContentEdition =
        editions.firstOrNull { it.locale == locale }
            ?: editions.firstOrNull { it.locale == defaultLocale }
            ?: error("Content manifest has no default edition")
}

@Serializable
data class ContentEdition(
    val locale: String,
    val displayName: String,
    val direction: String,
    val file: String,
    val chapterCount: Int,
    val sha256: String,
    val speech: SpeechLocalization,
)

@Serializable
data class SpeechLocalization(
    val quotePrefix: String,
)

@Serializable
data class ChaptersFile(
    val chapters: List<Chapter>,
)

@Serializable
data class Chapter(
    val number: Int,
    val title: String,
    val original: List<String>,
    val vernacular: List<String>,
    val pairs: List<SentencePair> = emptyList(),
    val notes: List<ChapterNote> = emptyList(),
    val interpretation: List<InterpretationSection> = emptyList(),
) {
    fun interpretationSpeechLines(quotePrefix: String): List<String> = buildList {
        interpretation.forEach { section ->
            add(section.heading)
            section.quote?.trim()?.takeIf(String::isNotEmpty)?.let { add(quotePrefix + it) }
            addAll(section.paragraphs)
        }
    }
}

@Serializable
data class SentencePair(
    val index: Int,
    val original: String,
    val vernacular: String,
)

@Serializable
data class ChapterNote(
    val index: Int,
    val ref: String,
    val text: String,
)

@Serializable
data class InterpretationSection(
    val index: Int,
    val heading: String,
    val quote: String? = null,
    val paragraphs: List<String>,
)

enum class ReadingMode {
    Text,
    Interpretation,
}
