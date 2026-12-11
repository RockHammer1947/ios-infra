import Audio
import DaodejingContent
import DesignSystem
import Library
import Purchases
import SwiftData
import SwiftUI

/// The two reading surfaces: 原文 (tap a line to reveal its 白话) and 详细解读.
enum ReadMode: String, CaseIterable, Identifiable {
    case original // 原文 · 点按渗出白话
    case interpretation // 详细解读

    var id: String { rawValue }
    func label(_ lang: ContentLanguage) -> String {
        switch self {
        case .original: lang.pick("原文", "Text")
        case .interpretation: lang.pick("解读", "Reflection")
        }
    }
}

/// 阅读 — 原文-first reading with inline 白话 reveal, plus a 详细解读 view.
/// Horizontal swipes page through 原文 ↔ 解读 and across chapters.
struct ReaderView: View {
    let repository: any ContentRepository

    @State var currentNumber: Int
    @State var mode: ReadMode = .original
    @State var revealed: Set<Int> = []
    @State private var bookmarked = false
    /// Last pull-to-bookmark result, shown briefly as confirmation.
    @State private var bookmarkFeedback: Bool?
    /// A pending 聆听 start that has a saved part-way point: ask 继续/从头.
    @State var resumePrompt: ReaderResumePrompt?
    @State var showResumePrompt = false
    @AppStorage("fontScale") var fontScale = 1.0
    @AppStorage("speechRate") var speechRate = 1.0
    @AppStorage("ttsVoice.zh") var voiceZhId = TTSVoice.fallback(for: .zh).id
    @AppStorage("ttsVoice.en") var voiceEnId = TTSVoice.fallback(for: .en).id
    @Environment(\.dismiss) private var dismiss
    @Environment(\.modelContext) private var modelContext
    @Environment(StoreModel.self) private var store
    @Environment(SpeechPlayer.self) var speech
    @Environment(TrialAccess.self) var trial
    @Environment(\.appLanguage) var lang

    var library: LibraryStore { LibraryStore(modelContext) }

    init(repository: any ContentRepository, startNumber: Int) {
        self.repository = repository
        _currentNumber = State(initialValue: startNumber)
    }

    private var numbers: [Int] { repository.allChapters().map(\.number).sorted() }
    var chapter: Chapter? { repository.chapter(currentNumber) }
    var bodySize: CGFloat { CGFloat(16.5 * fontScale) }
    /// The current chapter isn't accessible yet — show the gate, not content.
    var needsGate: Bool { trial.needsGate(currentNumber, purchased: store.isUnlocked, language: lang) }

    var hasListeningAudio: Bool {
        !trial.allowsFullReview(for: lang) || speech.narrationDownloads?.includesReading(
            locale: lang.localeIdentifier, chapter: currentNumber, mode: readingMode
        ) == true
    }

    /// The 解读 tab only appears for chapters that actually have a 详细解读.
    private var hasInterpretation: Bool { !(chapter?.interpretation.isEmpty ?? true) }
    private var availableModes: [ReadMode] {
        ReadMode.allCases.filter { $0 != .interpretation || hasInterpretation }
    }

    var body: some View {
        ZStack {
            DSColor.background.ignoresSafeArea()
            VStack(spacing: 0) {
                navBar
                if !needsGate { modeSwitcher }
                chapterScrollWithQA
                if Features.audio, speech.isActive(chapter: currentNumber) {
                    ListenBar(chapter: currentNumber)
                }
                footer
            }
            .overlay(alignment: .bottom) { bookmarkBanner }
        }
        .dsHideNavigationChrome()
        .confirmationDialog(
            lang.pick("上次播放到一半", "Resume where you left off?"),
            isPresented: $showResumePrompt,
            titleVisibility: .visible
        ) {
            if let prompt = resumePrompt {
                Button(lang.pick(
                    "继续播放（第 \(prompt.spoken + 1)/\(prompt.total) 句）",
                    lang.ui("Resume (line %d/%d)", prompt.spoken + 1, prompt.total)
                )) {
                    startListening(mode: prompt.mode, lines: prompt.lines, from: prompt.spoken)
                }
                Button(lang.pick("从头开始", "Start over")) {
                    startListening(mode: prompt.mode, lines: prompt.lines, from: 0)
                }
                Button(lang.pick("取消", "Cancel"), role: .cancel) {}
            }
        }
        .onAppear { enterChapter() }
        .onDisappear {
            // A pending model-gated request carries the same chapter identity,
            // so leaving the reader cancels both live playback and auto-start.
            if speech.isActive(chapter: currentNumber) { speech.stop() }
        }
        .onChange(of: currentNumber) { _, _ in enterChapter() }
        .onChange(of: mode) { _, _ in prepareVisibleSpeech() }
        .onChange(of: activeVoiceID) { _, _ in prepareVisibleSpeech() }
    }

