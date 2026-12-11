package com.rockhammerlabs.changdao.platform

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioManager
import android.media.AudioTrack
import com.k2fsa.sherpa.onnx.OfflineTts
import com.k2fsa.sherpa.onnx.OfflineTtsConfig
import com.k2fsa.sherpa.onnx.OfflineTtsModelConfig
import com.k2fsa.sherpa.onnx.OfflineTtsVitsModelConfig
import java.io.File
import java.util.concurrent.atomic.AtomicInteger
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.joinAll
import kotlinx.coroutines.launch

/**
 * On-device MeloTTS playback shared with the iOS edition. Synthesis and audio
 * output run on separate coroutines with a four-segment queue, so the model can
 * prepare upcoming speech while the current sentence is playing.
 *
 * The model payload is downloaded after install and initialized from its
 * absolute release directory. There is deliberately no system-TTS fallback:
 * model and engine errors remain visible so text is never handed to a voice
 * service whose network behavior the app cannot guarantee.
 */
class MeloSpeechController(
    context: Context,
    private val models: RemoteModelAvailability = RemoteModelRuntime.manager(context),
    private val deliveryLogger: ModelDeliveryLogger = AndroidModelDeliveryLogger,
    private val beforeEngineInitialization: (File) -> Unit = {},
) : SpeechController {
    private val appContext = context.applicationContext
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
    private val generation = AtomicInteger(0)
    private val voices = listOf(
        MeloVoice("en-us", 0, R.string.voice_american, "en-US"),
        MeloVoice("en-br", 1, R.string.voice_british, "en-GB"),
        MeloVoice("en-in", 2, R.string.voice_indian, "en-IN"),
        MeloVoice("en-au", 3, R.string.voice_australian, "en-AU"),
    )
    private val _state = MutableStateFlow(
        SpeechState(
            phase = SpeechPhase.Idle,
            voices = voices.map { it.asSpeechVoice(appContext) },
            selectedVoiceId = voices.first().id,
            modelDownload = models.state.value,
        ),
    )
    override val state: StateFlow<SpeechState> = _state.asStateFlow()

    @Volatile private var offlineTts: OfflineTts? = null
    @Volatile private var audioTrack: AudioTrack? = null
    @Volatile private var pauseRequested = false
    @Volatile private var playbackForeground = false
    @Volatile private var closed = false
    private val pendingModelSpeech = PendingSpeechGate<PendingSpeech>()
    private var modelStateJob: Job? = null
    private var engineInitJob: Job? = null
    private var playbackJob: Job? = null
    private var queuedAfterInit: (() -> Unit)? = null
    private var selectedVoiceId: String = voices.first().id

    init {
        modelStateJob = scope.launch {
            models.state.collectLatest { download ->
                _state.update { it.copy(modelDownload = download) }
                if (download.ready) {
                    pendingModelSpeech.takeWhenReadyIf { pending ->
                        playbackForeground && isPendingContextCurrent(pending)
                    }?.let(::executePending)
                }
            }
        }
    }

    override fun play(
        chapterNumber: Int,
        mode: String,
        lines: List<String>,
        rate: Float,
        startIndex: Int,
    ) {
        val segments = SpeechSegmenter.segments(lines)
        if (segments.isEmpty()) return
        if (!playbackForeground) return
        val pending = PendingSpeech.Play(
            chapterNumber = chapterNumber,
            mode = mode,
            segments = segments,
            rate = rate,
            startIndex = startIndex.coerceIn(0, segments.lastIndex),
        )
        publishPendingState(pending)
        if (!models.state.value.ready || models.readyDirectory() == null) {
            pendingModelSpeech.replace(pending)
            models.ensureDownload()
            return
        }
        executePending(pending)
    }

    override fun togglePause() {
        when (_state.value.phase) {
            SpeechPhase.Loading -> {
                if (playbackJob == null) {
                    pendingModelSpeech.cancel()
                    queuedAfterInit = null
                    finishPlayback()
                    return
                }
                pauseRequested = true
                audioTrack?.pause()
                _state.update { it.copy(phase = SpeechPhase.Paused) }
            }
            SpeechPhase.Playing -> {
                pauseRequested = true
                audioTrack?.pause()
                _state.update { it.copy(phase = SpeechPhase.Paused) }
            }
            SpeechPhase.Paused -> {
                pauseRequested = false
                val track = audioTrack
                if (track == null) {
                    _state.update { it.copy(phase = SpeechPhase.Loading) }
                } else {
                    track.play()
                    _state.update { it.copy(phase = SpeechPhase.Playing) }
                }
            }
            else -> Unit
        }
    }

    override fun stop() {
        pendingModelSpeech.cancel()
        queuedAfterInit = null
        cancelPlayback(resetState = true)
    }

    override fun selectVoice(id: String): Boolean {
        if (voices.none { it.id == id }) return false
        selectedVoiceId = id
        _state.update { it.copy(selectedVoiceId = id) }
        return true
    }

    override fun previewVoice(id: String, sample: String, rate: Float) {
        if (!selectVoice(id) || sample.isBlank()) return
        if (!playbackForeground) return
        pendingModelSpeech.cancel()
        queuedAfterInit = null
        cancelPlayback(resetState = false)
        val pending = PendingSpeech.Preview(id, sample, rate)
        publishPendingState(pending)
        if (!models.state.value.ready || models.readyDirectory() == null) {
            pendingModelSpeech.replace(pending)
            models.ensureDownload()
            return
        }
        executePending(pending)
    }

    override fun setPlaybackForeground(isForeground: Boolean) {
        playbackForeground = isForeground
        if (!isForeground) {
            pendingModelSpeech.cancel()
            queuedAfterInit = null
            if (_state.value.phase == SpeechPhase.Loading) {
                cancelPlayback(resetState = true)
            }
        }
    }

    private fun executePending(pending: PendingSpeech) {
        if (closed || !playbackForeground || !isPendingContextCurrent(pending)) return
        if (offlineTts == null) {
            initializeEngineThen(pending)
            return
        }
        when (pending) {
            is PendingSpeech.Play -> startPlayback(
                chapterNumber = pending.chapterNumber,
                mode = pending.mode,
                segments = pending.segments,
                rate = pending.rate,
                startIndex = pending.startIndex,
            )
            is PendingSpeech.Preview -> startPlayback(
                chapterNumber = null,
                mode = PreviewMode,
                segments = listOf(pending.sample),
                rate = pending.rate,
                startIndex = 0,
            )
        }
    }

    private fun initializeEngineThen(pending: PendingSpeech) {
        if (closed) return
        val modelDirectory = models.readyDirectory()
        if (!models.state.value.ready || modelDirectory == null) {
            pendingModelSpeech.replace(pending)
            models.ensureDownload()
            return
        }
        queuedAfterInit = {
            if (playbackForeground && isPendingContextCurrent(pending)) executePending(pending)
        }
        _state.value = _state.value.copy(phase = SpeechPhase.Loading, error = null)
        if (engineInitJob?.isActive == true) return
        engineInitJob = scope.launch {
            try {
                beforeEngineInitialization(modelDirectory)
                val engine = createMeloEngine(modelDirectory)
                if (closed) {
                    engine.release()
                    return@launch
                }
                offlineTts = engine
                _state.value = _state.value.copy(
                    phase = SpeechPhase.Idle,
                    selectedVoiceId = selectedVoiceId,
                    error = null,
                )
                queuedAfterInit.also { queuedAfterInit = null }?.invoke()
            } catch (error: CancellationException) {
                throw error
            } catch (_: Throwable) {
                if (!closed) {
                    runCatching {
                        deliveryLogger.log(
                            ModelDeliveryLogEvent(
                                release = models.manifest.release,
                                objectKey = models.manifest.files.firstOrNull()?.objectKey,
                                status = ModelDeliveryLogStatus.NativeEngine,
                                verifiedBytes = models.state.value.downloadedBytes,
                                retry = 0,
                                result = ModelDeliveryLogResult.Failed,
                            ),
                        )
                    }
                    queuedAfterInit = null
                    pendingModelSpeech.cancel()
                    _state.value = _state.value.copy(
                        phase = SpeechPhase.Error,
                        error = appContext.getString(R.string.tts_engine_failed),
                    )
                }
            }
        }
    }

    private fun publishPendingState(pending: PendingSpeech) {
        _state.value = when (pending) {
            is PendingSpeech.Play -> _state.value.copy(
                phase = SpeechPhase.Loading,
                chapterNumber = pending.chapterNumber,
                mode = pending.mode,
                segments = pending.segments,
                segmentIndex = pending.startIndex,
                rangeStart = 0,
                rangeEnd = 0,
                error = null,
            )
            is PendingSpeech.Preview -> _state.value.copy(
                phase = SpeechPhase.Loading,
                chapterNumber = null,
                mode = PreviewMode,
                segments = listOf(pending.sample),
                segmentIndex = 0,
                rangeStart = 0,
                rangeEnd = 0,
                selectedVoiceId = pending.voiceId,
                error = null,
            )
        }
    }

    private fun isPendingContextCurrent(pending: PendingSpeech): Boolean = when (pending) {
        is PendingSpeech.Play -> {
            _state.value.chapterNumber == pending.chapterNumber && _state.value.mode == pending.mode
        }
        is PendingSpeech.Preview -> {
            _state.value.mode == PreviewMode && selectedVoiceId == pending.voiceId
        }
    }

    private fun startPlayback(
        chapterNumber: Int?,
        mode: String,
        segments: List<String>,
        rate: Float,
        startIndex: Int,
    ) {
        cancelPlayback(resetState = false)
        pauseRequested = false
        val epoch = generation.incrementAndGet()
        val first = startIndex.coerceIn(0, segments.lastIndex)
        _state.value = _state.value.copy(
            phase = SpeechPhase.Loading,
            chapterNumber = chapterNumber,
            mode = mode,
            segments = segments,
            segmentIndex = first,
            rangeStart = 0,
            rangeEnd = 0,
            selectedVoiceId = selectedVoiceId,
            error = null,
        )
        playbackJob = scope.launch {
            try {
                playSynthesizedSegments(epoch, segments, first, rate.coerceIn(0.75f, 1.35f))
                if (epoch == generation.get()) finishPlayback()
            } catch (_: CancellationException) {
                // A new chapter, mode, voice, or explicit stop invalidated this run.
            } catch (_: Throwable) {
                if (epoch == generation.get()) {
                    releaseAudioTrack()
                    _state.value = _state.value.copy(
                        phase = SpeechPhase.Error,
                        error = appContext.getString(R.string.tts_failed),
                    )
                }
            }
        }
    }

    private suspend fun playSynthesizedSegments(
        epoch: Int,
        segments: List<String>,
        startIndex: Int,
        rate: Float,
    ) = coroutineScope {
        val engine = requireNotNull(offlineTts)
        val sid = voices.first { it.id == selectedVoiceId }.sid
        val rendered = Channel<RenderedSegment>(capacity = LookaheadSegments)
        val producer = launch(Dispatchers.Default) {
            try {
                for (index in startIndex until segments.size) {
                    val audio = engine.generate(
                        MeloSpeechText.normalize(segments[index]),
                        sid = sid,
                        speed = rate,
                    )
                    rendered.send(RenderedSegment(index, segments[index], audio.samples, audio.sampleRate))
                }
            } finally {
                rendered.close()
            }
        }
        val consumer = launch(Dispatchers.IO) {
            val prepared = mutableListOf<RenderedSegment>()
            rendered.receiveCatching().getOrNull()?.let(prepared::add)
            if (segments.size - startIndex > 1) {
                rendered.receiveCatching().getOrNull()?.let(prepared::add)
            }
            if (prepared.isEmpty()) return@launch

            val track = newAudioTrack(prepared.first().sampleRate)
            audioTrack = track
            val timeline = mutableListOf<TimelineItem>()
            var framesQueued = 0L
            val progress = launch(Dispatchers.Default) {
                while (isActive && epoch == generation.get()) {
                    publishProgress(epoch, track, timeline)
                    delay(40)
                }
            }
            track.play()
            if (pauseRequested) {
                track.pause()
                _state.value = _state.value.copy(phase = SpeechPhase.Paused)
            } else {
                _state.value = _state.value.copy(phase = SpeechPhase.Playing)
            }

            suspend fun write(segment: RenderedSegment) {
                val item = TimelineItem(
                    segmentIndex = segment.index,
                    textLength = segment.text.length,
                    startFrame = framesQueued,
                    endFrame = framesQueued + segment.samples.size,
                )
                synchronized(timeline) { timeline += item }
                framesQueued = item.endFrame
                var offset = 0
                while (offset < segment.samples.size) {
                    // A blocking AudioTrack write may return zero when pause
                    // interrupts it. Keep its offset and wait for resume rather
                    // than turning a deliberate pause into a playback error.
                    while (pauseRequested) delay(25)
                    val written = track.write(
                        segment.samples,
                        offset,
                        minOf(AudioWriteFrames, segment.samples.size - offset),
                        AudioTrack.WRITE_BLOCKING,
                    )
                    if (written == 0 && pauseRequested) continue
                    check(written > 0) { "AudioTrack write failed: $written" }
                    offset += written
                }
            }

            prepared.forEach { write(it) }
            for (segment in rendered) write(segment)
            producer.join()
            while (epoch == generation.get() && playbackFrames(track) < framesQueued) delay(25)
            progress.cancel()
            progress.join()
        }
        joinAll(producer, consumer)
    }

    private fun publishProgress(epoch: Int, track: AudioTrack, timeline: List<TimelineItem>) {
        val frame = playbackFrames(track)
        val item = synchronized(timeline) {
            timeline.firstOrNull { frame in it.startFrame until it.endFrame }
                ?: timeline.lastOrNull { frame >= it.endFrame }
        } ?: return
        val fraction = if (frame >= item.endFrame) 1f else {
            (frame - item.startFrame).toFloat() / (item.endFrame - item.startFrame).coerceAtLeast(1).toFloat()
        }
        // Progress and controls run on different dispatchers. Copying a captured
        // value can resurrect Playing after pause, or old ranges after stop.
        _state.update { current ->
            if (epoch != generation.get()) current else current.copy(
                segmentIndex = item.segmentIndex,
                rangeStart = 0,
                rangeEnd = (item.textLength * fraction.coerceIn(0f, 1f)).toInt(),
            )
        }
    }

    private fun newAudioTrack(sampleRate: Int): AudioTrack {
        val minimum = AudioTrack.getMinBufferSize(
            sampleRate,
            AudioFormat.CHANNEL_OUT_MONO,
            AudioFormat.ENCODING_PCM_FLOAT,
        )
        val bufferBytes = maxOf(minimum, sampleRate * FloatBytes / 5)
        return AudioTrack.Builder()
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build(),
            )
            .setAudioFormat(
                AudioFormat.Builder()
                    .setEncoding(AudioFormat.ENCODING_PCM_FLOAT)
                    .setSampleRate(sampleRate)
                    .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                    .build(),
            )
            .setBufferSizeInBytes(bufferBytes)
            .setTransferMode(AudioTrack.MODE_STREAM)
            .setSessionId(AudioManager.AUDIO_SESSION_ID_GENERATE)
            .build()
    }

    private fun playbackFrames(track: AudioTrack): Long =
        track.playbackHeadPosition.toLong() and 0xffff_ffffL

    private fun cancelPlayback(resetState: Boolean) {
        pauseRequested = false
        generation.incrementAndGet()
        playbackJob?.cancel()
        playbackJob = null
        releaseAudioTrack()
        if (resetState) finishPlayback()
    }

    private fun releaseAudioTrack() {
        audioTrack?.let { track ->
            runCatching { track.pause() }
            runCatching { track.flush() }
            runCatching { track.stop() }
            track.release()
        }
        audioTrack = null
    }

    private fun finishPlayback() {
        pauseRequested = false
        releaseAudioTrack()
        _state.value = _state.value.copy(
            phase = SpeechPhase.Idle,
            chapterNumber = null,
            mode = null,
            segments = emptyList(),
            segmentIndex = 0,
            rangeStart = 0,
            rangeEnd = 0,
            error = null,
        )
    }

    override fun close() {
        closed = true
        playbackForeground = false
        pendingModelSpeech.cancel()
        queuedAfterInit = null
        cancelPlayback(resetState = false)
        modelStateJob?.cancel()
        modelStateJob = null
        engineInitJob?.cancel()
        engineInitJob = null
        offlineTts?.release()
        offlineTts = null
        scope.cancel()
    }

    private data class MeloVoice(
        val id: String,
        val sid: Int,
        val labelResource: Int,
        val locale: String,
    ) {
        fun asSpeechVoice(context: Context) = SpeechVoice(
            id = id,
            label = context.getString(labelResource),
            locale = locale,
            offline = true,
        )
    }

    private data class RenderedSegment(
        val index: Int,
        val text: String,
        val samples: FloatArray,
        val sampleRate: Int,
    )

    private data class TimelineItem(
        val segmentIndex: Int,
        val textLength: Int,
        val startFrame: Long,
        val endFrame: Long,
    )

    private sealed interface PendingSpeech {
        data class Play(
            val chapterNumber: Int,
            val mode: String,
            val segments: List<String>,
            val rate: Float,
            val startIndex: Int,
        ) : PendingSpeech

        data class Preview(
            val voiceId: String,
            val sample: String,
            val rate: Float,
        ) : PendingSpeech
    }

    private companion object {
        const val PreviewMode = "Preview"
        const val LookaheadSegments = 4
        const val AudioWriteFrames = 2_048
        const val FloatBytes = 4
    }
}

private fun createMeloEngine(modelDirectory: File): OfflineTts = OfflineTts(
    assetManager = null,
    config = OfflineTtsConfig(
        model = OfflineTtsModelConfig(
            vits = OfflineTtsVitsModelConfig(
                model = modelDirectory.resolve("model.onnx").absolutePath,
                lexicon = modelDirectory.resolve("lexicon.txt").absolutePath,
                tokens = modelDirectory.resolve("tokens.txt").absolutePath,
            ),
            numThreads = 2,
            debug = false,
            provider = "cpu",
        ),
        maxNumSentences = 1,
        silenceScale = 0.18f,
    ),
)
