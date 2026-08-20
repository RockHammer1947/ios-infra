import SwiftUI

public struct ZhuangziRoot: View {
    @State private var saved = ZhuangziSavedStore()
    private let chapters = ZhuangziChineseReviewCatalog.chapters

    public init() {}

    public var body: some View {
        TabView {
            NavigationStack {
                WanderView(chapters: chapters, saved: saved)
                    .navigationDestination(for: ZhuangziChapter.self) { chapter in
                        ChapterReaderView(chapter: chapter, chapters: chapters, saved: saved)
                    }
            }
            .tabItem { Label("漫游", systemImage: "sparkles") }

            NavigationStack {
                ChaptersView(chapters: chapters, saved: saved)
                    .navigationDestination(for: ZhuangziChapter.self) { chapter in
                        ChapterReaderView(chapter: chapter, chapters: chapters, saved: saved)
                    }
            }
            .tabItem { Label("篇章", systemImage: "books.vertical") }

            NavigationStack {
                SavedView(chapters: chapters, saved: saved)
                    .navigationDestination(for: ZhuangziChapter.self) { chapter in
                        ChapterReaderView(chapter: chapter, chapters: chapters, saved: saved)
                    }
            }
            .tabItem { Label("书签", systemImage: "bookmark") }

            NavigationStack {
                ZhuangziSettingsView(saved: saved)
            }
            .tabItem { Label("设置", systemImage: "slider.horizontal.3") }
        }
        .tint(ZhuangziTheme.jade)
        .preferredColorScheme(.dark)
    }
}

private struct WanderView: View {
    let chapters: [ZhuangziChapter]
    @Bindable var saved: ZhuangziSavedStore

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 26) {
                VStack(alignment: .leading, spacing: 7) {
                    Text("庄子")
                        .font(.caption.weight(.semibold))
                        .tracking(5)
                        .foregroundStyle(ZhuangziTheme.jade)
                    Text("乘物以游心")
                        .font(.system(size: 40, weight: .medium, design: .serif))
                        .foregroundStyle(ZhuangziTheme.parchment)
                }

                reviewBanner

                if let featured = chapters.first {
                    NavigationLink(value: featured) {
                        FeaturedChapterCard(chapter: featured)
                    }
                    .buttonStyle(.plain)
                }

                VStack(alignment: .leading, spacing: 14) {
                    Text("全书三十三篇")
                        .font(.title3.weight(.semibold))
                        .foregroundStyle(ZhuangziTheme.parchment)

                    ForEach(ZhuangziDivision.allCases, id: \.self) { division in
                        let count = chapters.count { $0.division == division }
                        NavigationLink {
                            ChaptersView(chapters: chapters, saved: saved, initialDivision: division)
                        } label: {
                            HStack(spacing: 14) {
                                Circle()
                                    .fill(ZhuangziTheme.ember)
                                    .frame(width: 8, height: 8)
                                Text(division.chineseTitle)
                                    .font(.headline)
                                Spacer()
                                Text("\(count) 篇")
                                    .font(.subheadline)
                                    .foregroundStyle(ZhuangziTheme.muted)
                                Image(systemName: "chevron.right")
                                    .font(.caption.weight(.bold))
                                    .foregroundStyle(ZhuangziTheme.jade)
                            }
                            .foregroundStyle(ZhuangziTheme.parchment)
                            .padding(17)
                            .background(ZhuangziTheme.raisedInk, in: RoundedRectangle(cornerRadius: 17))
                        }
                        .buttonStyle(.plain)
                    }
                }
            }
            .padding(22)
        }
        .background(ZhuangziTheme.background.ignoresSafeArea())
    }

    private var reviewBanner: some View {
        HStack(alignment: .top, spacing: 13) {
            Image(systemName: "doc.text.magnifyingglass")
                .font(.title3)
                .foregroundStyle(ZhuangziTheme.ember)
            VStack(alignment: .leading, spacing: 5) {
                Text("中文母稿审阅版")
                    .font(.headline)
                    .foregroundStyle(ZhuangziTheme.parchment)
                Text("33 篇公版古文已完整载入；导读与解读为内部编辑稿。当前 TestFlight 全部开放。")
                    .font(.footnote)
                    .foregroundStyle(ZhuangziTheme.muted)
                    .fixedSize(horizontal: false, vertical: true)
            }
        }
        .padding(17)
        .background(ZhuangziTheme.raisedInk, in: RoundedRectangle(cornerRadius: 18))
        .overlay(
            RoundedRectangle(cornerRadius: 18)
                .stroke(ZhuangziTheme.ember.opacity(0.28), lineWidth: 1)
        )
    }
}

private struct FeaturedChapterCard: View {
    let chapter: ZhuangziChapter

