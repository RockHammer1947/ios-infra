package com.rockhammerlabs.changdao.platform

/**
 * Keeps the displayed edition untouched while adapting punctuation that the
 * Melo vocabulary does not recognize into natural audible pauses.
 */
internal object MeloSpeechText {
    fun normalize(text: String): String = text
        .replace(';', ',')
        .replace('；', ',')
        .replace(Regex("\\s*[—–]\\s*"), ", ")
        .replace('’', '\'')
        .replace('‘', '\'')
        .replace('“', '"')
        .replace('”', '"')
        .replace('\u00a0', ' ')
        .replace(Regex(" {2,}"), " ")
}
