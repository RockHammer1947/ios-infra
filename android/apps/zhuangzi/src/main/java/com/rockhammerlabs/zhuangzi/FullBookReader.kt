package com.rockhammerlabs.zhuangzi

import android.content.Context
import android.content.SharedPreferences
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.clickable
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LifecycleEventObserver
import com.rockhammerlabs.changdao.platform.*
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.rockhammerlabs.classics.purchases.PurchaseState
import com.rockhammerlabs.classics.purchases.PurchaseAvailabilityPolicy

@Composable
fun FullBookHome(tab: String, purchase: PurchaseState, onPurchase: () -> Unit, onRestore: () -> Unit, preferences: SharedPreferences? = null) {
    val context = LocalContext.current
    val uriHandler = LocalUriHandler.current
    val prefs = remember(preferences) { preferences ?: context.getSharedPreferences("zhuangzi-reader", Context.MODE_PRIVATE) }
    val catalog = remember { runCatching { FullBookCatalog.load(context.assets) } }
    var chinese by remember { mutableStateOf(prefs.getBoolean("chinese", false)) }
    var trial by remember { mutableStateOf(ChapterTrial(prefs.getStringSet("free-chapters", emptySet())!!.toSet())) }
    var bookmarks by remember { mutableStateOf(prefs.getStringSet("bookmarks", emptySet())!!.toSet()) }
    var selected by remember { mutableStateOf<BookChapter?>(null) }
    var layer by remember { mutableStateOf("Text") }
    var storyID by remember { mutableStateOf<Int?>(null) }
    val models = remember { RemoteModelRuntime.manager(context) }
    val speech = remember { MeloSpeechController(context, models) }
    LaunchedEffect(speech) { prefs.getString("english-voice", "en-us")?.let(speech::selectVoice) }
    val voice by speech.state.collectAsState()
    val download by models.state.collectAsState()
    var showVoiceConsent by remember { mutableStateOf(false) }
    var pendingNarration by remember { mutableStateOf(false) }
    var pendingPreview by remember { mutableStateOf<String?>(null) }
    var inForeground by remember { mutableStateOf(true) }
    var notices by remember { mutableStateOf<String?>(null) }
    val noticesTitle = if (chinese) "第三方许可" else "Third-Party Notices"
    if (notices != null) AlertDialog(
        onDismissRequest = { notices = null },
        title = { Text(noticesTitle) },
        text = {
            LazyColumn(Modifier.heightIn(max = 400.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                items(notices.orEmpty().split("\n\n")) { paragraph ->
                    SelectionContainer {
                        Text(paragraph, fontSize = 12.sp, fontFamily = FontFamily.Monospace)
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = { notices = null }) { Text(if (chinese) "关闭" else "Close") } },
    )
    val narrationMode = if (layer == "Stories") "Stories:${storyID ?: 0}" else layer
    val currentStory = selected?.stories?.firstOrNull { it.id == storyID }?.en
    val narrationLines = when (layer) {
        "Stories" -> currentStory?.let { listOf(it.title) + it.paragraphs + "The wisdom in the story" + it.wisdom } ?: emptyList()
        "Reflection" -> selected?.en?.reflection?.split("\n") ?: emptyList()
        "Text" -> selected?.en?.text?.split("\n") ?: emptyList()
        else -> emptyList()
    }.filter { it.isNotBlank() }
    val narrationAllowed = !chinese && selected?.let { trial.canRead(it.id, purchase.unlocked) } == true && narrationLines.isNotEmpty()
    val narrationActive = narrationAllowed && voice.chapterNumber == selected?.number && voice.mode == narrationMode
    DisposableEffect(speech) {
        val owner = context as? LifecycleOwner
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_RESUME) {
                inForeground = true
                speech.setPlaybackForeground(true)
            }
            if (event == Lifecycle.Event.ON_PAUSE) {
                inForeground = false
                if (speech.state.value.phase == SpeechPhase.Playing) speech.togglePause()
                speech.setPlaybackForeground(false)
            }
        }
        owner?.lifecycle?.addObserver(observer)
        speech.setPlaybackForeground(owner?.lifecycle?.currentState?.isAtLeast(Lifecycle.State.RESUMED) != false)
        onDispose { owner?.lifecycle?.removeObserver(observer); speech.close() }
    }
    LaunchedEffect(selected?.id, layer, storyID, chinese, tab) {
        pendingNarration = false
        pendingPreview = null
        showVoiceConsent = false
        speech.stop()
    }
    fun beginNarration() {
        if (narrationAllowed && inForeground) {
            pendingNarration = false
            speech.play(selected!!.number, narrationMode, narrationLines, 1f)
        }
    }
    if (showVoiceConsent) AlertDialog(
        onDismissRequest = { showVoiceConsent = false; pendingPreview = null },
        title = { Text("Prepare your English voice") },
        text = { Text("Download about 175 MB once to listen offline. Preparation can continue in the background and resumes after interruption. This may use mobile data. No text is sent to a speech service.") },
        confirmButton = {
            TextButton(onClick = {
                showVoiceConsent = false
                prefs.edit().putBoolean("voice-download-consent", true).apply()
                pendingNarration = pendingPreview == null
                models.retry()
            }) { Text("Download and prepare voice") }
        },
        dismissButton = { TextButton(onClick = { showVoiceConsent = false; pendingPreview = null }) { Text("Not now") } },
    )
    LaunchedEffect(download.ready, pendingPreview, inForeground, showVoiceConsent) {
        val id = pendingPreview
        if (download.ready && id != null && inForeground && !showVoiceConsent && !chinese && tab == "Settings") {
            pendingPreview = null
            speech.previewVoice(id, "Let your mind wander, and see what you notice along the way.", 1f)
        }
    }
    LaunchedEffect(download.ready, pendingNarration, inForeground) {
        if (download.ready && pendingNarration && narrationAllowed && inForeground) beginNarration()
    }
    val chapters = catalog.getOrNull()
    LaunchedEffect(tab) { selected = null; notices = null }
    BackHandler(selected != null) { selected = null }
    fun label(zh: String, en: String) = if (chinese) zh else en
    fun title(c: BookChapter) = if (chinese) c.zh.title else c.en.title
    fun displayNotices(asset: String) {
        pendingPreview = null
        pendingNarration = false
        showVoiceConsent = false
        speech.stop()
        notices = runCatching {
            context.assets.open(asset).bufferedReader().use { it.readText() }
        }.getOrElse { label("暂时无法读取许可说明，请联系 hello@rockhammerlabs.com。", "Notices could not be loaded. Please contact hello@rockhammerlabs.com.") }
    }
    if (chapters == null) {
        Column(Modifier.padding(24.dp)) {
            Text(label("暂时无法读取书籍内容", "Unable to open the book"))
            Text(label("请重新打开应用。已选章节不会丢失。", "Please reopen the app. Your chapter choices are saved."))
        }
        return
    }
    val chapter = selected
    val listState = rememberLazyListState()
    LaunchedEffect(selected?.id, layer, storyID) { listState.scrollToItem(0) }
    LazyColumn(state = listState, modifier = Modifier.fillMaxSize().testTag("zhuangzi.book.list").padding(horizontal = 24.dp),
        contentPadding = PaddingValues(vertical = 24.dp), verticalArrangement = Arrangement.spacedBy(20.dp)) {
        if (chapter == null) {
            item { Text("Zhuangzi", fontSize = 34.sp, lineHeight = 42.sp, fontFamily = FontFamily.Serif) }
            if (tab == "Settings") {
                item {
                    Row {
                        TextButton(onClick = { chinese = false; prefs.edit().putBoolean("chinese", false).apply() }) { Text("English") }
                        TextButton(onClick = { chinese = true; prefs.edit().putBoolean("chinese", true).apply() }) { Text("中文") }
                    }
                }
                item { Text(label("已选免费章节：", "Free chapters chosen: ") + trial.selected.size + "/3") }
                if (!chinese) item {
                    EnglishVoicePicker(voice.voices, voice.selectedVoiceId) { id ->
                        pendingNarration = false
                        speech.stop()
                        if (speech.selectVoice(id)) {
                            prefs.edit().putString("english-voice", id).apply()
                            pendingPreview = id
                            if (!download.ready) {
                                if (prefs.getBoolean("voice-download-consent", false)) models.retry()
                                else showVoiceConsent = true
                            }
                        }
                    }
                    if (pendingPreview != null && !showVoiceConsent) {
                        LinearProgressIndicator(progress = { download.progress }, modifier = Modifier.fillMaxWidth())
                        Text(if (download.error != null) "Unable to prepare voice. Choose a voice to try again." else "Preparing voice · ${(download.progress * 100).toInt()}%")
                    }
                    if (voice.mode == "Preview" && voice.phase in listOf(SpeechPhase.Loading, SpeechPhase.Playing, SpeechPhase.Paused)) {
                        TextButton(onClick = { pendingPreview = null; speech.stop() }) { Text("Stop preview") }
                    }
                    if (voice.mode == "Preview" && voice.error != null) Text("Voice preview failed. Choose a voice to try again.")
                }
                item { FullBookPurchase(purchase, onPurchase, onRestore, chinese) }
                item {
                    Text(label("隐私与支持", "Privacy and Support"), style = MaterialTheme.typography.titleMedium)
                    Text(label(
                        "我们不会上传阅读或收听记录用于统计。购买由 Google Play 处理，Google Play 可能收集支付诊断信息。",
                        "We don’t send your reading or listening activity for analytics. Google Play handles purchases and may collect billing diagnostics.",
                    ))
                    TextButton(onClick = { uriHandler.openUri("https://rockhammerlabs.com/zhuangzi/privacy/") }) {
                        Text(label("隐私政策", "Privacy Policy"))
                    }
                    TextButton(onClick = { uriHandler.openUri("https://rockhammerlabs.com/zhuangzi/support/") }) {
                        Text(label("联系支持", "Contact Support"))
                    }
                    TextButton(onClick = { displayNotices("Legal/THIRD_PARTY_NOTICES-Android.txt") }) { Text(noticesTitle) }
                    TextButton(onClick = { displayNotices("Legal/ONNXRUNTIME_THIRD_PARTY_NOTICES.txt") }) {
                        Text(label("ONNX Runtime 第三方许可", "ONNX Runtime Third-Party Notices"))
                    }
                    Text(label("古文原作属于公有领域。英文正文参考 Giles 1889 译本重写，白话、解读与故事由本项目编辑。", "The classical source and Giles's 1889 translation are in the public domain. Reading texts have been adapted, with separately edited reflections and story retellings."), style = MaterialTheme.typography.bodySmall)
                    TextButton(onClick = { uriHandler.openUri("https://www.gutenberg.org/ebooks/59709") }) {
                        Text("Project Gutenberg · Herbert A. Giles")
                    }
                }
            } else {
                item { Text(label("任选三篇免费阅读", "Choose any three chapters free")) }
                items(chapters.filter { tab != "Saved" || it.id in bookmarks }, key = { it.id }) { c ->
                    Column(Modifier.fillMaxWidth().clickable {
                        selected = c; layer = "Text"; storyID = null
                    }.padding(vertical = 12.dp)) {
                        Text("%02d · %s".format(c.number, title(c)), fontSize = 22.sp, lineHeight = 30.sp, fontFamily = FontFamily.Serif)
                        Text(label("故事 ", "Stories: ") + c.stories.size +
                            if (trial.canRead(c.id, purchase.unlocked)) label(" · 已解锁", " · Available") else "")
                    }
                    HorizontalDivider()
                }
            }
        } else {
            item {
                Row {
                    TextButton(onClick = { selected = null }) { Text(label("返回", "Back")) }
                    Spacer(Modifier.weight(1f))
                    TextButton(onClick = {
                        bookmarks = if (chapter.id in bookmarks) bookmarks - chapter.id else bookmarks + chapter.id
                        prefs.edit().putStringSet("bookmarks", bookmarks).apply()
                    }) { Text(if (chapter.id in bookmarks) "★" else "☆") }
                }
                Text(title(chapter), fontSize = 32.sp, lineHeight = 40.sp, fontFamily = FontFamily.Serif)
            }
            if (!trial.canRead(chapter.id, purchase.unlocked)) {
                item { Text(label("任选三篇，包含本篇所有故事、原文与解读。已选篇章可以反复阅读。", "Choose any three chapters, including every story, text and reflection. Your choices remain available.")) }
                if (trial.remaining > 0) item {
                    Button(onClick = {
                        trial = trial.select(chapter.id)
                        prefs.edit().putStringSet("free-chapters", trial.selected).apply()
                    }) { Text(label("免费解锁本篇", "Choose this chapter") + " · " + trial.remaining) }
                }
                item { FullBookPurchase(purchase, onPurchase, onRestore, chinese) }
            } else {
                item {
                    Row {
                        listOf("Text", "Reflection", "Stories").forEach { l ->
                            TextButton(onClick = { layer = l; storyID = null }) {
                                Text(if (chinese) when (l) { "Text" -> "原文"; "Reflection" -> "解读"; else -> "故事" } else l)
                            }
                        }
                        if (chinese) TextButton(onClick = { layer = "Plain" }) { Text("白话") }
                    }
                }
                val edition = if (chinese) chapter.zh else chapter.en
                if (narrationAllowed) item {
                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Row {
                            Button(onClick = {
                                if (narrationActive && voice.phase in listOf(SpeechPhase.Playing, SpeechPhase.Paused, SpeechPhase.Loading)) speech.togglePause()
                                else if (download.ready) beginNarration()
                                else if (!prefs.getBoolean("voice-download-consent", false)) showVoiceConsent = true
                                else { pendingNarration = true; models.retry() }
                            }) {
                                Text(when {
                                    pendingNarration -> "Preparing voice"
                                    narrationActive && voice.phase == SpeechPhase.Loading -> "Preparing voice"
                                    narrationActive && voice.phase == SpeechPhase.Playing -> "Pause"
                                    narrationActive && voice.phase == SpeechPhase.Paused -> "Resume"
                                    else -> "Listen"
                                })
                            }
                            if (narrationActive || pendingNarration) TextButton(onClick = { pendingNarration = false; speech.stop() }) { Text("Stop") }
                        }
                        if (pendingNarration && !download.ready) {
                            LinearProgressIndicator(progress = { download.progress }, modifier = Modifier.fillMaxWidth())
                            Text(if (download.error != null) "Unable to prepare voice. Check your connection and try again." else "Preparing voice · ${(download.progress * 100).toInt()}%")
                        }
                        if (narrationActive) {
                            LinearProgressIndicator(progress = { voice.progress }, modifier = Modifier.fillMaxWidth())
                            voice.error?.let { Text("Voice playback failed. Please try again.") }
                        }
                    }
                }
                if (layer == "Stories") {
                    items(chapter.stories, key = { it.id }) { s ->
                        val e = if (chinese) s.zh else s.en
                        Text(e.title, fontSize = 23.sp, lineHeight = 31.sp, fontFamily = FontFamily.Serif,
                            modifier = Modifier.fillMaxWidth().clickable { storyID = if (storyID == s.id) null else s.id }.padding(vertical = 10.dp))
                        if (storyID == s.id) {
                            e.paragraphs.forEachIndexed { i, text ->
                                BookParagraph(text, if (narrationActive) NarrationHighlight.prefix(narrationLines, i + 1, voice.segmentIndex, voice.rangeEnd) else 0)
                            }
                            Text(label("蕴含的智慧", "The wisdom in the story"), fontSize = 21.sp)
                            e.wisdom.forEachIndexed { i, text ->
                                BookParagraph(text, if (narrationActive) NarrationHighlight.prefix(narrationLines, e.paragraphs.size + 2 + i, voice.segmentIndex, voice.rangeEnd) else 0)
                            }
                        }
                    }
                } else {
                    val text = when (layer) { "Reflection" -> edition.reflection; "Plain" -> edition.plain; else -> edition.text }
                    val paragraphs = text.split("\n").filter { it.isNotBlank() }
                    items(paragraphs.size) { i ->
                        BookParagraph(paragraphs[i], if (narrationActive) NarrationHighlight.prefix(narrationLines, i, voice.segmentIndex, voice.rangeEnd) else 0)
                    }
                }
                item {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                        TextButton(enabled = chapter.number > 1, onClick = {
                            selected = chapters[chapter.number - 2]; storyID = null
                        }) { Text(label("上一篇", "Previous")) }
                        TextButton(enabled = chapter.number < chapters.size, onClick = {
                            selected = chapters[chapter.number]; storyID = null
                        }) { Text(label("下一篇", "Next")) }
                    }
                }
            }
        }
    }
}

