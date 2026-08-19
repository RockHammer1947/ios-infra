package com.rockhammerlabs.changdao.content

import kotlinx.serialization.json.Json

object ContentParser {
    private val json = Json {
        ignoreUnknownKeys = false
        explicitNulls = false
    }

    fun parseManifest(source: String): ContentManifest =
        json.decodeFromString(ContentManifest.serializer(), source)

    fun parseChapters(source: String): ChaptersFile =
        json.decodeFromString(ChaptersFile.serializer(), source)
}
