import Audio
import DaodejingContent
import DesignSystem
import SwiftUI

struct RecordedListenBar: View {
    let chapter: Int
    @Environment(SpeechPlayer.self) private var speech
    @Environment(\.appLanguage) private var lang
    @Environment(\.dynamicTypeSize) private var dynamicTypeSize
    @ScaledMetric(relativeTo: .caption) private var statusSize: CGFloat = 11.5
    @ScaledMetric(relativeTo: .caption) private var actionSize: CGFloat = 12

    private var waiting: Bool { speech.isWaitingForNarration }
    private var hasIssue: Bool { speech.narrationIssue != nil }
    private var downloadStatus: NarrationDownloadStatus? {
        speech.narrationDownloads?.status(locale: speech.contentLocaleIdentifier)
    }
    private var status: String {
        if let issue = speech.narrationIssue { return issue.userMessage }
        if speech.narrationPhase == .awaitingConsent { return "Choose how to prepare narration" }
        if waiting {
            if downloadStatus?.phase == .paused { return "Narration preparation paused" }
            if downloadStatus?.phase == .waitingForNetwork { return "Waiting for a connection" }
            return "Preparing narration"
        }
        return speech.isPlaying ? "Playing" : "Paused"
    }

    var body: some View {
        Group {
            if dynamicTypeSize.isAccessibilitySize {
                VStack(alignment: .leading, spacing: 10) {
                    progressContent
                    HStack(spacing: 14) {
                        toggleButton
                        Spacer(minLength: 0)
                        recoveryButton
                        stopButton
                    }
                }
            } else {
                HStack(spacing: 14) {
                    toggleButton
                    progressContent
                    recoveryButton
                    stopButton
                }
            }
        }
        .padding(.horizontal, 16).padding(.vertical, 11)
        .background(RoundedRectangle(cornerRadius: DSMetrics.radiusCard).fill(DSColor.card))
        .overlay(RoundedRectangle(cornerRadius: DSMetrics.radiusCard).strokeBorder(DSColor.border, lineWidth: 1))
        .padding(.horizontal, DSMetrics.screenPadding).padding(.bottom, 8)
    }

    private var toggleButton: some View {
        Button {
            if waiting || hasIssue { speech.stop() }
            else if speech.isPlaying { speech.pause() }
            else { speech.resume() }
        } label: {
            ZStack {
                Circle().fill(DSColor.accent)
                Image(systemName: waiting || hasIssue ? "xmark" : speech.isPlaying ? "pause.fill" : "play.fill")
                    .font(.system(size: 13, weight: .medium)).foregroundStyle(DSColor.background)
            }
            .frame(width: 38, height: 38)
            .frame(width: 44, height: 44)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityIdentifier("listen-toggle")
        .accessibilityLabel(lang.ui(NarrationAccessibility.toggleKey(
            waitingForPreparation: waiting || hasIssue, readyToStart: false, isPlaying: speech.isPlaying)))
    }

    private var progressContent: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(lang.ui(status)).font(DSFont.sans(statusSize)).foregroundStyle(DSColor.textBody)
                .fixedSize(horizontal: false, vertical: true)
            if waiting && !hasIssue {
                if let progress = downloadStatus?.progress {
                    ProgressView(value: progress).tint(DSColor.accent)
                        .accessibilityLabel(lang.ui("Narration preparation progress"))
                        .accessibilityValue(NarrationAccessibility.progressValue(progress, locale: lang.localeIdentifier))
                } else {
                    ProgressView().controlSize(.small).tint(DSColor.accent)
                        .accessibilityLabel(lang.ui("Preparing narration"))
                }
            } else if !hasIssue {
                Waveform(isPlaying: speech.isPlaying, progress: speech.progress)
                    .accessibilityElement(children: .ignore)
                    .accessibilityLabel(lang.ui("Playback progress"))
                    .accessibilityValue(NarrationAccessibility.progressValue(speech.progress, locale: lang.localeIdentifier))
                #if DEBUG
                if let snapshot = speech.listeningQAPlayback {
                    Text("\(qaClock(snapshot.elapsed)) / \(qaClock(snapshot.duration))")
                        .monospacedDigit()
                        .font(.caption2)
                        .foregroundStyle(DSColor.textBody)
                        .accessibilityIdentifier("listening-qa-time")
                    if speech.narrationPhase == .paused {
                        Slider(value: Binding(
                            get: { speech.listeningQAPlayback?.elapsed ?? 0 },
                            set: { speech.seekForListeningQA(to: $0) }
                        ), in: 0...snapshot.duration)
                        .tint(DSColor.accent)
                        .accessibilityLabel("QA seek")
                        .accessibilityIdentifier("listening-qa-seek")
                    }
                }
                #endif
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    #if DEBUG
    private func qaClock(_ seconds: Double) -> String {
        let value = Int(seconds)
        return "\(value / 60):\(String(format: "%02d", value % 60))"
    }
    #endif

    @ViewBuilder private var recoveryButton: some View {
        if case .download = speech.narrationIssue {
            Button { speech.retryNarrationPreparation() } label: {
                Text(lang.ui("Retry"))
                    .frame(minWidth: 44, minHeight: 44).contentShape(Rectangle())
            }
            .font(DSFont.sans(actionSize, weight: .medium)).foregroundStyle(DSColor.readableAccent)
            .accessibilityIdentifier("listen-download-retry")
        } else if waiting, downloadStatus?.phase == .paused {
            Button { speech.retryNarrationPreparation() } label: {
                Text(lang.ui("Resume"))
                    .frame(minWidth: 44, minHeight: 44).contentShape(Rectangle())
            }
            .font(DSFont.sans(actionSize, weight: .medium)).foregroundStyle(DSColor.readableAccent)
            .accessibilityIdentifier("listen-download-resume")
        }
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

extension RecordedNarrationIssue {
    var userMessage: String {
        switch self {
        case .unavailable: "Narration is not available for this edition yet."
        case .accessDenied: "Unlock this chapter to listen."
        case .scriptMismatch: "This narration needs an update. Please update the app."
        case .invalidAudio: "Narration could not play. Please try again."
        case .download(.storage): "Not enough storage to prepare narration."
        case .download(.integrity): "Narration could not be verified. Please retry."
        case .download(.network): "The download was interrupted. Please retry."
        case .download(.server): "Narration is temporarily unavailable. Please retry later."
        case .download(.busy): "Narration storage is busy. Please try again."
        case .download(.manifest): "Narration needs an update. Please update the app."
        case .download(.consentChanged): "The download size changed. Please review it again."
        }
    }
}
