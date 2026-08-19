package com.rockhammerlabs.changdao.platform

import android.content.Context
import android.os.Bundle
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.speech.tts.Voice
import java.util.Locale
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

enum class SpeechPhase { Initializing, Idle, Loading, Playing, Paused, Error }

data class SpeechVoice(
    val id: String,
    val label: String,
    val locale: String,
    val offline: Boolean,
)

data class SpeechState(
    val phase: SpeechPhase = SpeechPhase.Initializing,
    val chapterNumber: Int? = null,
    val mode: String? = null,
    val segments: List<String> = emptyList(),
    val segmentIndex: Int = 0,
    val rangeStart: Int = 0,
    val rangeEnd: Int = 0,
    val voices: List<SpeechVoice> = emptyList(),
    val selectedVoiceId: String? = null,
    val modelDownload: ModelDownloadState = ModelDownloadState(),
    val error: String? = null,
) {
    val active: Boolean get() = phase == SpeechPhase.Playing || phase == SpeechPhase.Loading
    val completedSegments: Int get() = segmentIndex.coerceAtMost(segments.size)
    val progress: Float
        get() {
            if (segments.isEmpty()) return 0f
            val currentLength = segments.getOrNull(segmentIndex)?.length?.coerceAtLeast(1) ?: 1
            val currentFraction = rangeEnd.toFloat() / currentLength.toFloat()
            return ((completedSegments + currentFraction) / segments.size.toFloat()).coerceIn(0f, 1f)
        }
}

interface SpeechController : AutoCloseable {
    val state: StateFlow<SpeechState>
    fun play(chapterNumber: Int, mode: String, lines: List<String>, rate: Float, startIndex: Int = 0)
    fun togglePause()
    fun stop()
    fun selectVoice(id: String): Boolean
    fun previewVoice(id: String, sample: String, rate: Float)
    fun setPlaybackForeground(isForeground: Boolean) = Unit
}

class AndroidSpeechController(context: Context) : SpeechController, TextToSpeech.OnInitListener {
    private val appContext = context.applicationContext
    private val _state = MutableStateFlow(SpeechState())
    override val state: StateFlow<SpeechState> = _state.asStateFlow()
    private val tts = TextToSpeech(appContext, this)
    private var queuedAfterInit: (() -> Unit)? = null

    override fun onInit(status: Int) {
        if (status != TextToSpeech.SUCCESS) {
            _state.value = _state.value.copy(
                phase = SpeechPhase.Error,
                error = appContext.getString(R.string.tts_unavailable),
            )
            return
        }
        tts.language = Locale.US
        tts.setOnUtteranceProgressListener(listener)
        val voices = tts.voices.orEmpty()
            .filter { it.locale.language == Locale.ENGLISH.language }
            .sortedWith(compareBy<Voice>({ it.isNetworkConnectionRequired }, { it.locale != Locale.US }, Voice::getName))
            .map { voice ->
                SpeechVoice(
                    id = voice.name,
                    label = voiceLabel(voice),
                    locale = voice.locale.toLanguageTag(),
                    offline = !voice.isNetworkConnectionRequired,
                )
            }
        val preferred = tts.voice?.name?.takeIf { current -> voices.any { it.id == current } }
            ?: voices.firstOrNull { it.locale == Locale.US.toLanguageTag() && it.offline }?.id
            ?: voices.firstOrNull()?.id
        preferred?.let(::selectVoice)
        _state.value = _state.value.copy(
            phase = SpeechPhase.Idle,
            voices = voices,
            selectedVoiceId = preferred,
        )
        queuedAfterInit?.also { queuedAfterInit = null }?.invoke()
    }

    override fun play(
        chapterNumber: Int,
        mode: String,
        lines: List<String>,
        rate: Float,
        startIndex: Int,
    ) {
        val segments = SpeechSegmenter.segments(lines)
        if (_state.value.phase == SpeechPhase.Initializing) {
            queuedAfterInit = { play(chapterNumber, mode, lines, rate, startIndex) }
            return
        }
        if (segments.isEmpty()) return
        tts.stop()
        tts.setSpeechRate(rate.coerceIn(0.75f, 1.35f))
        val first = startIndex.coerceIn(0, segments.lastIndex)
        _state.value = _state.value.copy(
            phase = SpeechPhase.Loading,
            chapterNumber = chapterNumber,
            mode = mode,
            segments = segments,
            segmentIndex = first,
            rangeStart = 0,
            rangeEnd = 0,
            error = null,
        )
        enqueue(segments, first)
    }

