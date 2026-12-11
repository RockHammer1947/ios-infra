import Audio
import DaodejingContent
import DesignSystem
import SwiftUI

/// Compact playback bar for 聆听: a waveform, play/pause, and a close control.
/// Shown while a chapter is loaded in the shared `SpeechPlayer`; it only
/// pauses/resumes the loaded reading — starting one is the screens' job.
struct ListenBar: View {
    let chapter: Int

    @Environment(SpeechPlayer.self) private var speech
    @Environment(\.appLanguage) private var lang
    @Environment(\.dynamicTypeSize) private var dynamicTypeSize
    @ScaledMetric(relativeTo: .caption) private var statusSize: CGFloat = 11.5
    @ScaledMetric(relativeTo: .caption) private var actionSize: CGFloat = 12
    @AppStorage("contentLanguage") private var languageRaw = "en"
    @AppStorage("ttsVoice.zh") private var voiceZhId = TTSVoice.fallback(for: .zh).id
    @AppStorage("ttsVoice.en") private var voiceEnId = TTSVoice.fallback(for: .en).id

    private var playingThis: Bool { speech.isActive(chapter: chapter) && speech.isPlaying }
    private var ttsLanguage: TTSLanguage { languageRaw == "en" ? .en : .zh }
    private var selectedVoiceID: String {
        let stored = ttsLanguage == .en ? voiceEnId : voiceZhId
        return TTSVoice.all(for: ttsLanguage).contains { $0.id == stored }
            ? stored
            : TTSVoice.fallback(for: ttsLanguage).id
    }

    private var modelState: ModelDownloadState { speech.modelDownloadState }
    private var readyToStart: Bool {
        speech.isWaitingForModel && modelState.phase == .ready
    }

    private var statusText: String {
        if readyToStart { return lang.pick("声音已准备好 · 点击播放", "Narration ready · Tap to play") }
        if speech.isWaitingForModel { return modelState.statusText }
        let base = if speech.isPreparing {
            lang.pick("正在准备声音", "Preparing narration")
        } else if playingThis {
            lang.pick("朗读中", "Playing")
        } else {
            lang.pick("已暂停", "Paused")
        }
        guard let mode = speech.mode else { return base }
        let what: String = switch mode {
        case .original: lang.pick("原文", "Text")
        case .vernacular: lang.pick("白话", "Plain")
        case .interpretation: lang.pick("解读", "Reflection")
        case .story: lang.pick("故事", "Story")
        }
        return "\(base) · \(what)"
    }

    var body: some View {
        if speech.usesRecordedNarration {
            RecordedListenBar(chapter: chapter)
        } else {
            synthesizedBar
        }
    }

    private var synthesizedBar: some View {
        Group {
            if dynamicTypeSize.isAccessibilitySize {
                VStack(alignment: .leading, spacing: 10) {
                    progressContent
                    HStack(spacing: 14) {
                        toggleButton
                        Spacer(minLength: 0)
                        retryButton
                        voiceMenu
                        stopButton
                    }
                }
            } else {
                HStack(spacing: 14) {
                    toggleButton
                    progressContent
                    retryButton
                    voiceMenu
                    stopButton
                }
            }
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 11)
        .background(RoundedRectangle(cornerRadius: DSMetrics.radiusCard).fill(DSColor.card))
        .overlay(RoundedRectangle(cornerRadius: DSMetrics.radiusCard).strokeBorder(DSColor.border, lineWidth: 1))
        .padding(.horizontal, DSMetrics.screenPadding)
        .padding(.bottom, 8)
        .transition(.move(edge: .bottom).combined(with: .opacity))
    }

