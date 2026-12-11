import Audio
import Purchases
import SwiftUI
import UIKit

public struct ZhuangziRoot: View {
    @State private var saved = ZhuangziSavedStore()
    @State private var chapterAccess: ZhuangziChapterAccess
    @State private var store = StoreModel(productIDs: [ZhuangziChapterAccess.productID])
    @State private var readHistory: ZhuangziReadHistory
    @State private var speech: SpeechPlayer
    @State private var audition: VoiceAudition
    @State private var narrationPreparation: NarrationPreparationModel
    @AppStorage("contentLanguage") private var languageRaw = ZhuangziAppLanguage.english.rawValue
    private let allChapters = ZhuangziChineseReviewCatalog.chapters

    /// Read the previous consent before iOS delivers background session events.
    public static func configureNarrationTransfer(_ manager: any RemoteModelManaging) {
        NarrationPreparationModel.configureTransfer(manager)
    }

    public init(modelManager: (any RemoteModelManaging)? = nil) {
        var defaults = UserDefaults.standard
        #if DEBUG
        if let value = ProcessInfo.processInfo.environment["ZHUANGZI_TEST_READ_SUITE"], UUID(uuidString: value) != nil {
            defaults = UserDefaults(suiteName: "zhuangzi.ui-test.read." + value) ?? defaults
        }
        #endif
        _readHistory = State(initialValue: ZhuangziReadHistory(defaults: defaults))
        _chapterAccess = State(initialValue: ZhuangziChapterAccess(defaults: defaults))
        let manager = modelManager ?? RemoteModelManager.shared
        _speech = State(initialValue: SpeechPlayer(modelManager: manager))
        _audition = State(initialValue: VoiceAudition(modelManager: manager))
        _narrationPreparation = State(initialValue: NarrationPreparationModel(manager: manager, defaults: defaults))
    }

    private var language: ZhuangziAppLanguage {
        ZhuangziAppLanguage(rawValue: languageRaw) ?? .chinese
    }

    private var chapters: [ZhuangziChapter] {
        language == .english
            ? ZhuangziEnglishReviewCatalog.availableChapters(from: allChapters)
            : allChapters
    }

    public var body: some View {
        TabView {
            NavigationStack {
                WanderView(chapters: chapters, saved: saved, language: language)
                    .navigationDestination(for: ZhuangziChapter.self) { chapter in
                        ChapterReaderView(chapter: chapter, chapters: chapters, saved: saved)
                    }
            }
            .tabItem { Label(language.pick(zh: "漫游", en: "Explore"), systemImage: "sparkles") }

            NavigationStack {
                ChaptersView(chapters: chapters, saved: saved, language: language)
                    .navigationDestination(for: ZhuangziChapter.self) { chapter in
                        ChapterReaderView(chapter: chapter, chapters: chapters, saved: saved)
                    }
            }
            .tabItem { Label(language.pick(zh: "篇章", en: "Chapters"), systemImage: "books.vertical") }

            NavigationStack {
                SavedView(chapters: chapters, saved: saved, language: language)
                    .navigationDestination(for: ZhuangziChapter.self) { chapter in
                        ChapterReaderView(chapter: chapter, chapters: chapters, saved: saved)
                    }
            }
            .tabItem { Label(language.pick(zh: "书签", en: "Bookmarks"), systemImage: "bookmark") }

            NavigationStack {
                ZhuangziSettingsView(saved: saved)
            }
            .tabItem { Label(language.pick(zh: "设置", en: "Settings"), systemImage: "slider.horizontal.3") }
        }
        .tint(ZhuangziTheme.jade)
        .preferredColorScheme(.dark)
        .environment(speech)
        .environment(audition)
        .environment(narrationPreparation)
        .environment(chapterAccess)
        .environment(store)
        .task { await store.loadProducts() }
        .task { await narrationPreparation.recognizeInstalledModel() }
        .environment(readHistory)
        .onAppear {
            speech.onReadingFinished = { [chapters = allChapters, history = readHistory] number, mode, passageID, audioLanguage in
                guard let chapter = chapters.first(where: { $0.number == number }),
                      let edition = ZhuangziAppLanguage(rawValue: audioLanguage.rawValue) else { return }
                let unit: ZhuangziReadUnit
                switch mode {
                case .story:
                    guard let passageID, ZhuangziStoryCatalog.byChapter[chapter.id]?.contains(where: { $0.passageID == passageID }) == true else { return }
                    unit = .story(passageID)
                case .original: unit = .layer(.original)
                case .vernacular: unit = .layer(.vernacular)
                case .interpretation: unit = .layer(.insight)
                }
                history.set(true, unit, chapter: chapter.id, language: edition)
            }
        }
        .onChange(of: languageRaw) { _, _ in
            speech.stop()
            audition.stop()
        }
        .sheet(item: Binding(
            get: { narrationPreparation.prompt },
            set: { value in
                if value == nil, narrationPreparation.prompt != nil {
                    narrationPreparation.deferPreparation()
                }
            }
        )) { prompt in
            NarrationPreparationDisclosure(
                prompt: prompt,
                downloadSizeText: narrationPreparation.downloadSizeText,
                useWiFiOnly: narrationPreparation.approveWiFiOnly,
                useCellular: narrationPreparation.approveCellular,
                deferPreparation: narrationPreparation.deferPreparation
            )
        }
    }
}

