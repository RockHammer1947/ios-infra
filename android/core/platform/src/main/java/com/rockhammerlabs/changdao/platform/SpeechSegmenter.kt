package com.rockhammerlabs.changdao.platform

object SpeechSegmenter {
    private val terminators = setOf('.', '!', '?', ';', '。', '！', '？', '；')
    private val closers = setOf('"', '\'', '’', '”', ')', ']', '}')
    private val softBreaks = setOf(',', ':', '—', '–')
    private const val MaxEnglishCharacters = 120
    private const val MinClauseCharacters = 48

    fun segments(lines: List<String>): List<String> = lines.flatMap { line ->
        val trimmed = line.trim()
        if (trimmed.isEmpty()) emptyList() else split(trimmed)
    }

    internal fun split(text: String): List<String> {
        val result = mutableListOf<String>()
        val current = StringBuilder()
        var pendingEnglishTerminator = false

        fun flush() {
            current.toString().trim().takeIf(String::isNotEmpty)?.let(result::add)
            current.clear()
            pendingEnglishTerminator = false
        }

        text.forEach { character ->
            if (pendingEnglishTerminator) {
                if (character in closers || character in terminators) {
                    current.append(character)
                    return@forEach
                }
                if (character.isWhitespace()) {
                    flush()
                    return@forEach
                }
                pendingEnglishTerminator = false
            }

            current.append(character)
            when {
                character in setOf('。', '！', '？', '；') -> flush()
                character in setOf('.', '!', '?', ';') -> pendingEnglishTerminator = true
            }
        }
        flush()
        return (result.ifEmpty { listOf(text) }).flatMap(::splitLongEnglishSegment)
    }

    private fun splitLongEnglishSegment(text: String): List<String> {
        if (text.length <= MaxEnglishCharacters || text.count(Char::isLetter) < 8) return listOf(text)
        var remaining = text
        val result = mutableListOf<String>()
        while (remaining.length > MaxEnglishCharacters) {
            val window = remaining.substring(0, MaxEnglishCharacters)
            val preferred = window.indexOfLast { it in softBreaks }
                .takeIf { it >= MinClauseCharacters }
            val whitespace = window.indexOfLast(Char::isWhitespace)
                .takeIf { it >= MinClauseCharacters }
            val split = (preferred ?: whitespace ?: MaxEnglishCharacters - 1) + 1
            remaining.substring(0, split).trim().takeIf(String::isNotEmpty)?.let(result::add)
            remaining = remaining.substring(split).trim()
        }
        remaining.takeIf(String::isNotEmpty)?.let(result::add)
        return result
    }
}
