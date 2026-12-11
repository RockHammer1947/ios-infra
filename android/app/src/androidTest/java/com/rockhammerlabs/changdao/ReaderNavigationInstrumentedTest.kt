package com.rockhammerlabs.changdao

import androidx.compose.ui.test.assertIsSelected
import androidx.compose.ui.test.junit4.v2.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTouchInput
import androidx.compose.ui.test.swipeLeft
import androidx.compose.ui.test.swipeRight
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.rockhammerlabs.changdao.ui.screens.ReaderContentTestTag
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class ReaderNavigationInstrumentedTest {
    @get:Rule
    val composeRule = createAndroidComposeRule<MainActivity>()

    @Test
    fun systemBackFromReaderReturnsToChapterList() {
        openFirstChapter()

        composeRule.activityRule.scenario.onActivity { activity ->
            activity.onBackPressedDispatcher.onBackPressed()
        }
        composeRule.waitForIdle()

        composeRule.onNodeWithText(composeRule.activity.getString(R.string.all_chapters))
            .assertExists()
    }

    @Test
    fun horizontalSwipesSwitchTextAndInterpretation() {
        openFirstChapter()

        composeRule.onNodeWithText(composeRule.activity.getString(R.string.text_mode))
            .assertIsSelected()
        composeRule.onNodeWithTag(ReaderContentTestTag).performTouchInput { swipeLeft() }
        composeRule.waitForIdle()
        composeRule.onNodeWithText(composeRule.activity.getString(R.string.interpretation_mode))
            .assertIsSelected()

        composeRule.onNodeWithTag(ReaderContentTestTag).performTouchInput { swipeRight() }
        composeRule.waitForIdle()
        composeRule.onNodeWithText(composeRule.activity.getString(R.string.text_mode))
            .assertIsSelected()
    }

    private fun openFirstChapter() {
        composeRule.onNodeWithText(composeRule.activity.getString(R.string.chapters)).performClick()
        composeRule.onNodeWithText("01").performClick()
        composeRule.onNodeWithContentDescription(composeRule.activity.getString(R.string.back))
            .assertExists()
    }
}