private struct WanderView: View {
    let chapters: [ZhuangziChapter]
    @Bindable var saved: ZhuangziSavedStore
    let language: ZhuangziAppLanguage
    @ScaledMetric(relativeTo: .largeTitle) private var titleSize = 35.0

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 24) {
                VStack(alignment: .leading, spacing: 9) {
                    Text(language.pick(zh: "庄子", en: "ZHUANGZI"))
                        .font(.caption.weight(.semibold))
                        .tracking(3.5)
                        .foregroundStyle(ZhuangziTheme.ember)
                    Text(language.pick(zh: "乘物以游心", en: "Wander beyond the useful"))
                        .font(.system(size: titleSize, weight: .medium, design: .serif))
                        .foregroundStyle(ZhuangziTheme.parchment)
                        .accessibilityAddTraits(.isHeader)
                }

                if let featured = chapters.first {
                    NavigationLink(value: featured) {
                        FeaturedChapterCard(chapter: featured, language: language)
                    }
                    .buttonStyle(ZhuangziPressFeedback())
                    .accessibilityIdentifier("zhuangzi.explore.featured")
                }

                readingBanner
                chapterGroups
            }
            .padding(ZhuangziTheme.pageInset)
        }
        .background(ZhuangziTheme.background.ignoresSafeArea())
    }

    @ViewBuilder private var chapterGroups: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(language.pick(zh: "全书三十三篇", en: "All 33 Chapters"))
                .font(.title3.weight(.semibold))
                .foregroundStyle(ZhuangziTheme.parchment)
                .accessibilityAddTraits(.isHeader)

            ForEach(ZhuangziDivision.allCases, id: \.self) { division in
                let count = chapters.count { $0.division == division }
                NavigationLink {
                    ChaptersView(
                        chapters: chapters,
                        saved: saved,
                        language: language,
                        initialDivision: division
                    )
                } label: {
                    HStack(spacing: 10) {
                        Text(language.pick(zh: division.chineseTitle, en: division.title))
                            .font(.headline)
                        Spacer()
                        Text(language.pick(
                            zh: "\(count) 篇",
                            en: count == 1 ? "1 chapter" : "\(count) chapters"
                        ))
                        .font(.subheadline)
                        .foregroundStyle(ZhuangziTheme.muted)
                        Image(systemName: "chevron.right")
                            .font(.caption.weight(.bold))
                            .foregroundStyle(ZhuangziTheme.jade)
                    }
                    .foregroundStyle(ZhuangziTheme.parchment)
                    .padding(.vertical, 12)
                    .padding(.horizontal, 13)
                    .frame(minHeight: 48)
                    .background(ZhuangziTheme.raisedInk, in: RoundedRectangle(cornerRadius: ZhuangziTheme.controlRadius))
                }
                .buttonStyle(ZhuangziPressFeedback())
            }
        }
    }

    private var readingBanner: some View {
        HStack(alignment: .top, spacing: 13) {
            Image(systemName: language == .english ? "waveform" : "doc.text.magnifyingglass")
                .font(.title3)
                .foregroundStyle(ZhuangziTheme.ember)
            VStack(alignment: .leading, spacing: 5) {
                Text(language.pick(zh: "读故事，也读其中的智慧", en: "Read, reflect, listen"))
                    .font(.headline)
                    .foregroundStyle(ZhuangziTheme.parchment)
                Text(language.pick(
                    zh: "全书 33 篇，含原文、白话、解读与故事。任选 3 篇免费阅读，一次购买解锁全书。",
                    en: "Explore all 33 chapters through text, reflections, and stories. Choose any 3 chapters free; unlock the full book with one purchase."
                ))
                .font(.footnote)
                .foregroundStyle(ZhuangziTheme.muted)
                .fixedSize(horizontal: false, vertical: true)
            }
        }
        .padding(.vertical, 4)
    }
}

private struct FeaturedChapterCard: View {
    let chapter: ZhuangziChapter
    let language: ZhuangziAppLanguage
    @ScaledMetric(relativeTo: .title) private var titleSize = 30.0

