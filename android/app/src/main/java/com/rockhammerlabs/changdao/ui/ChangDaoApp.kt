package com.rockhammerlabs.changdao.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Book
import androidx.compose.material.icons.outlined.BookmarkBorder
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material.icons.outlined.Today
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.annotation.StringRes
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.rockhammerlabs.changdao.ChangDaoViewModel
import com.rockhammerlabs.changdao.HomeTab
import com.rockhammerlabs.changdao.R
import com.rockhammerlabs.changdao.ui.screens.BookmarksScreen
import com.rockhammerlabs.changdao.ui.screens.ChaptersScreen
import com.rockhammerlabs.changdao.ui.screens.ReaderScreen
import com.rockhammerlabs.changdao.ui.screens.SettingsScreen
import com.rockhammerlabs.changdao.ui.screens.TodayScreen
import com.rockhammerlabs.changdao.ui.theme.ChangDaoTheme

@Composable
fun ChangDaoApp(model: ChangDaoViewModel) {
    val preferences by model.preferences.collectAsStateWithLifecycle()
    val billing by model.billing.collectAsStateWithLifecycle()
    val speech by model.speech.collectAsStateWithLifecycle()

    ChangDaoTheme(preferences.theme) {
        val openChapter = model.openChapterNumber?.let { number ->
            model.chapters.firstOrNull { it.number == number }
        }
        BackHandler(enabled = openChapter != null, onBack = model::closeReader)
        if (openChapter != null) {
            ReaderScreen(
                model = model,
                chapter = openChapter,
                preferences = preferences,
                billing = billing,
                speech = speech,
            )
            return@ChangDaoTheme
        }

        Scaffold(
            bottomBar = {
                NavigationBar {
                    HomeDestination.entries.forEach { destination ->
                        val label = stringResource(destination.labelRes)
                        NavigationBarItem(
                            selected = model.homeTab == destination.tab,
                            onClick = { model.selectTab(destination.tab) },
                            icon = { Icon(destination.icon(), contentDescription = label) },
                            label = { Text(label) },
                        )
                    }
                }
            },
        ) { padding ->
            val modifier = Modifier.padding(padding)
            when (model.homeTab) {
                HomeTab.Today -> TodayScreen(
                    chapters = model.chapters,
                    lastChapter = preferences.lastChapter,
                    billing = billing,
                    onOpen = model::openChapter,
                    modifier = modifier,
                )
                HomeTab.Chapters -> ChaptersScreen(
                    chapters = model.chapters,
                    billing = billing,
                    onOpen = model::openChapter,
                    modifier = modifier,
                )
                HomeTab.Bookmarks -> BookmarksScreen(
                    chapters = model.chapters,
                    bookmarks = preferences.bookmarks,
                    onOpen = model::openChapter,
                    modifier = modifier,
                )
                HomeTab.Settings -> SettingsScreen(
                    model = model,
                    preferences = preferences,
                    billing = billing,
                    speech = speech,
                    modifier = modifier,
                )
            }
        }
    }
}

private enum class HomeDestination(
    val tab: HomeTab,
    @StringRes val labelRes: Int,
    val icon: @Composable () -> androidx.compose.ui.graphics.vector.ImageVector,
) {
    Today(HomeTab.Today, R.string.today, { Icons.Outlined.Today }),
    Chapters(HomeTab.Chapters, R.string.chapters, { Icons.Outlined.Book }),
    Bookmarks(HomeTab.Bookmarks, R.string.bookmarks, { Icons.Outlined.BookmarkBorder }),
    Settings(HomeTab.Settings, R.string.settings, { Icons.Outlined.Settings }),
}