    var body: some View {
        VStack(alignment: .leading, spacing: 20) {
            HStack {
                Text("从这里开始")
                    .font(.caption.weight(.bold))
                    .tracking(2)
                    .foregroundStyle(ZhuangziTheme.ember)
                Spacer()
                Image(systemName: "arrow.up.right")
                    .foregroundStyle(ZhuangziTheme.jade)
            }
            Spacer(minLength: 24)
            Image(systemName: "bird")
                .font(.system(size: 38, weight: .light))
                .foregroundStyle(ZhuangziTheme.jade)
            Text(chapter.title)
                .font(.system(size: 34, weight: .semibold, design: .serif))
                .foregroundStyle(ZhuangziTheme.parchment)
            Text(chapter.overview)
                .font(.subheadline)
                .foregroundStyle(ZhuangziTheme.muted)
                .lineLimit(3)
                .lineSpacing(3)
            HStack {
                Text("\(chapter.division.chineseTitle) · 第一篇")
                Spacer()
                Text("约 \(chapter.estimatedMinutes) 分钟")
            }
            .font(.caption)
            .foregroundStyle(ZhuangziTheme.muted)
        }
        .padding(22)
        .frame(maxWidth: .infinity, minHeight: 320, alignment: .leading)
        .background(
            LinearGradient(
                colors: [ZhuangziTheme.raisedInk, ZhuangziTheme.jade.opacity(0.13)],
                startPoint: .topLeading,
                endPoint: .bottomTrailing
            ),
            in: RoundedRectangle(cornerRadius: 28, style: .continuous)
        )
        .overlay(
            RoundedRectangle(cornerRadius: 28, style: .continuous)
                .stroke(ZhuangziTheme.jade.opacity(0.22), lineWidth: 1)
        )
    }
}

private struct ChaptersView: View {
    let chapters: [ZhuangziChapter]
    @Bindable var saved: ZhuangziSavedStore
    @State private var searchText = ""
    @State private var selectedDivision: ZhuangziDivision?

    init(
        chapters: [ZhuangziChapter],
        saved: ZhuangziSavedStore,
        initialDivision: ZhuangziDivision? = nil
    ) {
        self.chapters = chapters
        self.saved = saved
        _selectedDivision = State(initialValue: initialDivision)
    }

    private var results: [ZhuangziChapter] {
        ZhuangziChineseReviewCatalog.filter(
            chapters,
            searchText: searchText,
            division: selectedDivision
        )
    }

    var body: some View {
        ZStack {
            ZhuangziTheme.background.ignoresSafeArea()
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    Text("三十三篇")
                        .font(.system(size: 34, weight: .medium, design: .serif))
                        .foregroundStyle(ZhuangziTheme.parchment)
                    Text("按内篇、外篇和杂篇阅读，也可以搜索主题或解读内容。")
                        .foregroundStyle(ZhuangziTheme.muted)

                    divisionPicker

                    LazyVStack(spacing: 11) {
                        ForEach(results) { chapter in
                            NavigationLink {
                                ChapterReaderView(chapter: chapter, chapters: chapters, saved: saved)
                            } label: {
                                ChapterRow(chapter: chapter, isSaved: saved.contains(chapter))
                            }
                            .buttonStyle(.plain)
                        }
                    }
                }
                .padding(22)
            }
        }
        .searchable(text: $searchText, prompt: "篇名、主题或内容")
    }

    private var divisionPicker: some View {
        Picker("分部", selection: $selectedDivision) {
            Text("全部").tag(nil as ZhuangziDivision?)
            ForEach(ZhuangziDivision.allCases, id: \.self) { division in
                Text(division.chineseTitle).tag(division as ZhuangziDivision?)
            }
        }
        .pickerStyle(.segmented)
    }
}

private struct ChapterRow: View {
    let chapter: ZhuangziChapter
    let isSaved: Bool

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
                    Text(chapter.title)
                        .font(.headline)
                        .foregroundStyle(ZhuangziTheme.parchment)
                    if isSaved {
                        Image(systemName: "bookmark.fill")
                            .font(.caption)
                            .foregroundStyle(ZhuangziTheme.ember)
                    }
                }
                Text("\(chapter.division.chineseTitle) · 约 \(chapter.estimatedMinutes) 分钟")
                    .font(.caption)
                    .foregroundStyle(ZhuangziTheme.muted)
            }
            Spacer()
            Image(systemName: "chevron.right")
                .foregroundStyle(ZhuangziTheme.muted)
        }
        .padding(15)
        .background(ZhuangziTheme.raisedInk, in: RoundedRectangle(cornerRadius: 17))
    }
}

private struct SavedView: View {
    let chapters: [ZhuangziChapter]
    @Bindable var saved: ZhuangziSavedStore

    private var savedChapters: [ZhuangziChapter] {
        saved.savedChapters(in: chapters)
    }

    var body: some View {
        ZStack {
            ZhuangziTheme.background.ignoresSafeArea()
            if savedChapters.isEmpty {
                ContentUnavailableView(
                    "还没有书签",
                    systemImage: "bookmark",
                    description: Text("在任意篇章右上角添加书签，之后可以从这里继续阅读。")
                )
                .foregroundStyle(ZhuangziTheme.parchment)
            } else {
                ScrollView {
                    LazyVStack(spacing: 11) {
                        ForEach(savedChapters) { chapter in
                            NavigationLink {
                                ChapterReaderView(chapter: chapter, chapters: chapters, saved: saved)
                            } label: {
                                ChapterRow(chapter: chapter, isSaved: true)
                            }
                            .buttonStyle(.plain)
                        }
                    }
                    .padding(22)
                }
            }
        }
        .navigationTitle("书签")
    }
}
