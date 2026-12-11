package com.rockhammerlabs.zhuangzi

import android.content.res.AssetManager
import org.json.JSONArray
import org.json.JSONObject

data class BookEdition(val title: String, val text: String, val reflection: String, val plain: String = "")
data class BookStory(val id: Int, val zh: StoryEdition, val en: StoryEdition)
data class StoryEdition(val title: String, val paragraphs: List<String>, val wisdom: List<String>)
data class BookChapter(val id: String, val number: Int, val zh: BookEdition, val en: BookEdition, val stories: List<BookStory>)

object FullBookCatalog {
    fun load(assets: AssetManager): List<BookChapter> {
        fun file(name: String) = assets.open(name).bufferedReader().use { it.readText() }
        fun rows(name: String, key: String) = JSONObject(file(name)).getJSONArray(key).objects()
        val originals = rows("zhuangzi-chinese-master.zh-Hans.json", "chapters")
        val texts = rows("zhuangzi-english-texts.en-US.json", "chapters").associateBy { it.getString("id") }
        val opening = rows("zhuangzi-english-review.en-US.json", "chapters").associateBy { it.getString("id") }
        val reflections = rows("zhuangzi-english-reflections.en-US.json", "reflections").associateBy { it.getString("id") }
        val stories = JSONArray(file("zhuangzi-stories.json")).objects().groupBy { it.getString("chapterID") }
        val result = originals.map { row ->
            val id = row.getString("id")
            val english = texts[id] ?: opening.getValue(id)
            val reflection = reflections[id]?.getString("reflection") ?: opening.getValue(id).getString("reflection")
            BookChapter(
                id, row.getInt("number"),
                BookEdition(row.getString("title"), row.getString("originalText"), row.getString("insight"), row.getString("vernacularText")),
                BookEdition(english.getString("title"), english.getString("text"), reflection),
                stories.getValue(id).map { s ->
                    fun edition(key: String): StoryEdition {
                        val e = s.getJSONObject(key)
                        return StoryEdition(e.getString("title"), e.getJSONArray("paragraphs").strings(), e.getJSONArray("wisdom").strings())
                    }
                    BookStory(s.getInt("passageID"), edition("zh"), edition("en"))
                },
            )
        }
        require(result.map { it.number } == (1..33).toList())
        require(result.sumOf { it.stories.size } == 79)
        require(result.all { c -> c.stories.size >= 2 && listOf(c.zh, c.en).all { it.text.isNotBlank() && it.reflection.isNotBlank() } })
        return result
    }
    private fun JSONArray.objects() = (0 until length()).map(::getJSONObject)
    private fun JSONArray.strings() = (0 until length()).map(::getString)
}