@Composable internal fun EnglishVoicePicker(voices: List<SpeechVoice>, selected: String?, onSelect: (String) -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text("English voice", style = MaterialTheme.typography.titleMedium)
        Text("Choose a voice to hear a short preview.", style = MaterialTheme.typography.bodySmall)
        voices.forEach { voice ->
            Row(Modifier.fillMaxWidth().clickable { onSelect(voice.id) }.padding(vertical = 6.dp)) {
                RadioButton(selected = voice.id == selected, onClick = { onSelect(voice.id) })
                Text(voice.label, modifier = Modifier.padding(top = 12.dp))
            }
        }
    }
}

@Composable private fun BookParagraph(text: String, highlighted: Int = 0) {
    val styled = androidx.compose.ui.text.buildAnnotatedString {
        append(text)
        if (highlighted > 0) addStyle(
            androidx.compose.ui.text.SpanStyle(color = androidx.compose.ui.graphics.Color(0xFF5CB8A6)),
            0, highlighted.coerceAtMost(text.length),
        )
    }
    Text(styled, fontSize = 19.sp, lineHeight = 30.sp, fontFamily = FontFamily.Serif)
}

@Composable private fun FullBookPurchase(state: PurchaseState, buy: () -> Unit, restore: () -> Unit, chinese: Boolean) {
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        if (state.unlocked) Text(if (chinese) "全书已解锁" else "Full book unlocked")
        else Button(enabled = !state.loading && !state.purchasing, onClick = buy) {
            Text((if (chinese) "一次解锁全书" else "Unlock the full book") +
                if (state.productAvailable) " · " + state.price else "")
        }
        TextButton(onClick = restore, enabled = !state.loading) { Text(if (chinese) "恢复购买" else "Restore Purchases") }
        Text(if (chinese) "一次购买，无订阅。" else "One purchase. No subscription.")
        state.message?.let {
            Text(zhuangziPurchaseStatusText(it, chinese), modifier = Modifier.semantics {
                liveRegion = LiveRegionMode.Polite
            })
        }
    }
}
