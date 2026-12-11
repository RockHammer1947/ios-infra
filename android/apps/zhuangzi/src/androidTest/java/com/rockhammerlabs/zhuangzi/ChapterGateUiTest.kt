package com.rockhammerlabs.zhuangzi

import android.content.Context
import androidx.compose.material3.MaterialTheme
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.platform.app.InstrumentationRegistry
import com.rockhammerlabs.classics.purchases.PurchaseState
import com.rockhammerlabs.changdao.platform.SpeechVoice
import java.util.UUID
import org.junit.Rule
import org.junit.Test

class ChapterGateUiTest {
    @get:Rule val compose = createComposeRule()
    @Test fun voicePickerOffersFourAccentsAndSelectsTheTappedVoice() {
        val voices = listOf("en-us" to "American", "en-br" to "British", "en-in" to "Indian", "en-au" to "Australian")
            .map { (id, label) -> SpeechVoice(id, label, "en", true) }
        var selected: String? = null
        compose.setContent { MaterialTheme { EnglishVoicePicker(voices, "en-us") { selected = it } } }
        voices.forEach { compose.onNodeWithText(it.label).assertExists() }
        compose.onNodeWithText("British").performClick()
        compose.runOnIdle { org.junit.Assert.assertEquals("en-br", selected) }
        compose.onNodeWithText("Default").assertDoesNotExist()
    }

    @Test fun chooseThreeThenFourthLocksButChosenStillOpens() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val name = "zhuangzi-ui-" + UUID.randomUUID()
        val preferences = context.getSharedPreferences(name, Context.MODE_PRIVATE)
        try {
            val chapters = FullBookCatalog.load(context.assets)
            compose.setContent {
                MaterialTheme { FullBookHome("Wander", PurchaseState(price = "\$5.99"), {}, {}, preferences) }
            }
            for ((index, c) in chapters.take(3).withIndex()) {
                val title = "%02d · %s".format(c.number, c.en.title)
                compose.onNodeWithTag("zhuangzi.book.list").performScrollToNode(hasText(title))
                compose.onNodeWithText(title).performClick()
                compose.onNodeWithText("Choose this chapter · ${3 - index}").performClick()
                compose.onNodeWithText("Listen").assertExists()
                compose.onNodeWithText("Back").performClick()
            }
            val fourth = chapters[3]
            val title = "%02d · %s".format(fourth.number, fourth.en.title)
            compose.onNodeWithTag("zhuangzi.book.list").performScrollToNode(hasText(title))
            compose.onNodeWithText(title).performClick()
            compose.onNodeWithText("Unlock the full book").assertExists()
            compose.onNodeWithText("Listen").assertDoesNotExist()
            compose.onNodeWithText("Restore Purchases").assertExists()
            compose.onNodeWithText("Back").performClick()
            val first = "01 · " + chapters.first().en.title
            compose.onNodeWithTag("zhuangzi.book.list").performScrollToNode(hasText(first))
            compose.onNodeWithText(first).performClick()
            compose.onNodeWithText("Listen").assertExists()
        } finally { preferences.edit().clear().commit() }
    }
}