    private static let coverMark: UIImage? = {
        guard let url = Bundle(for: ZhuangziCoverBundleToken.self).url(
            forResource: "ZhuangziCoverMark", withExtension: "png"
        ) else { return nil }
        return UIImage(contentsOfFile: url.path)
    }()

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(language.pick(zh: "内篇 · 第一篇", en: "Inner Chapter 1"))
                .font(.caption.weight(.semibold))
                .foregroundStyle(ZhuangziTheme.ember)
            Text(chapter.localizedTitle(for: language))
                .font(.system(size: titleSize, weight: .semibold, design: .serif))
                .foregroundStyle(ZhuangziTheme.parchment)
                .fixedSize(horizontal: false, vertical: true)
                .accessibilityAddTraits(.isHeader)
            Text(language.pick(
                zh: "鲲化为鹏，借风南徙。小鸟笑它飞得太远。逍遥一定要飞得远吗？",
                en: "A fish becomes a bird. A cicada laughs at its flight. What does it take to be free?"
            ))
                .font(.footnote)
                .foregroundStyle(ZhuangziTheme.muted)
                .lineSpacing(2)
                .fixedSize(horizontal: false, vertical: true)
            HStack(spacing: 8) {
                Text(language.pick(zh: "阅读本篇", en: "Read chapter"))
                    .font(.subheadline.weight(.semibold))
                Image(systemName: "arrow.right")
                    .font(.caption.weight(.semibold))
                    .accessibilityHidden(true)
            }
            .foregroundStyle(ZhuangziTheme.jade)
            .padding(.top, 3)
        }
        .padding(20)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(alignment: .topTrailing) {
            ZStack(alignment: .topTrailing) {
                LinearGradient(colors: [ZhuangziTheme.raisedInk, ZhuangziTheme.featureInk],
                               startPoint: .bottomLeading, endPoint: .topTrailing)
                if let coverMark = Self.coverMark {
                    Image(uiImage: coverMark)
                        .resizable()
                        .scaledToFit()
                        .frame(width: 158, height: 158)
                        .opacity(0.60)
                        .blendMode(.screen)
                        .offset(x: 13, y: -12)
                }
                LinearGradient(colors: [ZhuangziTheme.raisedInk, ZhuangziTheme.raisedInk.opacity(0.86), .clear],
                               startPoint: .leading, endPoint: .trailing)
            }
            .compositingGroup()
            .accessibilityHidden(true)
        }
        .clipShape(RoundedRectangle(cornerRadius: ZhuangziTheme.panelRadius))
        .overlay {
            RoundedRectangle(cornerRadius: ZhuangziTheme.panelRadius)
                .strokeBorder(ZhuangziTheme.rule, lineWidth: 1)
                .allowsHitTesting(false)
        }
        .contentShape(RoundedRectangle(cornerRadius: ZhuangziTheme.panelRadius))
    }
}

private final class ZhuangziCoverBundleToken {}

private struct ChaptersView: View {
    let chapters: [ZhuangziChapter]
    @Bindable var saved: ZhuangziSavedStore
    let language: ZhuangziAppLanguage
    @State private var searchText = ""
    @State private var selectedDivision: ZhuangziDivision?

    init(
        chapters: [ZhuangziChapter],
        saved: ZhuangziSavedStore,
        language: ZhuangziAppLanguage,
        initialDivision: ZhuangziDivision? = nil
    ) {
        self.chapters = chapters
        self.saved = saved
        self.language = language
        _selectedDivision = State(initialValue: initialDivision)
    }

    private var results: [ZhuangziChapter] {
        let needle = searchText.trimmingCharacters(in: .whitespacesAndNewlines)
        return chapters.filter { chapter in
            let divisionMatches = selectedDivision.map { chapter.division == $0 } ?? true
            let searchable = [
                chapter.localizedTitle(for: language),
                chapter.localizedOverview(for: language),
            ] + chapter.localizedThemes(for: language)
            let textMatches = needle.isEmpty || searchable.contains {
                $0.localizedCaseInsensitiveContains(needle)
            }
            return divisionMatches && textMatches
        }
    }

