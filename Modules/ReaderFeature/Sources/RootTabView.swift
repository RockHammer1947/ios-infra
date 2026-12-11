import DaodejingContent
import DesignSystem
import SwiftUI

/// The four primary destinations from the design: 今日 · 经文 · 书签 · 我的.
enum ReaderTab: String, CaseIterable, Identifiable {
    case today, contents, bookmarks, profile

    var id: String { rawValue }

    func label(_ lang: ContentLanguage) -> String {
        switch self {
        case .today: lang.pick("今日", "Today")
        case .contents: lang.pick("经文", "Text")
        case .bookmarks: lang.pick("书签", "Bookmarks")
        case .profile: lang.pick("我的", "Me")
        }
    }

    var symbol: String {
        switch self {
        case .today: "circle.dashed"
        case .contents: "book"
        case .bookmarks: "bookmark"
        case .profile: "person"
        }
    }
}

struct RootTabView: View {
    let repository: any ContentRepository
    @Environment(\.appLanguage) private var lang
    @State private var tab: ReaderTab = .today
    @State private var path: [Int] = []

    var body: some View {
        NavigationStack(path: $path) {
            ZStack(alignment: .bottom) {
                DSColor.background.ignoresSafeArea()

                Group {
                    switch tab {
                    case .today: TodayView(repository: repository)
                    case .contents: ContentsView(repository: repository)
                    case .bookmarks: BookmarksView(repository: repository)
                    case .profile: ProfileView(repository: repository)
                    }
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)

                tabBar
            }
            .dsHideNavigationChrome()
            .navigationDestination(for: Int.self) { number in
                ReaderView(repository: repository, startNumber: number)
            }
        }
        .accessibilityIdentifier("reader-root")
    }

    private var tabBar: some View {
        HStack {
            ForEach(ReaderTab.allCases) { item in
                let isOn = item == tab
                Button {
                    withAnimation(.easeOut(duration: 0.2)) { tab = item }
                } label: {
                    VStack(spacing: 4) {
                        Image(systemName: item.symbol)
                            .font(.system(size: 20, weight: .regular))
                            .accessibilityHidden(true)
                        Text(item.label(lang))
                            .font(DSFont.sans(9.5, weight: .regular))
                            .tracking(1)
                    }
                    .foregroundStyle(isOn ? DSColor.accent : DSColor.textFaint)
                    .frame(maxWidth: .infinity, minHeight: 44)
                    .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .accessibilityLabel(item.label(lang))
                .accessibilityAddTraits(isOn ? .isSelected : [])
                .accessibilityIdentifier("reader-tab-\(item.rawValue)")
            }
        }
        .padding(.top, 10)
        .padding(.horizontal, 14)
        .padding(.bottom, 6)
        .background(.ultraThinMaterial)
        .overlay(alignment: .top) { Rectangle().fill(DSColor.separator).frame(height: 1) }
    }
}
