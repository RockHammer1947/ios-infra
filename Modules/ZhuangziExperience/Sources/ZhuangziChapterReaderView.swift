import Audio
import Purchases
import SwiftUI
import UIKit

struct ZhuangziNarrationLineLayout: Equatable {
    let segments: [String]
    let segmentStart: Int
}

enum ZhuangziNarrationProgress {
    static func lineLayouts(_ lines: [String]) -> [ZhuangziNarrationLineLayout] {
        var segmentStart = 0
        return lines.map { line in
            let segments = SpeechScript.segments(from: [line])
            defer { segmentStart += segments.count }
            return ZhuangziNarrationLineLayout(
                segments: segments,
                segmentStart: segmentStart
            )
        }
    }

    static func highlightedCharacterCount(
        in text: String,
        layout: ZhuangziNarrationLineLayout,
        spokenCount: Int,
        currentSegmentProgress: Double
    ) -> Int {
        guard !text.isEmpty, !layout.segments.isEmpty else { return 0 }
        if spokenCount >= layout.segmentStart + layout.segments.count {
            return text.count
        }

        let localCompleted = min(
            layout.segments.count,
            max(0, spokenCount - layout.segmentStart)
        )
        var searchStart = text.startIndex
        var highlightEnd = text.startIndex

        for segment in layout.segments.prefix(localCompleted) {
            guard let range = text.range(
                of: segment,
                range: searchStart ..< text.endIndex
            ) else { continue }
            highlightEnd = range.upperBound
            searchStart = range.upperBound
        }

        let currentIndex = spokenCount - layout.segmentStart
        if layout.segments.indices.contains(currentIndex) {
            let segment = layout.segments[currentIndex]
            if let range = text.range(of: segment, range: searchStart ..< text.endIndex) {
                let clampedProgress = min(1, max(0, currentSegmentProgress))
                let heardCharacters = Int(floor(Double(segment.count) * clampedProgress))
                let visibleCharacters = min(text[range].count, heardCharacters)
                let partialEnd = text.index(
                    range.lowerBound,
                    offsetBy: visibleCharacters
                )
                if partialEnd > highlightEnd { highlightEnd = partialEnd }
            }
        }

        return text.distance(from: text.startIndex, to: highlightEnd)
    }
}

struct ZhuangziEnglishReadingTypography: Equatable {
    static let lineHeightMultiple: CGFloat = 1.46
    static let paragraphSpacingEm: CGFloat = 1.1
    static let maximumMeasure: CGFloat = 680

    let fontSize: CGFloat

    var targetLineHeight: CGFloat {
        fontSize * Self.lineHeightMultiple
    }

    var lineSpacing: CGFloat {
        max(0, targetLineHeight - serifFontLineHeight)
    }

    var paragraphSpacing: CGFloat {
        fontSize * Self.paragraphSpacingEm
    }

    private var serifFontLineHeight: CGFloat {
        let systemDescriptor = UIFont.systemFont(ofSize: fontSize).fontDescriptor
        let serifDescriptor = systemDescriptor.withDesign(.serif) ?? systemDescriptor
        return UIFont(descriptor: serifDescriptor, size: fontSize).lineHeight
    }
}

enum ChineseReaderSection: String, CaseIterable, Identifiable {
    case original
    case vernacular
    case insight
    case story

    static let defaultSection = ChineseReaderSection.original
    var id: String { rawValue }

    var readingMode: ReadingMode {
        switch self {
        case .original: .original
        case .vernacular: .vernacular
        case .insight: .interpretation
        case .story: .story
        }
    }

    static func sections(for language: ZhuangziAppLanguage) -> [ChineseReaderSection] {
        language == .english ? [.original, .insight, .story] : allCases
    }

    func title(for language: ZhuangziAppLanguage) -> String {
        switch self {
        case .original: language.pick(zh: "原文", en: "Text")
        case .vernacular: language.pick(zh: "白话", en: "Plain English")
        case .insight: language.pick(zh: "解读", en: "Reflection")
        case .story: language.pick(zh: "故事提炼", en: "Stories")
        }
    }
}

enum ZhuangziReaderScrollPosition: Hashable {
    case header
    case hint
    case paragraph(Int)
    case storyRow(String)
    case source
    case navigation
}

struct ZhuangziReaderPositionState: Equatable {
    private var positions: [ChineseReaderSection: ZhuangziReaderScrollPosition] = [:]
    private var visitedSections: Set<ChineseReaderSection> = [.original]

    func position(for section: ChineseReaderSection) -> ZhuangziReaderScrollPosition? {
        positions[section]
    }

    mutating func update(
        _ position: ZhuangziReaderScrollPosition?,
        for section: ChineseReaderSection
    ) {
        guard let position else { return }
        positions[section] = position
    }

    mutating func prepareSelection(
        from current: ChineseReaderSection,
        to destination: ChineseReaderSection
    ) {
        visitedSections.insert(current)
        guard !visitedSections.contains(destination) else { return }
        visitedSections.insert(destination)
        let alignedLayers: Set<ChineseReaderSection> = [.original, .vernacular]
        guard
            alignedLayers.contains(current),
            alignedLayers.contains(destination),
            case let .paragraph(index)? = positions[current]
        else { return }
        positions[destination] = .paragraph(index)
    }

    mutating func reset() {
        positions.removeAll()
        visitedSections = [.original]
    }
}