    var body: some View {
        ZStack {
            ZhuangziTheme.background.ignoresSafeArea()
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    Text(language.pick(zh: "三十三篇", en: "Chapters"))
                        .font(.system(size: 34, weight: .medium, design: .serif))
                        .foregroundStyle(ZhuangziTheme.parchment)
                    Text(language.pick(
                        zh: "按内篇、外篇和杂篇阅读，也可以搜索主题或解读内容。",
                        en: "Browse the Inner, Outer, and Miscellaneous Chapters, or search by title and theme."
                    ))
                    .foregroundStyle(ZhuangziTheme.muted)

                    divisionPicker

                    if results.isEmpty {
                        ContentUnavailableView.search(text: searchText)
                            .foregroundStyle(ZhuangziTheme.muted)
                    }
                    LazyVStack(spacing: 8) {
                        ForEach(results) { chapter in
                            NavigationLink {
                                ChapterReaderView(
                                    chapter: chapter,
                                    chapters: chapters,
                                    saved: saved
                                )
                            } label: {
                                ChapterRow(
                                    chapter: chapter,
                                    isSaved: saved.contains(chapter),
                                    language: language
                                )
                            }
                            .buttonStyle(ZhuangziPressFeedback())
                        }
                    }
                }
                .padding(22)
            }
        }
        .searchable(
            text: $searchText,
            prompt: language.pick(zh: "篇名或主题", en: "Title or theme")
        )
    }

    private var divisionPicker: some View {
        Picker(language.pick(zh: "分部", en: "Chapter group"), selection: $selectedDivision) {
            Text(language.pick(zh: "全部", en: "All")).tag(nil as ZhuangziDivision?)
            ForEach(ZhuangziDivision.allCases, id: \.self) { division in
                Text(language.pick(zh: division.chineseTitle, en: division == .miscellaneous ? "Misc." : division.title.components(separatedBy: " ")[0]))
                    .tag(division as ZhuangziDivision?)
            }
        }
        .pickerStyle(.segmented)
    }
}

private struct ChapterRow: View {
    @Environment(ZhuangziReadHistory.self) private var readHistory
    let chapter: ZhuangziChapter
    let isSaved: Bool
    let language: ZhuangziAppLanguage

    var body: some View {
        HStack(spacing: 14) {
            ZStack {
                Circle().fill(ZhuangziTheme.jade.opacity(0.16))
                Text(String(format: "%02d", chapter.number))
                    .font(.caption.monospacedDigit().weight(.bold))
                    .foregroundStyle(ZhuangziTheme.jade)
            }
            .frame(width: 44, height: 44)

            VStack(alignment: .leading, spacing: 4) {
                HStack {
                    Text(chapter.localizedTitle(for: language))
                        .font(.headline)
                        .foregroundStyle(ZhuangziTheme.parchment)
                    if isSaved {
                        Image(systemName: "bookmark.fill")
                            .font(.caption)
                            .foregroundStyle(ZhuangziTheme.ember)
                    }
                }
                Text(language.pick(
                    zh: "\(chapter.division.chineseTitle) · 约 \(chapter.estimatedMinutes) 分钟",
                    en: "\(chapter.division.title) · \(chapter.localizedEstimatedMinutes(for: language)) min"
                ))
                .font(.caption)
                .foregroundStyle(ZhuangziTheme.muted)
            }
            let stories = ZhuangziStoryCatalog.byChapter[chapter.id] ?? []
            let count = readHistory.storyCount(stories, language: language)
            Spacer()
            if count > 0 {
                Text(language.pick(zh: "故事 \(count)/\(stories.count)", en: "\(count)/\(stories.count) stories"))
                    .font(.caption2.monospacedDigit())
                    .foregroundStyle(ZhuangziTheme.muted)
                    .accessibilityLabel(language.pick(zh: "故事已读 \(count)/\(stories.count)", en: "\(count) of \(stories.count) stories read"))
            }
            Image(systemName: "chevron.right")
                .foregroundStyle(ZhuangziTheme.muted)
        }
        .padding(12)
        .background(ZhuangziTheme.raisedInk, in: RoundedRectangle(cornerRadius: ZhuangziTheme.controlRadius))
        .contentShape(RoundedRectangle(cornerRadius: ZhuangziTheme.controlRadius))
    }
}

private struct SavedView: View {
    let chapters: [ZhuangziChapter]
    @Bindable var saved: ZhuangziSavedStore
    let language: ZhuangziAppLanguage

    private var savedChapters: [ZhuangziChapter] {
        saved.savedChapters(in: chapters)
    }

    var body: some View {
        ZStack {
            ZhuangziTheme.background.ignoresSafeArea()
            if savedChapters.isEmpty {
                ContentUnavailableView(
                    language.pick(zh: "还没有书签", en: "No bookmarks yet"),
                    systemImage: "bookmark",
                    description: Text(language.pick(
                        zh: "在任意篇章右上角添加书签，之后可以从这里继续阅读。",
                        en: "Bookmark a chapter from its top-right corner to return to it here."
                    ))
                )
                .foregroundStyle(ZhuangziTheme.parchment)
            } else {
                ScrollView {
                    LazyVStack(spacing: 11) {
                        ForEach(savedChapters) { chapter in
                            NavigationLink {
                                ChapterReaderView(
                                    chapter: chapter,
                                    chapters: chapters,
                                    saved: saved
                                )
                            } label: {
                                ChapterRow(chapter: chapter, isSaved: true, language: language)
                            }
                            .buttonStyle(ZhuangziPressFeedback())
                        }
                    }
                    .padding(22)
                }
            }
        }
        .navigationTitle(language.pick(zh: "书签", en: "Bookmarks"))
    }
}