    @ViewBuilder private var chapterScrollWithQA: some View {
        #if DEBUG
        if SpeechPlayer.isPrivateListeningQA {
            ScrollViewReader { proxy in
                chapterScroll.onChange(of: speech.listeningQASeekRevision) { _, _ in
                    if let anchor = listeningQAActiveAnchor {
                        proxy.scrollTo(anchor, anchor: .center)
                    }
                }
            }
        } else {
            chapterScroll
        }
        #else
        chapterScroll
        #endif
    }

    private var chapterScroll: some View {
        ScrollView {
            if let chapter {
                content(chapter)
                    .padding(.horizontal, DSMetrics.screenPadding)
                    .padding(.top, 18)
                    .padding(.bottom, 40)
            }
        }
        .refreshable {
            toggleBookmark()
            // Keep the native pull indicator visible long enough to
            // make the gesture feel intentional rather than accidental.
            try? await Task.sleep(for: .milliseconds(350))
        }
        .simultaneousGesture(
            DragGesture(minimumDistance: 24).onEnded { handleSwipe($0.translation) }
        )
    }

    @ViewBuilder
    private var bookmarkBanner: some View {
        if let added = bookmarkFeedback {
            Label(
                added
                    ? lang.pick("已加入书签", "Bookmark added")
                    : lang.pick("已取消书签", "Bookmark removed"),
                systemImage: added ? "bookmark.fill" : "bookmark.slash"
            )
            .font(DSFont.sans(12.5, weight: .medium))
            .foregroundStyle(DSColor.textPrimary)
            .padding(.horizontal, 16).padding(.vertical, 9)
            .background(Capsule().fill(DSColor.card))
            .overlay(Capsule().strokeBorder(DSColor.accent.opacity(0.4), lineWidth: 1))
            .padding(.bottom, 80)
            .transition(.opacity.combined(with: .move(edge: .bottom)))
        }
    }

    // MARK: Bars

    private var navBar: some View {
        HStack {
            HStack {
                Button { dismiss() } label: {
                    Image(systemName: "chevron.left").foregroundStyle(DSColor.textBody)
                }
                .accessibilityIdentifier("reader-back")
                Spacer(minLength: 0)
            }
            .frame(maxWidth: .infinity)

            VStack(spacing: 1) {
                Text(lang.pick("第\(ChineseNumber.of(currentNumber))章", lang.ui("Chapter %d", currentNumber)))
                    .font(DSFont.serif(14)).foregroundStyle(DSColor.textBody)
                Text("\(currentNumber) / 81").font(DSFont.sans(9.5)).foregroundStyle(DSColor.textFaint)
            }
            .multilineTextAlignment(.center)

            HStack {
                Spacer(minLength: 0)
                HStack(spacing: 16) {
                    Button { toggleBookmark() } label: {
                        Image(systemName: bookmarked ? "bookmark.fill" : "bookmark")
                            .foregroundStyle(bookmarked ? DSColor.accent : DSColor.textBody)
                    }
                    .accessibilityIdentifier("reader-bookmark")
                    Button { cycleFontScale() } label: {
                        Text("Aa").font(DSFont.serif(15)).foregroundStyle(DSColor.textBody)
                    }
                }
            }
            .frame(maxWidth: .infinity)
        }
        .padding(.horizontal, 18)
        .padding(.vertical, 6)
    }

    private var modeSwitcher: some View {
        HStack(spacing: 18) {
            ForEach(availableModes) { item in
                Button { setMode(item) } label: {
                    Text(item.label(lang))
                        .font(DSFont.sans(12.5, weight: mode == item ? .medium : .regular))
                        .foregroundStyle(mode == item ? DSColor.accent : DSColor.textTertiary)
                }
            }
        }
        .padding(.bottom, 4)
    }

    private var listenButton: some View {
        Button { listen() } label: {
            Image(systemName: "speaker.wave.2")
                .font(.system(size: 17, weight: .medium))
                .foregroundStyle(DSColor.textBody)
                .frame(width: 46, height: 46)
                .background(Circle().fill(DSColor.surface))
                .overlay(
                    Circle().strokeBorder(DSColor.border, lineWidth: 1)
                )
                .shadow(color: .black.opacity(0.18), radius: 10, y: 4)
        }
        .buttonStyle(.plain)
        .accessibilityIdentifier("reader-listen")
        .accessibilityLabel(lang.pick("朗读", "Listen"))
    }