struct ChapterReaderView: View {
    @Environment(ZhuangziChapterAccess.self) private var chapterAccess
    @Environment(StoreModel.self) private var store
    @State private var purchaseMessage: String?
    private let initialChapter: ZhuangziChapter
    let chapters: [ZhuangziChapter]
    @Bindable var saved: ZhuangziSavedStore
    @Environment(SpeechPlayer.self) private var speech
    @Environment(NarrationPreparationModel.self) private var narrationPreparation
    @Environment(ZhuangziReadHistory.self) private var readHistory
    @Environment(\.scenePhase) private var scenePhase
    @State private var readerIsVisible = false
    @AppStorage("contentLanguage") private var languageRaw = ZhuangziAppLanguage.english.rawValue
    @AppStorage("speechRate") private var speechRate = 1.0
    @AppStorage("zhuangzi.review.textSize") private var textSize = ZhuangziReadingTextSize.standard.rawValue
    @AppStorage("zhuangzi.reader.glossaryHighlightsEnabled") private var glossaryHighlightsEnabled = true
    @State private var section = ChineseReaderSection.defaultSection
    @State private var chapterID: String
    @State private var selectedGlossaryEntry: ZhuangziGlossaryEntry?
    @State private var readerPositions = ZhuangziReaderPositionState()
    @State private var expandedStoryID: String?
    @State private var pendingListen: ListenIntent?
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.dynamicTypeSize) private var dynamicTypeSize
    @ScaledMetric(relativeTo: .body) private var systemBodySize: CGFloat = 17
    @ScaledMetric(relativeTo: .largeTitle) private var chapterTitleSize: CGFloat = 34

    private struct NarrationTarget: Equatable {
        let chapterID: String
        let section: ChineseReaderSection
        let passageID: Int?
    }

    private struct ListenIntent {
        let target: NarrationTarget
        let expiresAt = Date.now.addingTimeInterval(30 * 60)
    }

    init(chapter: ZhuangziChapter, chapters: [ZhuangziChapter], saved: ZhuangziSavedStore) {
        initialChapter = chapter
        self.chapters = chapters
        self.saved = saved
        _chapterID = State(initialValue: chapter.id)
    }

    private var language: ZhuangziAppLanguage {
        ZhuangziAppLanguage(rawValue: languageRaw) ?? .chinese
    }

    private var chapter: ZhuangziChapter {
        chapters.first { $0.id == chapterID } ?? initialChapter
    }

    private var englishContent: ZhuangziEnglishChapterContent? {
        chapter.englishContent
    }

    private var chapterIndex: Int? {
        chapters.firstIndex { $0.id == chapter.id }
    }

    private var readingSize: CGFloat {
        let configured = ZhuangziReadingTextSize(rawValue: textSize)?.pointSize
            ?? ZhuangziReadingTextSize.standard.pointSize
        return configured * systemBodySize / 17
    }

    private var englishTypography: ZhuangziEnglishReadingTypography {
        ZhuangziEnglishReadingTypography(fontSize: readingSize)
    }

    private var sectionSelection: Binding<ChineseReaderSection> {
        Binding(
            get: { section },
            set: { newSection in
                guard newSection != section else { return }
                readerPositions.prepareSelection(from: section, to: newSection)
                pendingListen = nil
                if speech.isActive(chapter: chapter.number) { speech.stop() }
                section = newSection
            }
        )
    }

    private var narrationIsActive: Bool {
        speech.isActive(chapter: chapter.number, mode: section.readingMode, passageID: narrationPassageID)
    }

    private var narrationTarget: NarrationTarget {
        NarrationTarget(chapterID: chapterID, section: section, passageID: narrationPassageID)
    }

    private var showsPendingNarration: Bool {
        pendingListen?.target == narrationTarget && !narrationPreparation.isReady
            && narrationPreparation.hasApproval && narrationPreparation.prompt == nil
    }

    private var visibleSections: [ChineseReaderSection] {
        ChineseReaderSection.sections(for: language).filter { $0 != .story || !stories.isEmpty }
    }

    private var stories: [ZhuangziStory] { ZhuangziStoryCatalog.byChapter[chapter.id] ?? [] }
    private var expandedStory: ZhuangziStory? { stories.first { $0.id == expandedStoryID } }
    private var narrationPassageID: Int? { section == .story ? expandedStory?.passageID : nil }

    private var storiesRead: Int { readHistory.storyCount(stories, language: language) }

    private func isRead(_ page: ChineseReaderSection) -> Bool {
        page == .story ? !stories.isEmpty && storiesRead == stories.count :
            readHistory.contains(.layer(page), chapter: chapter.id, language: language)
    }

    var body: some View {
        Group {
            if chapterAccess.canRead(chapterID, purchased: store.isUnlocked) {
                readerBody
            } else {
                accessGate
            }
        }
    }

    private var accessGate: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 22) {
                VStack(alignment: .leading, spacing: 10) {
                    Label(language.pick(zh: "第 \(chapter.number) 篇 · \(chapter.division.chineseTitle)", en: "Chapter \(chapter.number) · \(chapter.division.title)"),
                          systemImage: "book.closed")
                        .font(.caption.weight(.semibold))
                        .foregroundStyle(ZhuangziTheme.ember)
                    Text(chapter.localizedTitle(for: language))
                        .font(.system(size: chapterTitleSize, weight: .medium, design: .serif))
                        .accessibilityAddTraits(.isHeader)
                    Text(chapterAccess.remaining > 0 ? language.pick(
                        zh: "任选 3 篇免费读正文、解读和故事，选过的篇章可以反复阅读。",
                        en: "Choose any 3 chapters to read free. The text, reflections, and stories in those chapters stay available."
                    ) : language.pick(
                        zh: "你已选满 3 篇。一次解锁即可继续阅读全书，已选的 3 篇仍可免费阅读。",
                        en: "You’ve chosen your 3 free chapters. Unlock the full book to keep reading, or revisit your free chapters anytime."
                    ))
                    .foregroundStyle(ZhuangziTheme.muted)
                    .fixedSize(horizontal: false, vertical: true)
                }

                Rectangle().fill(ZhuangziTheme.rule).frame(height: 1)
                accessActions
            }
            .padding(.horizontal, ZhuangziTheme.pageInset)
            .padding(.vertical, 30)
            .frame(maxWidth: 480)
            .frame(maxWidth: .infinity)
        }
        .foregroundStyle(ZhuangziTheme.parchment)
        .background(ZhuangziTheme.background.ignoresSafeArea())
        .toolbar(.hidden, for: .tabBar)
    }

    private var accessActions: some View {
        VStack(spacing: 12) {
            if chapterAccess.remaining > 0 {
                Button(language.pick(zh: "免费解锁本篇（还可选 \(chapterAccess.remaining) 篇）", en: "Choose this chapter · \(chapterAccess.remaining) left")) {
                    chapterAccess.select(chapterID)
                }
                .buttonStyle(ZhuangziActionStyle(primary: true))
                .accessibilityIdentifier("zhuangzi.access.choose")
            }
            Button {
                Task {
                    let result = await store.purchasePrimary()
                    switch result {
                    case .purchased, .cancelled: purchaseMessage = nil
                    case .pending: purchaseMessage = language.pick(zh: "购买待确认，确认后会自动解锁。", en: "Your purchase is pending approval.")
                    default: purchaseMessage = language.pick(zh: "暂时无法完成购买，请检查网络后重试。", en: "Unable to complete the purchase. Please try again.")
                    }
                }
            } label: {
                let busy = store.isPurchasing || store.isLoading
                HStack(spacing: 8) {
                    if busy { ProgressView().controlSize(.small).accessibilityHidden(true) }
                    Text(busy ? language.pick(zh: "正在连接 App Store…", en: "Contacting the App Store…") :
                        language.pick(zh: "一次解锁全书", en: "Unlock the full book") + (store.primaryDisplayPrice.map { " · " + $0 } ?? ""))
                }
            }
            .buttonStyle(ZhuangziActionStyle(primary: chapterAccess.remaining == 0))
            .disabled(!store.canPurchase)
            Button(store.isRestoring ? language.pick(zh: "正在恢复…", en: "Restoring…") : language.pick(zh: "恢复购买", en: "Restore Purchases")) {
                Task {
                    await store.restore()
                    purchaseMessage = store.isUnlocked ? nil : language.pick(zh: "未找到已完成的购买；如遇错误请重试。", en: "No completed purchase was restored. If there was a connection issue, please try again.")
                }
            }
            .font(.subheadline.weight(.medium))
            .frame(minHeight: ZhuangziTheme.touchTarget)
            .disabled(store.isRestoring)
            Text(language.pick(zh: "一次购买，无需订阅。英文朗读准备好后可离线使用。", en: "One purchase. No subscription. English narration works offline once prepared."))
                .font(.footnote)
                .foregroundStyle(ZhuangziTheme.muted)
                .multilineTextAlignment(.center)
            if let purchaseMessage { Text(purchaseMessage).font(.footnote) }
        }
    }

    private var readerBody: some View {
        VStack(spacing: 0) {
            sectionTabs

            TabView(selection: sectionSelection) {
                ForEach(visibleSections) { page in
                    readerPage(page)
                        .tag(page)
                }
            }
            .tabViewStyle(.page(indexDisplayMode: .never))
            .accessibilityIdentifier("zhuangzi.reader.pager")
        }
        .id(chapter.id)
        .background(ZhuangziTheme.background.ignoresSafeArea())
        .navigationTitle(language.pick(zh: "第 \(chapter.number) 篇", en: "Chapter \(chapter.number)"))
        .navigationBarTitleDisplayMode(.inline)
        .toolbar(.hidden, for: .tabBar)
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) {
                Button {
                    saved.toggle(chapter)
                } label: {
                    Image(systemName: saved.contains(chapter) ? "bookmark.fill" : "bookmark")
                        .contentTransition(reduceMotion ? .identity : .symbolEffect(.replace))
                        .animation(reduceMotion ? nil : ZhuangziMotion.selection, value: saved.contains(chapter))
                }
                .accessibilityLabel(language.pick(
                    zh: saved.contains(chapter) ? "取消书签" : "添加书签",
                    en: saved.contains(chapter) ? "Remove Bookmark" : "Add Bookmark"
                ))
            }
        }
        .overlay {
            if selectedGlossaryEntry != nil {
                Color.black.opacity(0.001)
                    .ignoresSafeArea()
                    .contentShape(Rectangle())
                    .onTapGesture(perform: dismissGlossary)
                    .accessibilityHidden(true)
            }
        }
        .safeAreaInset(edge: .bottom, spacing: 0) {
            if let entry = selectedGlossaryEntry {
                GlossaryBubble(entry: entry, dismiss: dismissGlossary)
                    .padding(.horizontal, 16)
                    .padding(.bottom, 8)
                    .transition(reduceMotion ? .identity : .opacity)
            } else if language == .english, narrationIsActive {
                ZhuangziReaderReveal { ZhuangziPlaybackBar(
                    speech: speech,
                    toggle: toggleNarration,
                    stop: speech.stop
                ) }
                .padding(.horizontal, 12)
                .padding(.bottom, 8)
            } else if showsPendingNarration {
                ZhuangziReaderReveal { preparationBar }
                    .padding(.horizontal, 12)
                    .padding(.bottom, 8)
            }
        }
        .onChange(of: section) { _, _ in
            selectedGlossaryEntry = nil
            if pendingListen?.target != narrationTarget { pendingListen = nil }
            if speech.isActive(chapter: chapter.number), !narrationIsActive { speech.stop() }
            prepareNarration()
        }
        .onChange(of: languageRaw) { _, _ in
            speech.stop()
            pendingListen = nil
            selectedGlossaryEntry = nil
            expandedStoryID = nil
            section = .defaultSection
            readerPositions.reset()
            prepareNarration()
        }
        .onChange(of: glossaryHighlightsEnabled) { _, enabled in
            if !enabled { selectedGlossaryEntry = nil }
        }
        .onChange(of: chapterID) { _, _ in
            prepareNarration()
        }
        .onChange(of: narrationPreparation.isReady) { _, ready in
            if ready { playPendingNarrationIfReady() }
        }
        .onChange(of: narrationPreparation.prompt) { _, _ in playPendingNarrationIfReady() }
        .onChange(of: narrationPreparation.isPreparationRequested) { _, requested in
            if !requested { pendingListen = nil }
        }
        .onChange(of: scenePhase) { _, phase in
            if phase == .active { playPendingNarrationIfReady() }
        }
        .onAppear {
            readerIsVisible = true
            prepareNarration()
        }
        .onDisappear {
            readerIsVisible = false
            pendingListen = nil
            if speech.isActive(chapter: chapter.number) { speech.stop() }
        }
    }

    private var sectionTabs: some View {
        Group {
            if dynamicTypeSize.isAccessibilitySize {
                ScrollViewReader { proxy in
                    ScrollView(.horizontal) { sectionTabButtons }
                        .scrollIndicators(.hidden)
                        .onChange(of: section, initial: true) { _, page in
                            proxy.scrollTo(page, anchor: .center)
                        }
                }
            } else {
                sectionTabButtons
            }
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel(language.pick(zh: "阅读内容", en: "Reading layer"))
        .accessibilityIdentifier("zhuangzi.reader.section-picker")
        .padding(.horizontal, ZhuangziTheme.pageInset)
        .padding(.top, 4)
        .background(ZhuangziTheme.ink.opacity(0.94))
        .overlay(alignment: .bottom) {
            Rectangle()
                .fill(ZhuangziTheme.rule)
                .frame(height: 1)
                .allowsHitTesting(false)
        }
    }

    private var sectionTabButtons: some View {
        HStack(spacing: 4) {
            ForEach(visibleSections) { page in
                let selected = section == page
                Button {
                    sectionSelection.wrappedValue = page
                } label: {
                    HStack(spacing: 4) {
                        Text(page.title(for: language))
                        if isRead(page) {
                            Image(systemName: "checkmark").font(.caption2.weight(.semibold))
                                .accessibilityHidden(true)
                        }
                    }
                    .font(.subheadline.weight(.semibold))
                    .foregroundStyle(selected ? ZhuangziTheme.parchment : ZhuangziTheme.muted)
                    .padding(.horizontal, dynamicTypeSize.isAccessibilitySize ? 14 : 4)
                    .frame(maxWidth: .infinity, minHeight: ZhuangziTheme.touchTarget)
                    .background(alignment: .bottom) {
                        Capsule().fill(ZhuangziTheme.ember)
                            .frame(width: selected ? 24 : 8, height: 2)
                            .opacity(selected ? 1 : 0)
                    }
                    .animation(reduceMotion ? nil : ZhuangziMotion.selection, value: selected)
                    .contentShape(Rectangle())
                }
                .buttonStyle(ZhuangziPressFeedback())
                .accessibilityLabel(page.title(for: language))
                .accessibilityValue(isRead(page) ? language.pick(zh: "已读", en: "Read") : "")
                .accessibilityAddTraits(selected ? .isSelected : [])
                .id(page)
            }
        }
    }

    private func readerPage(_ page: ChineseReaderSection) -> some View {
        GeometryReader { viewport in
            pageContents(page, height: viewport.size.height)
                .coordinateSpace(name: page.id)
        }
    }

    @ViewBuilder private func pageContents(_ page: ChineseReaderSection, height: CGFloat) -> some View {
        if page == .story {
            // An expanded row can be several screens tall. Let it scroll freely;
            // binding that row's top back to each scroll update fights a swipe.
            ScrollViewReader { proxy in
                ScrollView {
                    VStack(alignment: .leading, spacing: 22) {
                        header(for: .story)
                        storyList(height: height)
                        chapterNavigation
                    }
                    .padding(ZhuangziTheme.pageInset)
                    .padding(.bottom, 20)
                }
                .onChange(of: expandedStoryID, initial: true) { oldID, id in
                    // If another story collapses above this one, anchor the
                    // selected title after reflow. The first opening stays put.
                    if oldID != nil, let id { proxy.scrollTo(ZhuangziReaderScrollPosition.storyRow(id), anchor: .top) }
                }
            }
            .accessibilityIdentifier("zhuangzi.reader.page.story")
        } else {
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 22) {
                    header(for: page)
                        .id(ZhuangziReaderScrollPosition.header)
                    content(for: page)
                    readFooter(.layer(page), page: page, height: height)
                    chapterNavigation
                        .id(ZhuangziReaderScrollPosition.navigation)
                }
                .scrollTargetLayout()
                    .padding(ZhuangziTheme.pageInset)
                .padding(.bottom, 20)
            }
            .scrollPosition(id: scrollPositionBinding(for: page), anchor: .top)
            .accessibilityIdentifier("zhuangzi.reader.page.\(page.rawValue)")
        }
    }

    private func scrollPositionBinding(
        for page: ChineseReaderSection
    ) -> Binding<ZhuangziReaderScrollPosition?> {
        Binding(
            get: { readerPositions.position(for: page) },
            set: { position in
                guard let position, readerPositions.position(for: page) != position else { return }
                readerPositions.update(position, for: page)
            }
        )
    }

    private func header(for page: ChineseReaderSection) -> some View {
        HStack(alignment: .top, spacing: 16) {
            VStack(alignment: .leading, spacing: 10) {
                Text(language.pick(zh: chapter.division.chineseTitle, en: chapter.division.title.uppercased()))
                    .font(.caption.weight(.semibold))
                    .tracking(3)
                    .foregroundStyle(ZhuangziTheme.jade)
                Text(chapter.localizedTitle(for: language))
                    .font(.system(size: chapterTitleSize, weight: .medium, design: .serif))
                    .foregroundStyle(ZhuangziTheme.parchment)
                    .fixedSize(horizontal: false, vertical: true)
                    .accessibilityAddTraits(.isHeader)
                Text(page == .story
                    ? language.pick(zh: "已读 \(storiesRead)/\(stories.count) 则 · 点标题展开", en: "\(storiesRead) of \(stories.count) read · Tap a title")
                    : language.pick(zh: "原文 \(chapter.originalText.count) 字 · 约 \(chapter.estimatedMinutes) 分钟",
                                    en: "Text & reflection · \(chapter.localizedEstimatedMinutes(for: language)) min"))
                .font(.footnote)
                .foregroundStyle(ZhuangziTheme.muted)
            }

            Spacer(minLength: 0)

            if language == .english && page != .story {
                Button(action: toggleNarration) {
                    Group {
                        if showsPendingNarration || (narrationIsActive && speech.isPreparing) {
                            ProgressView()
                                .tint(ZhuangziTheme.ink)
                        } else {
                            Image(systemName: narrationIsActive ? (speech.isPlaying ? "pause.fill" : "play.fill") : "waveform")
                                .font(.system(size: 19, weight: .semibold))
                                .contentTransition(reduceMotion ? .identity : .symbolEffect(.replace))
                        }
                    }
                    .frame(width: 48, height: 48)
                    .background(ZhuangziTheme.jade, in: Circle())
                    .foregroundStyle(ZhuangziTheme.ink)
                }
                .buttonStyle(ZhuangziPressFeedback())
                .disabled(page != section)
                .accessibilityHidden(page != section)
                .accessibilityLabel(narrationButtonTitle)
                .accessibilityIdentifier("zhuangzi.reader.narration")
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    @ViewBuilder private func content(for page: ChineseReaderSection) -> some View {
        if language == .english {
            englishContent(for: page)
        } else {
            chineseContent(for: page)
        }
    }

    @ViewBuilder private func englishContent(for page: ChineseReaderSection) -> some View {
        if let content = englishContent {
            switch page {
            case .original:
                englishParagraphs(content.readingTextParagraphs, for: page)
                Divider().overlay(ZhuangziTheme.muted.opacity(0.3))
                Link(destination: chapter.sourceURL) {
                    Label("Classical Chinese source: Wikisource", systemImage: "link")
                        .font(.footnote)
                }
                .foregroundStyle(ZhuangziTheme.jade)
            case .vernacular:
                EmptyView()
            case .story:
                EmptyView() // Rendered by pageContents, including its read footer.
            case .insight:
                englishParagraphs(content.readingReflectionParagraphs, for: page)
                    .accessibilityIdentifier("zhuangzi.reader.reflection-body")
                Text("Written as an original interpretation for contemporary English readers. It is not copied from a modern translation.")
                    .font(.footnote)
                    .foregroundStyle(ZhuangziTheme.muted)
            }
        } else {
            ContentUnavailableView(
                "English edition in progress",
                systemImage: "character.book.closed",
                description: Text("This chapter will appear after its complete English edition is ready.")
            )
            .foregroundStyle(ZhuangziTheme.muted)
        }
    }

    private func englishParagraphs(
        _ paragraphs: [String],
        for page: ChineseReaderSection
    ) -> some View {
        let layouts = ZhuangziNarrationProgress.lineLayouts(paragraphs)
        return VStack(alignment: .leading, spacing: englishTypography.paragraphSpacing) {
            ForEach(Array(paragraphs.enumerated()), id: \.offset) { index, paragraph in
                narrationText(
                    paragraph,
                    layout: layouts[index],
                    mode: page.readingMode
                )
                    .font(.system(size: readingSize, weight: .regular, design: .serif))
                    .lineSpacing(englishTypography.lineSpacing)
                    .textSelection(.enabled)
                    .id(ZhuangziReaderScrollPosition.paragraph(index))
            }
        }
        .scrollTargetLayout()
        .frame(maxWidth: ZhuangziEnglishReadingTypography.maximumMeasure, alignment: .leading)
        .frame(maxWidth: .infinity, alignment: .center)
    }

    private func narrationText(
        _ text: String,
        layout: ZhuangziNarrationLineLayout,
        mode: ReadingMode,
        passageID: Int? = nil
    ) -> Text {
        let baseColor = ZhuangziTheme.parchment.opacity(0.94)
        guard speech.isActive(chapter: chapter.number, mode: mode, passageID: passageID) else {
            return Text(text).foregroundColor(baseColor)
        }

        let highlightedCount = ZhuangziNarrationProgress.highlightedCharacterCount(
            in: text,
            layout: layout,
            spokenCount: speech.spokenCount,
            currentSegmentProgress: speech.currentSegmentProgress
        )
        guard highlightedCount > 0 else {
            return Text(text).foregroundColor(baseColor)
        }

        let highlightEnd = text.index(text.startIndex, offsetBy: highlightedCount)
        return Text(String(text[..<highlightEnd])).foregroundColor(ZhuangziTheme.jade)
            + Text(String(text[highlightEnd...])).foregroundColor(baseColor)
    }

    @ViewBuilder private func chineseContent(for page: ChineseReaderSection) -> some View {
        switch page {
        case .story:
            EmptyView() // Stories have their own scroll container.
        case .original:
            VStack(alignment: .leading, spacing: 18) {
                if !chapter.readerGlossary.isEmpty {
                    Label("浅色词语可点击查看读音和解释", systemImage: "character.book.closed")
                        .font(.footnote)
                        .foregroundStyle(ZhuangziTheme.muted)
                        .opacity(glossaryHighlightsEnabled ? 1 : 0)
                        .frame(height: glossaryHighlightsEnabled ? nil : 0)
                        .accessibilityHidden(!glossaryHighlightsEnabled)
                        .id(ZhuangziReaderScrollPosition.hint)
                }
                ForEach(Array(chapter.originalParagraphs.enumerated()), id: \.offset) { index, paragraph in
                    originalParagraph(paragraph)
                        .id(ZhuangziReaderScrollPosition.paragraph(index))
                }

                Divider().overlay(ZhuangziTheme.muted.opacity(0.3))
                Link(destination: chapter.sourceURL) {
                    Label("原文来源：维基文库公版《庄子》", systemImage: "link")
                        .font(.footnote)
                }
                .foregroundStyle(ZhuangziTheme.jade)
                .id(ZhuangziReaderScrollPosition.source)
            }
            .scrollTargetLayout()
            .environment(\.openURL, OpenURLAction { url in
                guard
                    let entryID = ZhuangziGlossary.entryID(from: url),
                    let entry = chapter.readerGlossary.first(where: { $0.id == entryID })
                else {
                    return .systemAction
                }
                withAnimation(reduceMotion ? nil : ZhuangziMotion.reveal) {
                    selectedGlossaryEntry = entry
                }
                return .handled
            })
        case .vernacular:
            if chapter.vernacularParagraphs.isEmpty {
                ContentUnavailableView(
                    "白话稿正在整理",
                    systemImage: "text.book.closed",
                    description: Text("当前仅开放《逍遥游》白话稿供审阅。")
                )
                .foregroundStyle(ZhuangziTheme.muted)
            } else {
                VStack(alignment: .leading, spacing: 18) {
                    ForEach(Array(chapter.vernacularParagraphs.enumerated()), id: \.offset) { index, paragraph in
                        Text(paragraph)
                            .font(.system(size: readingSize))
                            .lineSpacing(8)
                            .foregroundStyle(ZhuangziTheme.parchment.opacity(0.94))
                            .textSelection(.enabled)
                            .id(ZhuangziReaderScrollPosition.paragraph(index))
                    }
                }
                .scrollTargetLayout()
            }
        case .insight:
            VStack(alignment: .leading, spacing: 18) {
                ForEach(Array(chapter.insightParagraphs.enumerated()), id: \.offset) { index, paragraph in
                    Text(paragraph)
                        .font(.system(size: readingSize))
                        .lineSpacing(8)
                        .foregroundStyle(ZhuangziTheme.parchment.opacity(0.94))
                        .textSelection(.enabled)
                        .id(ZhuangziReaderScrollPosition.paragraph(index))
                }
            }
            .scrollTargetLayout()
            .accessibilityIdentifier("zhuangzi.reader.insight-body")
            Text("这是中文母稿的首轮编辑稿，用于核对观点、语气和篇章范围，不是受版权保护的现代译文摘录。")
                .font(.footnote)
                .foregroundStyle(ZhuangziTheme.muted)
        }
    }

    @ViewBuilder private func storyList(height: CGFloat) -> some View {
        ForEach(Array(stories.enumerated()), id: \.element.id) { offset, story in
            let edition = story.edition(for: language)
            let open = expandedStoryID == story.id
            let read = readHistory.contains(.story(story.passageID), chapter: chapter.id, language: language)
            VStack(alignment: .leading, spacing: 0) {
                Rectangle().fill(ZhuangziTheme.rule).frame(height: 1)
                Button {
                    toggleStory(story)
                } label: {
                    HStack(alignment: .firstTextBaseline, spacing: 12) {
                        Text(String(format: "%02d", offset + 1))
                            .font(.footnote.monospacedDigit())
                            .foregroundStyle(open ? ZhuangziTheme.ember : ZhuangziTheme.muted)
                        VStack(alignment: .leading, spacing: 3) {
                            if let note = story.kind.note(in: language) {
                                Text(note).font(.caption).foregroundStyle(ZhuangziTheme.muted)
                            }
                            let title = language == .english && open
                                ? narrationText(edition.title, layout: ZhuangziNarrationProgress.lineLayouts([edition.title])[0],
                                                mode: .story, passageID: story.passageID)
                                : Text(edition.title).foregroundColor(ZhuangziTheme.parchment)
                            title.font(.system(size: readingSize + 1, weight: .medium, design: .serif))
                                .fixedSize(horizontal: false, vertical: true)
                        }
                        Spacer(minLength: 4)
                        if read {
                            Image(systemName: "checkmark")
                                .font(.caption.weight(.medium))
                                .foregroundStyle(ZhuangziTheme.muted)
                                .accessibilityHidden(true)
                        }
                        Image(systemName: "chevron.down")
                            .font(.caption.weight(.semibold))
                            .foregroundStyle(open ? ZhuangziTheme.ember : ZhuangziTheme.muted)
                            .rotationEffect(open ? .degrees(180) : .zero)
                            .animation(reduceMotion ? nil : ZhuangziMotion.selection, value: open)
                            .accessibilityHidden(true)
                    }
                    .frame(maxWidth: .infinity, minHeight: 48, alignment: .leading)
                    .padding(.vertical, 5)
                    .contentShape(Rectangle())
                }
                .buttonStyle(ZhuangziPressFeedback())
                .accessibilityLabel(Text([edition.title, story.kind.note(in: language)].compactMap { $0 }.joined(separator: ", ")))
                .accessibilityValue(Text((open ? language.pick(zh: "已展开", en: "Expanded") : language.pick(zh: "已收起", en: "Collapsed"))
                    + (read ? language.pick(zh: "，已读", en: ", read") : "")))
                .accessibilityIdentifier("zhuangzi.story.row.\(story.id)")
                if open {
                    ZhuangziReaderReveal {
                        VStack(alignment: .leading, spacing: 0) {
                            storyDetail(story, edition: edition)
                            readFooter(.story(story.passageID), page: .story, height: height)
                        }
                    }
                }
            }
            .frame(maxWidth: ZhuangziEnglishReadingTypography.maximumMeasure, alignment: .leading)
            .frame(maxWidth: .infinity, alignment: .center)
            .id(ZhuangziReaderScrollPosition.storyRow(story.id))
        }
    }

    private func storyDetail(_ story: ZhuangziStory, edition: ZhuangziStory.Edition) -> some View {
        let lines = edition.lines(in: language)
        let layouts = language == .english ? ZhuangziNarrationProgress.lineLayouts(lines) : []
        return VStack(alignment: .leading, spacing: language == .english ? englishTypography.paragraphSpacing : 18) {
            if language == .english {
                Button(action: toggleNarration) {
                    Label(narrationButtonTitle, systemImage: narrationIsActive && speech.isPlaying ? "pause.fill" : "speaker.wave.2")
                        .font(.subheadline.weight(.medium))
                        .frame(minHeight: 44)
                }
                .buttonStyle(ZhuangziPressFeedback())
                .foregroundStyle(ZhuangziTheme.jade)
                .accessibilityIdentifier("zhuangzi.story.listen.\(story.id)")
            }
            ForEach(lines.indices.dropFirst(), id: \.self) { index in
                let isHeading = index == edition.wisdomHeadingIndex
                let line = language == .english
                    ? narrationText(lines[index], layout: layouts[index], mode: .story, passageID: story.passageID)
                    : Text(lines[index]).foregroundColor(ZhuangziTheme.parchment)
                line
                    .font(.system(size: isHeading ? readingSize + 2 : readingSize,
                                  weight: isHeading ? .semibold : .regular, design: .serif))
                    .lineSpacing(language == .english ? englishTypography.lineSpacing : 8)
                    .padding(.top, isHeading ? 8 : 0)
                    .accessibilityAddTraits(isHeading ? .isHeader : [])
                    .accessibilityIdentifier("zhuangzi.story.\(isHeading ? "wisdom" : "line.\(index)").\(story.id)")
                    .textSelection(.enabled)
            }
        }
        .padding(.vertical, 8)
    }

    private func toggleStory(_ story: ZhuangziStory) {
        pendingListen = nil
        if speech.isActive(chapter: chapter.number), speech.mode == .story { speech.stop() }
        // Commit the new row heights first; animating the stack can place the
        // full-height body on top of still-moving neighbouring headings.
        expandedStoryID = expandedStoryID == story.id ? nil : story.id
        prepareNarration()
    }

    private func readFooter(_ unit: ZhuangziReadUnit, page: ChineseReaderSection, height: CGFloat) -> some View {
        let key = unit.key(chapter: chapter.id, language: language) ?? ""
        return ZhuangziReadFooter(
            key: key, page: page, height: height, language: language,
            active: readerIsVisible && section == page && scenePhase == .active && selectedGlossaryEntry == nil,
            selected: section == page,
            read: readHistory.contains(unit, chapter: chapter.id, language: language),
            setRead: { readHistory.set($0, unit, chapter: chapter.id, language: language) }
        ).id(key)
    }

    @ViewBuilder private func originalParagraph(_ paragraph: String) -> some View {
        if glossaryHighlightsEnabled {
            Text(annotatedParagraph(paragraph))
                .lineSpacing(8)
                .textSelection(.enabled)
        } else {
            Text(paragraph)
                .font(.system(size: readingSize, design: .serif))
                .lineSpacing(8)
                .foregroundStyle(ZhuangziTheme.parchment.opacity(0.94))
                .textSelection(.enabled)
        }
    }

    private func annotatedParagraph(_ paragraph: String) -> AttributedString {
        let segments = ZhuangziGlossary.segments(in: paragraph, entries: chapter.readerGlossary)
        var result = AttributedString()

        for segment in segments {
            var value = AttributedString(segment.text)
            value.font = .system(size: readingSize, design: .serif)
            value.foregroundColor = ZhuangziTheme.parchment.opacity(0.94)
            if let entry = segment.entry {
                value.foregroundColor = ZhuangziTheme.jade
                value.backgroundColor = ZhuangziTheme.jade.opacity(0.13)
                value.link = ZhuangziGlossary.linkURL(for: entry)
            }
            result.append(value)
        }
        return result
    }

    private var chapterNavigation: some View {
        HStack(spacing: 12) {
            if let chapterIndex, chapterIndex > chapters.startIndex {
                Button {
                    showChapter(at: chapters.index(before: chapterIndex))
                } label: {
                    Label(language.pick(zh: "上一篇", en: "Previous"), systemImage: "chevron.left")
                }
                .buttonStyle(ZhuangziActionStyle(primary: false))
            }
            if let chapterIndex, chapterIndex < chapters.index(before: chapters.endIndex) {
                Button {
                    showChapter(at: chapters.index(after: chapterIndex))
                } label: {
                    HStack(spacing: 7) {
                        Text(language.pick(zh: "下一篇", en: "Next"))
                        Image(systemName: "chevron.right").accessibilityHidden(true)
                    }
                }
                .buttonStyle(ZhuangziActionStyle(primary: true))
            }
        }
        .padding(.top, 8)
    }

    private var narrationButtonTitle: String {
        if showsPendingNarration { return "Narration setup" }
        if narrationIsActive, speech.isPreparing { return "Preparing voice" }
        if narrationIsActive, speech.isPlaying { return "Pause narration" }
        if narrationIsActive { return "Resume narration" }
        return section == .story ? "Listen to this story" : "Listen to \(section.title(for: language))"
    }

    private func narrationLines() -> [String] {
        guard let englishContent else { return [] }
        return switch section {
        case .original: englishContent.readingTextParagraphs
        case .vernacular: englishContent.plainTextParagraphs
        case .insight: englishContent.readingReflectionParagraphs
        case .story: expandedStory?.edition(for: language).lines(in: language) ?? []
        }
    }

    private func prepareNarration() {
        guard language == .english, narrationPreparation.isReady else { return }
        let lines = narrationLines()
        guard !lines.isEmpty else { return }
        speech.rateScale = speechRate
        speech.prepare(
            chapter: chapter.number,
            mode: section.readingMode,
            lines: lines, passageID: narrationPassageID
        )
    }

    private func toggleNarration() {
        guard language == .english, readerIsVisible, scenePhase == .active else { return }
        let lines = narrationLines()
        guard !lines.isEmpty else { return }
        guard narrationPreparation.isReady else {
            pendingListen = ListenIntent(target: narrationTarget)
            narrationPreparation.requestPreparation(trigger: .listenIntent)
            return
        }
        pendingListen = nil
        speech.rateScale = speechRate
        speech.toggle(
            chapter: chapter.number,
            mode: section.readingMode,
            lines: lines, passageID: narrationPassageID
        )
    }

    private func playPendingNarrationIfReady() {
        guard let intent = pendingListen, narrationPreparation.isReady,
              narrationPreparation.prompt == nil, readerIsVisible, scenePhase == .active else { return }
        pendingListen = nil
        guard intent.target == narrationTarget, intent.expiresAt > .now,
              narrationPreparation.isPreparationRequested else { return }
        toggleNarration()
    }

    private var preparationBar: some View {
        let state = narrationPreparation.downloadState
        return ZhuangziPlayerPanel {
            if state.phase == .downloading, let progress = state.progress {
                ProgressView(value: progress).tint(ZhuangziTheme.jade).accessibilityLabel("Narration preparation progress")
            }
            HStack(spacing: 12) {
                if !state.canRetry, !narrationPreparation.isWaitingForWiFi {
                    ProgressView().tint(ZhuangziTheme.jade).accessibilityHidden(true)
                }
                VStack(alignment: .leading, spacing: 4) {
                    Text(narrationPreparation.statusText)
                        .font(.subheadline.weight(.semibold))
                        .accessibilityIdentifier("zhuangzi.reader.preparation-status")
                    if state.canRetry || narrationPreparation.isWaitingForWiFi {
                        Button(state.canRetry ? "Try Again" : "Download Options", action: toggleNarration)
                            .font(.footnote.weight(.semibold))
                            .frame(minHeight: ZhuangziTheme.touchTarget)
                    } else {
                        Text("We’ll start here when it’s ready.")
                            .font(.caption)
                            .foregroundStyle(ZhuangziTheme.muted)
                    }
                }
                Spacer(minLength: 0)
                Button {
                    pendingListen = nil
                } label: {
                    Image(systemName: "xmark")
                        .frame(width: ZhuangziTheme.touchTarget, height: ZhuangziTheme.touchTarget)
                        .contentShape(Rectangle())
                }
                .buttonStyle(ZhuangziPressFeedback())
                .accessibilityLabel("Cancel automatic playback")
            }
        }
    }

    private func showChapter(at index: Int) {
        speech.stop()
        pendingListen = nil
        selectedGlossaryEntry = nil
        expandedStoryID = nil
        section = .defaultSection
        readerPositions.reset()
        chapterID = chapters[index].id
    }

    private func dismissGlossary() {
        withAnimation(reduceMotion ? nil : ZhuangziMotion.reveal) {
            selectedGlossaryEntry = nil
        }
    }
}

/// A fade local to the new content, without animating neighbouring geometry.
private struct ZhuangziReaderReveal<Content: View>: View {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var visible = false
    @ViewBuilder let content: () -> Content

    var body: some View {
        content()
            .opacity(visible || reduceMotion ? 1 : 0)
            .onAppear { withAnimation(reduceMotion ? nil : ZhuangziMotion.reveal) { visible = true } }
    }
}

/// Page TabViews preload their neighbours. Visibility alone (or onAppear)
/// is therefore not evidence that someone actually reached this ending.
private struct ZhuangziReadFooter: View {
    let key: String
    let page: ChineseReaderSection
    let height: CGFloat
    let language: ZhuangziAppLanguage
    let active: Bool
    let selected: Bool
    let read: Bool
    let setRead: (Bool) -> Void
    @State private var visible = false
    @State private var suppressAutomatic = false

    var body: some View {
        Button {
            suppressAutomatic = read
            setRead(!read)
        } label: {
            Label(read ? language.pick(zh: "已读", en: "Read") : language.pick(zh: "标为已读", en: "Mark as read"),
                  systemImage: read ? "checkmark.circle" : "circle")
                .font(.caption)
                .foregroundStyle(ZhuangziTheme.muted)
                .frame(minHeight: 44)
        }
        .buttonStyle(.plain)
        .accessibilityHint(read ? language.pick(zh: "点按改为未读", en: "Mark as unread") : "")
        .accessibilityIdentifier("zhuangzi.read.\(key)")
        .onGeometryChange(for: Bool.self) { geometry in
            let y = geometry.frame(in: .named(page.id)).midY
            return height > 0 && y >= 0 && y <= height
        } action: { visible = $0 }
        .onChange(of: selected) { _, selected in
            if !selected { suppressAutomatic = false }
        }
        .task(id: active && visible && !read && !suppressAutomatic) {
            guard active && visible && !read && !suppressAutomatic else { return }
            do { try await Task.sleep(for: .seconds(2)) } catch { return }
            guard !Task.isCancelled else { return }
            setRead(true)
        }
    }
}

private struct ZhuangziPlaybackBar: View {
    @Bindable var speech: SpeechPlayer
    let toggle: () -> Void
    let stop: () -> Void

    private var progress: Double {
        guard speech.totalCount > 0 else { return 0 }
        return min(
            1,
            (Double(speech.spokenCount) + speech.currentSegmentProgress)
                / Double(speech.totalCount)
        )
    }

    var body: some View {
        ZhuangziPlayerPanel {
            ProgressView(value: progress)
                .tint(ZhuangziTheme.jade)
                .accessibilityLabel("Playback progress")
            HStack(spacing: 12) {
                Button(action: toggle) {
                    Group {
                        if speech.isPreparing {
                            ProgressView().tint(ZhuangziTheme.ink)
                        } else {
                            Image(systemName: speech.isPlaying ? "pause.fill" : "play.fill")
                        }
                    }
                    .frame(width: ZhuangziTheme.touchTarget, height: ZhuangziTheme.touchTarget)
                    .background(ZhuangziTheme.jade, in: Circle())
                    .foregroundStyle(ZhuangziTheme.ink)
                }
                .buttonStyle(ZhuangziPressFeedback())
                .disabled(speech.isPreparing)
                .accessibilityLabel(speech.isPreparing ? "Preparing voice" : speech.isPlaying ? "Pause narration" : "Resume narration")
                .accessibilityIdentifier("zhuangzi.reader.playback-toggle")

                VStack(alignment: .leading, spacing: 4) {
                    Text(speech.isPreparing ? "Preparing voice" : speech.isPlaying ? "Now reading" : "Paused")
                        .font(.subheadline.weight(.semibold))
                        .foregroundStyle(ZhuangziTheme.jade)
                    Text(speech.currentSegmentText ?? "Narration will begin shortly.")
                        .font(.caption)
                        .foregroundStyle(ZhuangziTheme.muted)
                        .lineLimit(2, reservesSpace: true)
                        .accessibilityHidden(true) // The same text is available in the reader.
                }
                Spacer(minLength: 4)
                Button(action: stop) {
                    Image(systemName: "xmark")
                        .frame(width: ZhuangziTheme.touchTarget, height: ZhuangziTheme.touchTarget)
                        .foregroundStyle(ZhuangziTheme.muted)
                        .contentShape(Rectangle())
                }
                .buttonStyle(ZhuangziPressFeedback())
                .accessibilityLabel("Stop narration")
            }
        }
    }
}

private struct ZhuangziPlayerPanel<Content: View>: View {
    @ViewBuilder let content: () -> Content

    var body: some View {
        VStack(alignment: .leading, spacing: 10, content: content)
            .padding(12)
            .foregroundStyle(ZhuangziTheme.parchment)
            .background(ZhuangziTheme.raisedInk, in: RoundedRectangle(cornerRadius: ZhuangziTheme.panelRadius))
            .overlay {
                RoundedRectangle(cornerRadius: ZhuangziTheme.panelRadius)
                    .strokeBorder(ZhuangziTheme.rule, lineWidth: 1)
                    .allowsHitTesting(false)
            }
    }
}

private struct GlossaryBubble: View {
    let entry: ZhuangziGlossaryEntry
    let dismiss: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(alignment: .firstTextBaseline) {
                Text(entry.term)
                    .font(.system(size: 28, weight: .semibold, design: .serif))
                    .foregroundStyle(ZhuangziTheme.parchment)
                Spacer(minLength: 18)
                Button(action: dismiss) {
                    Image(systemName: "xmark.circle.fill")
                        .font(.title3)
                        .foregroundStyle(ZhuangziTheme.muted)
                        .frame(width: 44, height: 44)
                        .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .accessibilityLabel("关闭释义")
            }

            Text(entry.pinyin)
                .font(.subheadline.weight(.semibold))
                .foregroundStyle(ZhuangziTheme.jade)
            Text(entry.definition)
                .font(.body)
                .lineSpacing(4)
                .foregroundStyle(ZhuangziTheme.parchment.opacity(0.92))
                .fixedSize(horizontal: false, vertical: true)
        }
        .padding(18)
        .frame(maxWidth: 420, alignment: .leading)
        .background(
            ZhuangziTheme.raisedInk,
            in: RoundedRectangle(cornerRadius: 20, style: .continuous)
        )
        .overlay {
            RoundedRectangle(cornerRadius: 20, style: .continuous)
                .stroke(ZhuangziTheme.jade.opacity(0.32), lineWidth: 1)
        }
        .shadow(color: .black.opacity(0.34), radius: 18, y: 8)
        .accessibilityElement(children: .contain)
    }
}
