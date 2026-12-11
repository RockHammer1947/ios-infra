package com.rockhammerlabs.changdao.ui.screens

import androidx.activity.compose.LocalActivity
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.selection.selectable
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material.icons.automirrored.outlined.VolumeUp
import androidx.compose.material.icons.outlined.BookmarkBorder
import androidx.compose.material.icons.outlined.ChevronLeft
import androidx.compose.material.icons.outlined.ChevronRight
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CenterAlignedTopAppBar
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilledIconButton
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.rockhammerlabs.changdao.ChangDaoViewModel
import com.rockhammerlabs.changdao.R
import com.rockhammerlabs.changdao.content.Chapter
import com.rockhammerlabs.changdao.content.ReadingMode
import com.rockhammerlabs.changdao.platform.BillingState
import com.rockhammerlabs.changdao.platform.ReaderPreferences
import com.rockhammerlabs.changdao.platform.SpeechPhase
import com.rockhammerlabs.changdao.platform.SpeechSegmenter
import com.rockhammerlabs.changdao.platform.SpeechState
import com.rockhammerlabs.changdao.ui.components.ModelDownloadStatus
import com.rockhammerlabs.changdao.ui.theme.highlight
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ReaderScreen(
    model: ChangDaoViewModel,
    chapter: Chapter,
    preferences: ReaderPreferences,
    billing: BillingState,
    speech: SpeechState,
) {
    val bookmarked = chapter.number in preferences.bookmarks
    val accessible = model.isAccessible(chapter.number, billing)
    val scope = rememberCoroutineScope()
    var refreshing by remember { mutableStateOf(false) }
    val listState = rememberLazyListState()
    val readingModeSwipeThreshold = with(LocalDensity.current) { 56.dp.toPx() }

    Scaffold(
        topBar = {
            CenterAlignedTopAppBar(
                title = {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Text(stringResource(R.string.chapter_number, chapter.number), style = MaterialTheme.typography.labelSmall)
                        Text(chapter.title, style = MaterialTheme.typography.titleMedium, fontFamily = FontFamily.Serif)
                    }
                },
                navigationIcon = {
                    IconButton(onClick = model::closeReader) {
                        Icon(Icons.AutoMirrored.Outlined.ArrowBack, contentDescription = stringResource(R.string.back))
                    }
                },
                actions = {
                    IconButton(onClick = { model.toggleBookmark(chapter.number) }) {
                        Icon(
                            if (bookmarked) Icons.Filled.Bookmark else Icons.Outlined.BookmarkBorder,
                            contentDescription = stringResource(if (bookmarked) R.string.remove_bookmark else R.string.add_bookmark),
                            tint = if (bookmarked) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurface,
                        )
                    }
                },
            )
        },
        bottomBar = {
            ReaderFooter(
                chapter = chapter,
                mode = model.readingMode,
                speech = speech,
                hasPrevious = chapter.number > 1,
                hasNext = chapter.number < model.chapters.size,
                accessible = accessible,
                onPrevious = { model.goToChapter(-1) },
                onNext = { model.goToChapter(1) },
                onListen = { model.toggleListen(chapter, preferences.speechRate) },
                onPauseResume = { model.toggleListen(chapter, preferences.speechRate) },
                onStop = model::stopSpeech,
                onRetryModel = model::retryModelDownload,
            )
        },
    ) { padding ->
        Box(Modifier.fillMaxSize().padding(padding)) {
            Column(Modifier.fillMaxSize()) {
                if (accessible) {
                    ReadingModeSwitcher(model.readingMode, model::changeReadingMode)
                }
                PullToRefreshBox(
                    isRefreshing = refreshing,
                    onRefresh = {
                        if (!refreshing) {
                            refreshing = true
                            model.toggleBookmark(chapter.number)
                            scope.launch {
                                delay(500)
                                refreshing = false
                            }
                        }
                    },
                    modifier = Modifier
                        .weight(1f)
                        .testTag(ReaderContentTestTag)
                        .pointerInput(accessible, model.readingMode, readingModeSwipeThreshold) {
                            if (!accessible) return@pointerInput
                            var totalHorizontalDrag = 0f
                            detectHorizontalDragGestures(
                                onDragStart = { totalHorizontalDrag = 0f },
                                onHorizontalDrag = { _, dragAmount ->
                                    totalHorizontalDrag += dragAmount
                                },
                                onDragCancel = { totalHorizontalDrag = 0f },
                                onDragEnd = {
                                    val nextMode = readingModeAfterSwipe(
                                        current = model.readingMode,
                                        horizontalDrag = totalHorizontalDrag,
                                        threshold = readingModeSwipeThreshold,
                                    )
                                    if (nextMode != model.readingMode) {
                                        model.changeReadingMode(nextMode)
                                    }
                                },
                            )
                        },
                ) {
                    LazyColumn(
                        state = listState,
                        modifier = Modifier.fillMaxSize(),
                    ) {
                        item {
                            Column(
                                Modifier.fillMaxWidth().padding(horizontal = 24.dp, vertical = 24.dp),
                                verticalArrangement = Arrangement.spacedBy(18.dp),
                            ) {
                                Text(
                                    stringResource(R.string.tao_te_ching_chapter, chapter.number),
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MaterialTheme.colorScheme.primary,
                                    letterSpacing = 2.sp,
                                )
                                Text(
                                    chapter.title,
                                    style = MaterialTheme.typography.headlineMedium,
                                    fontFamily = FontFamily.Serif,
                                )

                                if (!accessible) {
                                    LockedChapter(model, chapter, billing)
                                } else {
                                    when (model.readingMode) {
                                        ReadingMode.Text -> OriginalContent(model, chapter, preferences, speech)
                                        ReadingMode.Interpretation -> InterpretationContent(model, chapter, preferences, speech)
                                    }
                                    Text(
                                        stringResource(if (bookmarked) R.string.pull_remove_bookmark else R.string.pull_add_bookmark),
                                        style = MaterialTheme.typography.bodySmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        modifier = Modifier.align(Alignment.CenterHorizontally).padding(top = 8.dp),
                                    )
                                }
                                Spacer(Modifier.height(20.dp))
                            }
                        }
                    }
                }
            }
            model.bookmarkFeedback?.let { added ->
                Card(
                    modifier = Modifier.padding(top = 14.dp).align(Alignment.TopCenter),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.inverseSurface),
                ) {
                    Text(
                        stringResource(if (added) R.string.bookmark_added else R.string.bookmark_removed),
                        color = MaterialTheme.colorScheme.inverseOnSurface,
                        modifier = Modifier.padding(horizontal = 16.dp, vertical = 9.dp),
                    )
                }
            }
        }
    }
}

