package com.rockhammerlabs.changdao.ui.screens

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.automirrored.outlined.ArrowForward
import androidx.compose.material.icons.outlined.BookmarkBorder
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.res.stringResource
import com.rockhammerlabs.changdao.R
import com.rockhammerlabs.changdao.ChangDaoViewModel
import com.rockhammerlabs.changdao.content.Chapter
import com.rockhammerlabs.changdao.platform.BillingState

@Composable
fun TodayScreen(
    chapters: List<Chapter>,
    lastChapter: Int,
    billing: BillingState,
    onOpen: (Int) -> Unit,
    modifier: Modifier = Modifier,
) {
    val chapter = chapters.getOrNull(lastChapter - 1) ?: chapters.first()
    Column(
        modifier.fillMaxSize().padding(horizontal = 22.dp, vertical = 28.dp),
        verticalArrangement = Arrangement.spacedBy(22.dp),
    ) {
        Text(stringResource(R.string.tao_te_ching), style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
        Text(stringResource(R.string.return_to_the_way), style = MaterialTheme.typography.headlineLarge, fontFamily = FontFamily.Serif)
        Text(
            stringResource(R.string.home_intro),
            style = MaterialTheme.typography.bodyLarge,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        Card(
            modifier = Modifier.fillMaxWidth().clickable { onOpen(chapter.number) },
            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        ) {
            Column(Modifier.padding(22.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text(stringResource(R.string.continue_chapter, chapter.number), style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
                Text(chapter.title, style = MaterialTheme.typography.headlineSmall, fontFamily = FontFamily.Serif)
                Text(
                    chapter.original.first(),
                    style = MaterialTheme.typography.bodyLarge,
                    fontFamily = FontFamily.Serif,
                    maxLines = 4,
                )
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(
                        stringResource(
                            if (chapter.number <= ChangDaoViewModel.FreeChapterCount || billing.unlocked) R.string.read_chapter else R.string.preview_chapter,
                        ),
                        color = MaterialTheme.colorScheme.primary,
                        fontWeight = FontWeight.Medium,
                    )
                    Spacer(Modifier.weight(1f))
                    Icon(Icons.AutoMirrored.Outlined.ArrowForward, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
                }
            }
        }
    }
}

@Composable
fun ChaptersScreen(
    chapters: List<Chapter>,
    billing: BillingState,
    onOpen: (Int) -> Unit,
    modifier: Modifier = Modifier,
) {
    ChapterList(
        title = stringResource(R.string.all_chapters),
        emptyMessage = stringResource(R.string.no_chapters),
        chapters = chapters,
        isLocked = { it.number > ChangDaoViewModel.FreeChapterCount && !billing.unlocked },
        onOpen = onOpen,
        modifier = modifier,
    )
}

@Composable
fun BookmarksScreen(
    chapters: List<Chapter>,
    bookmarks: Set<Int>,
    onOpen: (Int) -> Unit,
    modifier: Modifier = Modifier,
) {
    ChapterList(
        title = stringResource(R.string.bookmarks),
        emptyMessage = stringResource(R.string.bookmarks_empty),
        chapters = chapters.filter { it.number in bookmarks },
        isLocked = { false },
        onOpen = onOpen,
        modifier = modifier,
    )
}

@Composable
private fun ChapterList(
    title: String,
    emptyMessage: String,
    chapters: List<Chapter>,
    isLocked: (Chapter) -> Boolean,
    onOpen: (Int) -> Unit,
    modifier: Modifier,
) {
    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(horizontal = 22.dp, vertical = 24.dp),
    ) {
        item {
            Text(title, style = MaterialTheme.typography.headlineLarge, fontFamily = FontFamily.Serif)
            Spacer(Modifier.height(22.dp))
        }
        if (chapters.isEmpty()) {
            item {
                Box(Modifier.fillParentMaxSize(), contentAlignment = Alignment.Center) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Icon(Icons.Outlined.BookmarkBorder, contentDescription = null, modifier = Modifier.size(34.dp))
                        Text(emptyMessage, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        } else {
            items(chapters, key = Chapter::number) { chapter ->
                Row(
                    Modifier.fillMaxWidth().clickable { onOpen(chapter.number) }.padding(vertical = 17.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        chapter.number.toString().padStart(2, '0'),
                        style = MaterialTheme.typography.labelMedium,
                        color = MaterialTheme.colorScheme.primary,
                    )
                    Column(Modifier.weight(1f).padding(horizontal = 18.dp)) {
                        Text(chapter.title, style = MaterialTheme.typography.titleMedium, fontFamily = FontFamily.Serif)
                        Text(chapter.original.first(), style = MaterialTheme.typography.bodySmall, maxLines = 1, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    if (isLocked(chapter)) Icon(Icons.Filled.Lock, contentDescription = stringResource(R.string.locked), modifier = Modifier.size(16.dp))
                }
                HorizontalDivider(color = MaterialTheme.colorScheme.outline.copy(alpha = 0.35f))
            }
        }
    }
}