    override fun togglePause() {
        when (_state.value.phase) {
            SpeechPhase.Playing, SpeechPhase.Loading -> {
                tts.stop()
                _state.value = _state.value.copy(phase = SpeechPhase.Paused)
            }
            SpeechPhase.Paused -> {
                val current = _state.value
                enqueue(current.segments, current.segmentIndex)
            }
            else -> Unit
        }
    }

    override fun stop() {
        queuedAfterInit = null
        tts.stop()
        _state.value = _state.value.copy(
            phase = SpeechPhase.Idle,
            chapterNumber = null,
            mode = null,
            segments = emptyList(),
            segmentIndex = 0,
            rangeStart = 0,
            rangeEnd = 0,
        )
    }

    override fun selectVoice(id: String): Boolean {
        val voice = tts.voices?.firstOrNull { it.name == id } ?: return false
        val result = tts.setVoice(voice)
        if (result == TextToSpeech.SUCCESS) {
            _state.value = _state.value.copy(selectedVoiceId = id)
            return true
        }
        return false
    }

    override fun previewVoice(id: String, sample: String, rate: Float) {
        stop()
        selectVoice(id)
        tts.setSpeechRate(rate.coerceIn(0.75f, 1.35f))
        tts.speak(sample, TextToSpeech.QUEUE_FLUSH, Bundle(), PreviewUtteranceId)
    }

    private fun enqueue(segments: List<String>, startIndex: Int) {
        if (segments.isEmpty() || startIndex !in segments.indices) return
        _state.value = _state.value.copy(phase = SpeechPhase.Loading)
        segments.drop(startIndex).forEachIndexed { offset, text ->
            val utteranceId = "$ReadingUtterancePrefix${startIndex + offset}"
            tts.speak(
                text,
                if (offset == 0) TextToSpeech.QUEUE_FLUSH else TextToSpeech.QUEUE_ADD,
                Bundle(),
                utteranceId,
            )
        }
    }

    private val listener = object : UtteranceProgressListener() {
        override fun onStart(utteranceId: String) {
            val index = utteranceId.segmentIndex() ?: return
            _state.value = _state.value.copy(
                phase = SpeechPhase.Playing,
                segmentIndex = index,
                rangeStart = 0,
                rangeEnd = 0,
            )
        }

        override fun onRangeStart(utteranceId: String, start: Int, end: Int, frame: Int) {
            val index = utteranceId.segmentIndex() ?: return
            _state.value = _state.value.copy(
                phase = SpeechPhase.Playing,
                segmentIndex = index,
                rangeStart = start,
                rangeEnd = end,
            )
        }

        override fun onDone(utteranceId: String) {
            val index = utteranceId.segmentIndex() ?: return
            if (index >= _state.value.segments.lastIndex) stop()
        }

        @Deprecated("Deprecated in Java")
        @Suppress("DEPRECATION")
        override fun onError(utteranceId: String) {
            handleSpeechError()
        }

        override fun onError(utteranceId: String, errorCode: Int) {
            handleSpeechError()
        }

        private fun handleSpeechError() {
            _state.value = _state.value.copy(
                phase = SpeechPhase.Error,
                error = appContext.getString(R.string.tts_failed),
            )
        }
    }

    override fun close() {
        tts.stop()
        tts.shutdown()
    }

    private fun voiceLabel(voice: Voice): String {
        val region = voice.locale.displayCountry.takeIf(String::isNotBlank) ?: voice.locale.toLanguageTag()
        val availability = appContext.getString(
            if (voice.isNetworkConnectionRequired) R.string.voice_online else R.string.voice_offline,
        )
        return appContext.getString(
            R.string.voice_description,
            region,
            availability,
            voice.name.substringAfterLast('-'),
        )
    }

    private fun String.segmentIndex(): Int? =
        takeIf { it.startsWith(ReadingUtterancePrefix) }
            ?.removePrefix(ReadingUtterancePrefix)
            ?.toIntOrNull()

    private companion object {
        const val ReadingUtterancePrefix = "chang-dao-segment-"
        const val PreviewUtteranceId = "chang-dao-preview"
    }
}