@Composable
private fun ReadingModeSwitcher(mode: ReadingMode, onChange: (ReadingMode) -> Unit) {
    Row(
        Modifier.fillMaxWidth().padding(horizontal = 24.dp, vertical = 8.dp),
        horizontalArrangement = Arrangement.Center,
    ) {
        ReadingMode.entries.forEach { item ->
            val selected = mode == item
            Text(
                stringResource(if (item == ReadingMode.Text) R.string.text_mode else R.string.interpretation_mode),
                modifier = Modifier
                    .selectable(
                        selected = selected,
                        role = Role.Tab,
                        onClick = { onChange(item) },
                    )
                    .padding(horizontal = 18.dp, vertical = 8.dp),
                color = if (selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant,
                fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Normal,
            )
        }
    }
    HorizontalDivider(color = MaterialTheme.colorScheme.outline.copy(alpha = 0.35f))
}

internal fun readingModeAfterSwipe(
    current: ReadingMode,
    horizontalDrag: Float,
    threshold: Float,
): ReadingMode = when {
    horizontalDrag <= -threshold -> ReadingMode.Interpretation
    horizontalDrag >= threshold -> ReadingMode.Text
    else -> current
}

@Composable
private fun OriginalContent(
    model: ChangDaoViewModel,
    chapter: Chapter,
    preferences: ReaderPreferences,
    speech: SpeechState,
) {
    val layouts = remember(chapter.original) { speechLayouts(chapter.original) }
    chapter.original.forEachIndexed { index, line ->
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            HighlightedSpeechText(
                text = line,
                layout = layouts[index],
                speech = speech,
                chapterNumber = chapter.number,
                mode = ReadingMode.Text,
                color = MaterialTheme.colorScheme.onBackground,
                fontSize = 19.sp * preferences.fontScale.toFloat(),
                modifier = Modifier.fillMaxWidth().clickable { model.toggleReveal(index) },
            )
            if (index in model.revealedLines && index < chapter.vernacular.size) {
                Text(
                    chapter.vernacular[index],
                    style = MaterialTheme.typography.bodyLarge,
                    fontSize = 16.sp * preferences.fontScale.toFloat(),
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(start = 14.dp),
                )
            }
        }
        Spacer(Modifier.height(18.dp))
    }
    Text(
        stringResource(R.string.tap_line_hint),
        style = MaterialTheme.typography.bodySmall,
        color = MaterialTheme.colorScheme.onSurfaceVariant,
        modifier = Modifier.fillMaxWidth(),
    )
}

