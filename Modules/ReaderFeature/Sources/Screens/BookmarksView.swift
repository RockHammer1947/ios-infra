import DaodejingContent
import DesignSystem
import Library
import SwiftData
import SwiftUI

/// 书签 — chapters set aside by pulling down at the top of the reader.
struct BookmarksView: View {
    let repository: any ContentRepository

    @Environment(\.modelContext) private var modelContext
    @Environment(\.appLanguage) private var lang
    @Query(sort: \Mark.createdAt, order: .reverse) private var marks: [Mark]

    private var bookmarks: [Mark] { marks.filter { $0.kind == .bookmark } }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Text(lang.pick("书签", "Bookmarks"))
                .font(DSFont.serif(26, weight: .semibold))
                .foregroundStyle(DSColor.textPrimary)
                .padding(.top, 10)

            if bookmarks.isEmpty {
                emptyState
            } else {
                list
            }
        }
        .padding(.horizontal, DSMetrics.screenPadding)
    }

    private var list: some View {
        ScrollView {
            LazyVStack(spacing: 12) {
                ForEach(bookmarks) { bookmark in
                    NavigationLink(value: bookmark.chapterNumber) {
                        BookmarkCard(
                            chapter: bookmark.chapterNumber,
                            title: repository.chapter(bookmark.chapterNumber)?.title ?? "",
                            lang: lang
                        )
                    }
                    .buttonStyle(.plain)
                    .contextMenu {
                        Button(role: .destructive) {
                            LibraryStore(modelContext).removeBookmark(bookmark.chapterNumber)
                        } label: {
                            Label(lang.pick("移除书签", "Remove bookmark"), systemImage: "bookmark.slash")
                        }
                    }
                }
            }
            .padding(.top, 18)
            .padding(.bottom, 96)
        }
    }

    private var emptyState: some View {
        VStack {
            Spacer()
            VStack(spacing: 10) {
                Image(systemName: "bookmark")
                    .font(.system(size: 30))
                    .foregroundStyle(DSColor.textFaint)
                Text(lang.pick("还没有书签", "No bookmarks yet"))
                    .font(DSFont.sans(14))
                    .foregroundStyle(DSColor.textTertiary)
                Text(lang.pick(
                    "在任意章节顶部下拉即可添加书签",
                    "Pull down at the top of any chapter to add one"
                ))
                .font(DSFont.sans(12))
                .foregroundStyle(DSColor.textFaint)
            }
            .frame(maxWidth: .infinity)
            Spacer()
            Spacer()
        }
    }
}

private struct BookmarkCard: View {
    let chapter: Int
    let title: String
    let lang: ContentLanguage

    private var chapterLine: String {
        lang.pick("第\(ChineseNumber.of(chapter))章", lang.ui("Chapter %d", chapter))
    }

    var body: some View {
        HStack(spacing: 13) {
            Image(systemName: "bookmark.fill")
                .font(.system(size: 15))
                .foregroundStyle(DSColor.accent)
            VStack(alignment: .leading, spacing: 5) {
                Text(chapterLine)
                    .font(DSFont.sans(11.5))
                    .foregroundStyle(DSColor.textTertiary)
                Text(title)
                    .font(DSFont.serif(16))
                    .foregroundStyle(DSColor.textBody)
            }
            Spacer()
            Image(systemName: "chevron.right")
                .font(.system(size: 11))
                .foregroundStyle(DSColor.textFaint)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(15)
        .background(RoundedRectangle(cornerRadius: DSMetrics.radiusCard).fill(DSColor.card))
        .overlay(RoundedRectangle(cornerRadius: DSMetrics.radiusCard).strokeBorder(DSColor.border, lineWidth: 1))
    }
}
