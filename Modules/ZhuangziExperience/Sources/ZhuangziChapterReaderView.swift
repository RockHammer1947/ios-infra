import SwiftUI

private enum ChineseReaderSection: String, CaseIterable, Identifiable {
    case overview = "导读"
    case original = "原文"
    case insight = "解读"

    var id: String { rawValue }
}

struct ChapterReaderView: View {
    private let initialChapter: ZhuangziChapter
    let chapters: [ZhuangziChapter]
    @Bindable var saved: ZhuangziSavedStore
    @AppStorage("zhuangzi.review.textSize") private var textSize = ZhuangziReadingTextSize.standard.rawValue
    @State private var section = ChineseReaderSection.overview
    @State private var chapterID: String

    init(chapter: ZhuangziChapter, chapters: [ZhuangziChapter], saved: ZhuangziSavedStore) {
        initialChapter = chapter
        self.chapters = chapters
        self.saved = saved
        _chapterID = State(initialValue: chapter.id)
    }

    private var chapter: ZhuangziChapter {
        chapters.first { $0.id == chapterID } ?? initialChapter
    }

    private var chapterIndex: Int? {
        chapters.firstIndex { $0.id == chapter.id }
    }

    private var readingSize: CGFloat {
        ZhuangziReadingTextSize(rawValue: textSize)?.pointSize ?? ZhuangziReadingTextSize.standard.pointSize
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 22) {
                header

                Picker("阅读内容", selection: $section) {
                    ForEach(ChineseReaderSection.allCases) { section in
                        Text(section.rawValue).tag(section)
                    }
                }
                .pickerStyle(.segmented)

                content
                chapterNavigation
            }
            .padding(22)
        }
        .id(chapter.id)
        .background(ZhuangziTheme.background.ignoresSafeArea())
        .navigationTitle("第 \(chapter.number) 篇")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) {
                Button {
                    saved.toggle(chapter)
                } label: {
                    Image(systemName: saved.contains(chapter) ? "bookmark.fill" : "bookmark")
                }
                .accessibilityLabel(saved.contains(chapter) ? "取消书签" : "添加书签")
            }
        }
    }

    private var header: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(chapter.division.chineseTitle)
                .font(.caption.weight(.semibold))
                .tracking(3)
                .foregroundStyle(ZhuangziTheme.jade)
            Text(chapter.title)
                .font(.system(size: 40, weight: .medium, design: .serif))
                .foregroundStyle(ZhuangziTheme.parchment)
            Text("原文 \(chapter.originalText.count) 字 · 约 \(chapter.estimatedMinutes) 分钟")
                .font(.footnote)
                .foregroundStyle(ZhuangziTheme.muted)
        }
    }

    @ViewBuilder private var content: some View {
        switch section {
        case .overview:
            editorialCard(title: "篇章导读", text: chapter.overview, symbol: "map")
            themeCloud
        case .original:
            VStack(alignment: .leading, spacing: 18) {
                ForEach(Array(chapter.originalParagraphs.enumerated()), id: \.offset) { _, paragraph in
                    Text(paragraph)
                        .font(.system(size: readingSize, design: .serif))
                        .lineSpacing(8)
                        .foregroundStyle(ZhuangziTheme.parchment.opacity(0.94))
                        .textSelection(.enabled)
                }

                Divider().overlay(ZhuangziTheme.muted.opacity(0.3))
                Link(destination: chapter.sourceURL) {
                    Label("原文来源：维基文库公版《庄子》", systemImage: "link")
                        .font(.footnote)
                }
                .foregroundStyle(ZhuangziTheme.jade)
            }
        case .insight:
            editorialCard(title: "本篇解读", text: chapter.insight, symbol: "text.bubble")
            Text("这是中文母稿的首轮编辑稿，用于核对观点、语气和篇章范围，不是受版权保护的现代译文摘录。")
                .font(.footnote)
                .foregroundStyle(ZhuangziTheme.muted)
        }
    }

    private var themeCloud: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("主题")
                .font(.headline)
                .foregroundStyle(ZhuangziTheme.parchment)
            HStack(spacing: 8) {
                ForEach(chapter.themes, id: \.self) { theme in
                    Text(theme)
                        .font(.caption.weight(.semibold))
                        .foregroundStyle(ZhuangziTheme.ink)
                        .padding(.horizontal, 12)
                        .padding(.vertical, 7)
                        .background(ZhuangziTheme.jade, in: Capsule())
                }
            }
        }
    }

    private func editorialCard(title: String, text: String, symbol: String) -> some View {
        VStack(alignment: .leading, spacing: 13) {
            Label(title, systemImage: symbol)
                .font(.headline)
                .foregroundStyle(ZhuangziTheme.ember)
            Text(text)
                .font(.system(size: readingSize))
                .lineSpacing(7)
                .foregroundStyle(ZhuangziTheme.parchment.opacity(0.92))
                .textSelection(.enabled)
        }
        .padding(19)
        .background(ZhuangziTheme.raisedInk, in: RoundedRectangle(cornerRadius: 19))
    }

    private var chapterNavigation: some View {
        HStack(spacing: 12) {
            if let chapterIndex, chapterIndex > chapters.startIndex {
                Button {
                    showChapter(at: chapters.index(before: chapterIndex))
                } label: {
                    Label("上一篇", systemImage: "chevron.left")
                        .frame(maxWidth: .infinity)
                }
                .buttonStyle(.bordered)
            }
            if let chapterIndex, chapterIndex < chapters.index(before: chapters.endIndex) {
                Button {
                    showChapter(at: chapters.index(after: chapterIndex))
                } label: {
                    Label("下一篇", systemImage: "chevron.right")
                        .frame(maxWidth: .infinity)
                }
                .buttonStyle(.borderedProminent)
                .tint(ZhuangziTheme.jade)
                .foregroundStyle(ZhuangziTheme.ink)
            }
        }
        .padding(.top, 8)
    }

    private func showChapter(at index: Int) {
        section = .overview
        chapterID = chapters[index].id
    }
}