@Composable
private fun InterpretationContent(
    model: ChangDaoViewModel,
    chapter: Chapter,
    preferences: ReaderPreferences,
    speech: SpeechState,
) {
    val speechLines = remember(chapter, model.edition.speech.quotePrefix) {
        chapter.interpretationSpeechLines(model.edition.speech.quotePrefix)
    }
    val layouts = remember(speechLines) { speechLayouts(speechLines) }
    var lineIndex = 0
    chapter.interpretation.forEach { section ->
        HighlightedSpeechText(
            text = section.heading,
            layout = layouts[lineIndex++],
            speech = speech,
            chapterNumber = chapter.number,
            mode = ReadingMode.Interpretation,
            color = MaterialTheme.colorScheme.onBackground,
            fontSize = 20.sp * preferences.fontScale.toFloat(),
            fontWeight = FontWeight.SemiBold,
        )
        Spacer(Modifier.height(10.dp))
        section.quote?.trim()?.takeIf(String::isNotEmpty)?.let { quote ->
            HighlightedSpeechText(
                text = quote,
                layout = layouts[lineIndex++],
                speech = speech,
                chapterNumber = chapter.number,
                mode = ReadingMode.Interpretation,
                color = MaterialTheme.colorScheme.primary.copy(alpha = 0.78f),
                fontSize = 17.sp * preferences.fontScale.toFloat(),
                hiddenPrefix = model.edition.speech.quotePrefix,
                modifier = Modifier.padding(start = 14.dp),
            )
            Spacer(Modifier.height(10.dp))
        }
        section.paragraphs.forEach { paragraph ->
            HighlightedSpeechText(
                text = paragraph,
                layout = layouts[lineIndex++],
                speech = speech,
                chapterNumber = chapter.number,
                mode = ReadingMode.Interpretation,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                fontSize = 16.sp * preferences.fontScale.toFloat(),
            )
            Spacer(Modifier.height(12.dp))
        }
        Spacer(Modifier.height(14.dp))
    }
}

private data class SpeechLineLayout(val segments: List<String>, val segmentStart: Int)

private fun speechLayouts(lines: List<String>): List<SpeechLineLayout> {
    var start = 0
    return lines.map { line ->
        val segments = SpeechSegmenter.segments(listOf(line))
        SpeechLineLayout(segments, start).also { start += segments.size }
    }
}

