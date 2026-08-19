package com.rockhammerlabs.changdao

import android.content.pm.ActivityInfo
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsSelected
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasScrollAction
import androidx.compose.ui.test.junit4.v2.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToNode
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class SettingsAccessibilityInstrumentedTest {
    @get:Rule
    val composeRule = createAndroidComposeRule<MainActivity>()

    @Test
    fun settingsControlsKeepLabelsAndSelectionAcrossRotation() {
        composeRule.onNodeWithText("Settings").performClick()

        composeRule.onNodeWithContentDescription("Text size").assertIsDisplayed()
        composeRule.onNodeWithContentDescription("Speech speed").assertIsDisplayed()
        composeRule.onNodeWithText("System").assertIsSelected()

        composeRule.activity.requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE
        composeRule.waitForIdle()

        composeRule.onNodeWithContentDescription("Text size").assertIsDisplayed()
        composeRule.onNode(hasScrollAction())
            .performScrollToNode(hasContentDescription("Speech speed"))
        composeRule.onNodeWithContentDescription("Speech speed").assertIsDisplayed()
    }
}