    private var footer: some View {
        ZStack {
            HStack {
                navButton(
                    systemImage: "chevron.left",
                    label: lang.pick("上一章", "Previous"),
                    disabled: !hasNeighbor(-1)
                ) { goToChapter(-1) }
                    .accessibilityIdentifier("reader-previous")

                Spacer()

                navButton(
                    systemImage: "chevron.right",
                    label: lang.pick("下一章", "Next"),
                    trailing: true,
                    disabled: !hasNeighbor(1)
                ) { goToChapter(1) }
                    .accessibilityIdentifier("reader-next")
            }

            if Features.audio, !needsGate, hasListeningAudio, !speech.isActive(chapter: currentNumber) {
                listenButton
            }
        }
        .padding(.horizontal, DSMetrics.screenPadding)
        .padding(.top, 10)
        .padding(.bottom, 18)
        .frame(minHeight: 74)
        .overlay(alignment: .top) { Rectangle().fill(DSColor.separator).frame(height: 1) }
    }

    // MARK: Helpers

    private func navButton(
        systemImage: String,
        label: String,
        trailing: Bool = false,
        disabled: Bool,
        action: @escaping () -> Void
    ) -> some View {
        Button(action: action) {
            HStack(spacing: 7) {
                if !trailing { Image(systemName: systemImage).font(.system(size: 12)) }
                Text(label).font(DSFont.sans(12.5))
                if trailing { Image(systemName: systemImage).font(.system(size: 12)) }
            }
            .foregroundStyle(disabled ? DSColor.textFaint : DSColor.accentSoft)
        }
        .disabled(disabled)
    }

    /// Sync the bookmark icon and record that this chapter was opened.
    private func enterChapter() {
        bookmarked = library.isBookmarked(currentNumber)
        // Fall back to 原文 if the chapter we landed on has no 解读.
        if !availableModes.contains(mode) { mode = .original }
        guard !needsGate else { return }
        library.recordProgress(chapterNumber: currentNumber, fraction: 0.25)
        prepareVisibleSpeech()
    }

    private func toggleBookmark() {
        let added = library.toggleBookmark(currentNumber)
        withAnimation(.easeOut(duration: 0.2)) {
            bookmarked = added
            bookmarkFeedback = added
        }
        Task {
            try? await Task.sleep(for: .seconds(1.4))
            guard bookmarkFeedback == added else { return }
            withAnimation(.easeIn(duration: 0.25)) { bookmarkFeedback = nil }
        }
    }

    private func cycleFontScale() {
        let scales = [0.9, 1.0, 1.15]
        let next = (scales.firstIndex(of: fontScale).map { $0 + 1 } ?? 1) % scales.count
        fontScale = scales[next]
    }

    private func hasNeighbor(_ delta: Int) -> Bool {
        guard let idx = numbers.firstIndex(of: currentNumber) else { return false }
        return numbers.indices.contains(idx + delta)
    }

    private func setMode(_ target: ReadMode) {
        guard target != mode else { return }
        // Audio belongs to the visible surface. Stop both playback and any
        // in-flight synthesis before 原文 / 解读 changes, so the old reading
        // cannot continue behind the new play button.
        if speech.isActive(chapter: currentNumber) { speech.stop() }
        withAnimation(.easeOut(duration: 0.2)) { mode = target }
    }

    /// Horizontal paging. Left = forward (原文 → 解读 → 下一章的原文),
    /// right = back (解读 → 原文 → 上一章的解读). When gated, swipes just
    /// move between chapters.
    private func handleSwipe(_ translation: CGSize) {
        guard abs(translation.width) > abs(translation.height), abs(translation.width) > 55 else { return }
        let forward = translation.width < 0
        if needsGate {
            goToChapter(forward ? 1 : -1)
            return
        }
        switch (forward, mode) {
        case (true, .original): setMode(.interpretation)
        case (true, .interpretation): goToChapter(1, landing: .original)
        case (false, .interpretation): setMode(.original)
        case (false, .original): goToChapter(-1, landing: .interpretation)
        }
    }

    private func goToChapter(_ delta: Int, landing: ReadMode = .original) {
        guard let idx = numbers.firstIndex(of: currentNumber),
              numbers.indices.contains(idx + delta) else { return }
        let target = numbers[idx + delta]
        let targetHasInterp = !(repository.chapter(target)?.interpretation.isEmpty ?? true)
        if speech.isActive(chapter: currentNumber) { speech.stop() }
        // Reaching the next/previous chapter counts the one we leave as read.
        if !needsGate { library.recordProgress(chapterNumber: currentNumber, fraction: 1.0) }
        withAnimation(.easeInOut(duration: 0.25)) {
            revealed.removeAll()
            currentNumber = target
            mode = (landing == .interpretation && !targetHasInterp) ? .original : landing
        }
    }
}