@Composable
private fun HighlightedSpeechText(
    text: String,
    layout: SpeechLineLayout,
    speech: SpeechState,
    chapterNumber: Int,
    mode: ReadingMode,
    color: Color,
    fontSize: androidx.compose.ui.unit.TextUnit,
    modifier: Modifier = Modifier,
    fontWeight: FontWeight = FontWeight.Normal,
    hiddenPrefix: String = "",
) {
    val active = speech.chapterNumber == chapterNumber && speech.mode == mode.name &&
        speech.phase in setOf(SpeechPhase.Loading, SpeechPhase.Playing, SpeechPhase.Paused)
    val highlightEnd = if (active) highlightedCharacterCount(text, layout, speech, hiddenPrefix) else 0
    val annotated: AnnotatedString = buildAnnotatedString {
        append(text)
        if (highlightEnd > 0) {
            addStyle(
                SpanStyle(color = MaterialTheme.colorScheme.highlight),
                start = 0,
                end = highlightEnd.coerceAtMost(text.length),
            )
        }
    }
    Text(
        annotated,
        modifier = modifier,
        color = color,
        fontFamily = FontFamily.Serif,
        fontSize = fontSize,
        lineHeight = fontSize * 1.55f,
        fontWeight = fontWeight,
    )
}

private fun highlightedCharacterCount(
    text: String,
    layout: SpeechLineLayout,
    speech: SpeechState,
    hiddenPrefix: String,
): Int {
    val localIndex = speech.segmentIndex - layout.segmentStart
    if (localIndex < 0) return 0
    if (localIndex >= layout.segments.size) return text.length

    var end = 0
    layout.segments.take(localIndex).forEach { segment ->
        val visible = segment.removePrefix(hiddenPrefix)
        val match = text.indexOf(visible)
        if (match >= 0) end = maxOf(end, match + visible.length)
    }
    val segment = layout.segments[localIndex]
    val visible = segment.removePrefix(hiddenPrefix)
    val match = text.indexOf(visible)
    if (match >= 0) {
        val hidden = segment.length - visible.length
        val heard = (speech.rangeEnd - hidden).coerceIn(0, visible.length)
        end = maxOf(end, match + heard)
    }
    return end
}

@Composable
private fun LockedChapter(model: ChangDaoViewModel, chapter: Chapter, billing: BillingState) {
    val activity = LocalActivity.current
    Column(verticalArrangement = Arrangement.spacedBy(18.dp)) {
        Text(
            chapter.vernacular.first(),
            style = MaterialTheme.typography.bodyLarge,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            maxLines = 4,
        )
        Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)) {
            Column(Modifier.fillMaxWidth().padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text(stringResource(R.string.continue_all_chapters), style = MaterialTheme.typography.titleLarge, fontFamily = FontFamily.Serif)
                Text(stringResource(R.string.purchase_description))
                Button(
                    onClick = { activity?.let(model::purchase) },
                    enabled = activity != null && billing.canPurchase,
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text(stringResource(R.string.unlock_full_book_price, billing.price))
                }
                OutlinedButton(onClick = model::restorePurchases, modifier = Modifier.fillMaxWidth()) {
                    Text(stringResource(R.string.restore_purchases))
                }
                if (!billing.connected && !billing.loading && billing.message == null) {
                    Text(
                        stringResource(R.string.billing_connect_to_play),
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                billing.message?.let { message ->
                    Text(
                        message,
                        color = if (billing.messageIsError) {
                            MaterialTheme.colorScheme.error
                        } else {
                            MaterialTheme.colorScheme.onSurfaceVariant
                        },
                    )
                }
            }
        }
    }
}

internal const val ReaderContentTestTag = "reader-content"

