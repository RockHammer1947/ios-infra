package com.rockhammerlabs.changdao

import android.app.Activity
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.rockhammerlabs.changdao.content.Chapter
import com.rockhammerlabs.changdao.content.ContentEdition
import com.rockhammerlabs.changdao.content.ReadingMode
import com.rockhammerlabs.changdao.platform.AppTheme
import com.rockhammerlabs.changdao.platform.BillingState
import com.rockhammerlabs.changdao.platform.ReaderPreferences
import com.rockhammerlabs.changdao.platform.SpeechState
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import java.security.MessageDigest
import java.util.Locale

enum class HomeTab { Today, Chapters, Bookmarks, Settings }

class ChangDaoViewModel(private val container: AppContainer) : ViewModel() {
    val chapters: List<Chapter> = container.content.allChapters()
    val edition: ContentEdition = container.content.edition
    val preferences: StateFlow<ReaderPreferences> = container.preferences.preferences.stateIn(
        viewModelScope,
        SharingStarted.WhileSubscribed(5_000),
        ReaderPreferences(),
    )
    val billing: StateFlow<BillingState> = combine(
        container.billing.state,
        container.entitlements.reviewAccess,
    ) { billing, reviewAccess ->
        if (reviewAccess) billing.copy(unlocked = true) else billing
    }.stateIn(
        viewModelScope,
        SharingStarted.Eagerly,
        container.billing.state.value,
    )
    val speech: StateFlow<SpeechState> = container.speech.state

    var homeTab by mutableStateOf(HomeTab.Today)
        private set
    var openChapterNumber by mutableStateOf<Int?>(null)
        private set
    var readingMode by mutableStateOf(ReadingMode.Text)
        private set
    var bookmarkFeedback by mutableStateOf<Boolean?>(null)
        private set
    var revealedLines by mutableStateOf<Set<Int>>(emptySet())
        private set
    var firstVisibleChapter by mutableIntStateOf(1)
        private set

    init {
        viewModelScope.launch {
            val initial = container.preferences.preferences.first()
            val cachedFullAccess = container.entitlements.cachedFullAccess.first()
            firstVisibleChapter = initial.lastChapter
            container.billing.connect(cachedFullAccess)
            initial.selectedVoiceId?.let(container.speech::selectVoice)
        }
    }

    fun selectTab(tab: HomeTab) {
        homeTab = tab
    }

    fun openChapter(number: Int) {
        openChapterNumber = number.coerceIn(1, chapters.size)
        readingMode = ReadingMode.Text
        revealedLines = emptySet()
        viewModelScope.launch { container.preferences.setLastChapter(number) }
    }

    fun closeReader() {
        container.speech.stop()
        openChapterNumber = null
    }

    fun goToChapter(delta: Int) {
        val current = openChapterNumber ?: return
        val target = current + delta
        if (target !in 1..chapters.size) return
        container.speech.stop()
        openChapter(target)
    }

    fun changeReadingMode(mode: ReadingMode) {
        if (mode == readingMode) return
        container.speech.stop()
        readingMode = mode
    }

    fun isAccessible(number: Int, billingState: BillingState): Boolean =
        number <= FreeChapterCount || billingState.unlocked

    fun toggleBookmark(number: Int) {
        viewModelScope.launch {
            val added = container.preferences.toggleBookmark(number)
            bookmarkFeedback = added
            kotlinx.coroutines.delay(1_300)
            if (bookmarkFeedback == added) bookmarkFeedback = null
        }
    }

    fun toggleReveal(index: Int) {
        revealedLines = if (index in revealedLines) revealedLines - index else revealedLines + index
    }

    fun toggleListen(chapter: Chapter, rate: Double) {
        val state = speech.value
        val modeName = readingMode.name
        if (state.chapterNumber == chapter.number && state.mode == modeName) {
            container.speech.togglePause()
            return
        }
        val lines = when (readingMode) {
            ReadingMode.Text -> chapter.original
            ReadingMode.Interpretation -> chapter.interpretationSpeechLines(edition.speech.quotePrefix)
        }
        container.speech.play(chapter.number, modeName, lines, rate.toFloat())
    }

    fun stopSpeech() = container.speech.stop()

    fun retryModelDownload() = container.models.retry()

    fun selectVoice(id: String, rate: Double, previewSample: String) {
        container.speech.previewVoice(
            id,
            previewSample,
            rate.toFloat(),
        )
        viewModelScope.launch { container.preferences.setSelectedVoice(id) }
    }

    fun purchase(activity: Activity) {
        container.billing.launchPurchase(activity)
    }

    fun restorePurchases() = container.billing.refresh()

    fun enableReviewAccess(code: String): Boolean {
        val digest = MessageDigest.getInstance("SHA-256")
            .digest(code.trim().lowercase(Locale.ROOT).toByteArray())
            .joinToString(separator = "") { byte -> "%02x".format(byte) }
        if (digest != ReviewAccessCodeSha256) return false

        viewModelScope.launch { container.entitlements.enableReviewAccess() }
        return true
    }

    fun setTheme(theme: AppTheme) {
        viewModelScope.launch { container.preferences.setTheme(theme) }
    }

    fun setFontScale(scale: Double) {
        viewModelScope.launch { container.preferences.setFontScale(scale) }
    }

    fun setSpeechRate(rate: Double) {
        viewModelScope.launch { container.preferences.setSpeechRate(rate) }
    }

    override fun onCleared() {
        container.billing.close()
        container.speech.close()
    }

    companion object {
        const val FreeChapterCount = 5
        private const val ReviewAccessCodeSha256 =
            "ca5077ac1bb3cdc80128ddb747a113a766d9e06e62c9334855338aed75a224fd"

        fun factory(container: AppContainer): ViewModelProvider.Factory =
            object : ViewModelProvider.Factory {
                @Suppress("UNCHECKED_CAST")
                override fun <T : ViewModel> create(modelClass: Class<T>): T =
                    ChangDaoViewModel(container) as T
            }
    }
}