    private var toggleButton: some View {
        Button {
            if speech.isWaitingForModel {
                if readyToStart { _ = speech.startPendingPlaybackIfReady() }
                else { speech.stop() }
            } else if speech.isPlaying { speech.pause() }
            else { speech.resume() }
        } label: {
            ZStack {
                Circle().fill(DSColor.accent)
                if speech.isWaitingForModel {
                    if readyToStart {
                        Image(systemName: "play.fill").font(.system(size: 14)).foregroundStyle(DSColor.background)
                    } else if modelState.canRetry {
                        Image(systemName: "xmark").font(.system(size: 12, weight: .semibold)).foregroundStyle(DSColor.background)
                    } else if let progress = modelState.progress {
                        ProgressView(value: progress).progressViewStyle(.circular).tint(DSColor.background)
                    } else {
                        ProgressView().controlSize(.small).tint(DSColor.background)
                    }
                } else if speech.isPreparing {
                    ProgressView().controlSize(.small).tint(DSColor.background)
                } else {
                    Image(systemName: playingThis ? "pause.fill" : "play.fill")
                        .font(.system(size: 14)).foregroundStyle(DSColor.background)
                }
            }
            .frame(width: 38, height: 38)
            .frame(width: 44, height: 44)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .disabled(speech.isPreparing && !speech.isWaitingForModel)
        .accessibilityIdentifier("listen-toggle")
        .accessibilityLabel(lang.ui(speech.isPreparing && !speech.isWaitingForModel
            ? "Preparing narration"
            : NarrationAccessibility.toggleKey(waitingForPreparation: speech.isWaitingForModel,
                readyToStart: readyToStart, isPlaying: speech.isPlaying)))
    }

    private var progressContent: some View {
        VStack(alignment: .leading, spacing: 5) {
            Text(statusText).font(DSFont.sans(statusSize)).foregroundStyle(DSColor.textBody)
                .fixedSize(horizontal: false, vertical: true)
            if speech.isWaitingForModel, let progress = modelState.progress {
                ProgressView(value: progress).tint(DSColor.accent)
                    .accessibilityLabel(lang.ui("Narration preparation progress"))
                    .accessibilityValue(NarrationAccessibility.progressValue(progress, locale: lang.localeIdentifier))
            } else if speech.isWaitingForModel {
                ProgressView().controlSize(.small).tint(DSColor.accent)
                    .accessibilityLabel(lang.ui("Preparing narration"))
            } else {
                Waveform(isPlaying: playingThis, progress: speech.progress)
                    .accessibilityElement(children: .ignore)
                    .accessibilityLabel(lang.ui("Playback progress"))
                    .accessibilityValue(NarrationAccessibility.progressValue(speech.progress, locale: lang.localeIdentifier))
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    @ViewBuilder private var retryButton: some View {
        if speech.isWaitingForModel, modelState.canRetry {
            Button { speech.retryModelDownload() } label: {
                Text(lang.ui("Retry"))
                    .frame(minWidth: 44, minHeight: 44).contentShape(Rectangle())
            }
            .font(DSFont.sans(actionSize, weight: .medium)).foregroundStyle(DSColor.readableAccent)
            .accessibilityIdentifier("listen-download-retry")
        }
    }

    private var voiceMenu: some View {
        Menu {
            ForEach(TTSVoice.all(for: ttsLanguage)) { voice in
                Button {
                    if ttsLanguage == .en { voiceEnId = voice.id } else { voiceZhId = voice.id }
                    speech.switchVoice(to: voice)
                } label: {
                    if voice.id == selectedVoiceID { Label(voice.name(ttsLanguage), systemImage: "checkmark") }
                    else { Text(voice.name(ttsLanguage)) }
                }
            }
        } label: {
            Image(systemName: "person.wave.2").font(.system(size: 14)).foregroundStyle(DSColor.accentSoft)
                .frame(width: 44, height: 44).contentShape(Rectangle())
        }
        .accessibilityLabel(lang.ui("Change voice"))
        .accessibilityIdentifier("listen-voice")
    }

    private var stopButton: some View {
        Button { speech.stop() } label: {
            Image(systemName: "xmark").font(.system(size: 12, weight: .medium)).foregroundStyle(DSColor.textBody)
                .frame(width: 44, height: 44).contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel(lang.ui("Stop narration"))
        .accessibilityIdentifier("listen-stop")
    }
}
