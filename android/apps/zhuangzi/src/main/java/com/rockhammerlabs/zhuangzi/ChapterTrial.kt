package com.rockhammerlabs.zhuangzi

/** Selection is chapter-scoped, not story-, language-, or reading-session-scoped. */
data class ChapterTrial(val selected: Set<String> = emptySet()) {
    val remaining: Int get() = (3 - selected.size).coerceAtLeast(0)
    fun canRead(id: String, purchased: Boolean): Boolean =
        valid(id) && (purchased || id in selected)
    fun select(id: String): ChapterTrial =
        if (valid(id) && (id in selected || remaining > 0)) copy(selected = selected + id) else this
    companion object {
        fun valid(id: String) = (1..33).any { id == "zhuangzi.chapter.%02d".format(java.util.Locale.ROOT, it) }
    }
}