@Composable
private fun ReaderFooter(
    chapter: Chapter,
    mode: ReadingMode,
    speech: SpeechState,
    hasPrevious: Boolean,
    hasNext: Boolean,
    accessible: Boolean,
    onPrevious: () -> Unit,
    onNext: () -> Unit,
    onListen: () -> Unit,
    onPauseResume: () -> Unit,
    onStop: () -> Unit,
    onRetryModel: () -> Unit,
) {
    val sameContext = speech.chapterNumber == chapter.number && speech.mode == mode.name
    val activeHere = sameContext &&
        speech.phase in setOf(SpeechPhase.Loading, SpeechPhase.Playing, SpeechPhase.Paused, SpeechPhase.Error)
    val waitingForModel = activeHere && !speech.modelDownload.ready
    Column {
        HorizontalDivider(color = MaterialTheme.colorScheme.outline.copy(alpha = 0.35f))
        if (activeHere) {
            if (speech.phase == SpeechPhase.Error) {
                Text(
                    speech.error ?: stringResource(R.string.voice_engine_failed),
                    color = MaterialTheme.colorScheme.error,
                    style = MaterialTheme.typography.bodySmall,
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 20.dp, vertical = 8.dp),
                )
                Row(
                    Modifier.fillMaxWidth().padding(bottom = 6.dp),
                    horizontalArrangement = Arrangement.Center,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    TextButton(onClick = onListen) { Text(stringResource(R.string.retry)) }
                    IconButton(onClick = onStop) {
                        Icon(Icons.Filled.Stop, contentDescription = stringResource(R.string.stop))
                    }
                }
            } else if (waitingForModel) {
                ModelDownloadStatus(
                    state = speech.modelDownload,
                    onRetry = onRetryModel,
                    modifier = Modifier.padding(horizontal = 20.dp, vertical = 10.dp),
                )
                Row(
                    Modifier.fillMaxWidth().padding(bottom = 6.dp),
                    horizontalArrangement = Arrangement.Center,
                ) {
                    IconButton(onClick = onStop) {
                        Icon(Icons.Filled.Stop, contentDescription = stringResource(R.string.stop))
                    }
                }
            } else {
                if (speech.phase == SpeechPhase.Loading) {
                    LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
                } else {
                    LinearProgressIndicator(progress = { speech.progress }, modifier = Modifier.fillMaxWidth())
                }
                Row(
                    Modifier.fillMaxWidth().padding(horizontal = 20.dp, vertical = 8.dp),
                    horizontalArrangement = Arrangement.Center,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    if (speech.phase == SpeechPhase.Loading) {
                        Box(Modifier.size(48.dp), contentAlignment = Alignment.Center) {
                            CircularProgressIndicator(
                                modifier = Modifier.size(24.dp),
                                strokeWidth = 2.dp,
                            )
                        }
                    } else {
                        IconButton(onClick = onPauseResume) {
                            Icon(
                                if (speech.phase == SpeechPhase.Paused) Icons.Filled.PlayArrow else Icons.Filled.Pause,
                                contentDescription = stringResource(if (speech.phase == SpeechPhase.Paused) R.string.resume else R.string.pause),
                            )
                        }
                    }
                    Text(
                        if (speech.phase == SpeechPhase.Loading) {
                            stringResource(R.string.loading_audio)
                        } else {
                            stringResource(
                                R.string.speech_progress,
                                (speech.segmentIndex + 1).coerceAtMost(speech.segments.size),
                                speech.segments.size,
                            )
                        },
                        style = MaterialTheme.typography.labelMedium,
                        modifier = Modifier.padding(horizontal = 18.dp),
                    )
                    IconButton(onClick = onStop) {
                        Icon(Icons.Filled.Stop, contentDescription = stringResource(R.string.stop))
                    }
                }
            }
        } else {
            Box(Modifier.fillMaxWidth().height(70.dp), contentAlignment = Alignment.Center) {
                IconButton(
                    onClick = onPrevious,
                    enabled = hasPrevious,
                    modifier = Modifier.align(Alignment.CenterStart).padding(start = 12.dp),
                ) {
                    Icon(Icons.Outlined.ChevronLeft, contentDescription = stringResource(R.string.previous))
                }
                if (accessible) {
                    FilledIconButton(onClick = onListen, modifier = Modifier.size(48.dp)) {
                        Icon(Icons.AutoMirrored.Outlined.VolumeUp, contentDescription = stringResource(R.string.listen))
                    }
                }
                IconButton(
                    onClick = onNext,
                    enabled = hasNext,
                    modifier = Modifier.align(Alignment.CenterEnd).padding(end = 12.dp),
                ) {
                    Icon(Icons.Outlined.ChevronRight, contentDescription = stringResource(R.string.next))
                }
            }
        }
    }
}
