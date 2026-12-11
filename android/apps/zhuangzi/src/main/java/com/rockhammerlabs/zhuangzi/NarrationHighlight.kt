package com.rockhammerlabs.zhuangzi

import com.rockhammerlabs.changdao.platform.SpeechSegmenter

/** Exact segment layout, not a substring search across repeated paragraphs. */
object NarrationHighlight {
    fun prefix(lines: List<String>, index: Int, segmentIndex: Int, rangeEnd: Int): Int {
        val text = lines.getOrNull(index) ?: return 0
        val start = lines.take(index).sumOf { SpeechSegmenter.segments(listOf(it)).size }
        val segments = SpeechSegmenter.segments(listOf(text))
        val finished = segmentIndex - start
        if (finished < 0) return 0
        if (finished >= segments.size) return text.length
        var cursor = 0
        var end = 0
        segments.forEachIndexed { i, segment ->
            val offset = text.indexOf(segment, cursor)
            if (offset < 0) return@forEachIndexed
            if (i < finished) end = offset + segment.length
            else if (i == finished) end = maxOf(end, offset + rangeEnd.coerceIn(0, segment.length))
            cursor = offset + segment.length
        }
        return end
    }
}
