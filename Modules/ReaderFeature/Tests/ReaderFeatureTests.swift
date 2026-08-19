import Testing
@testable import ReaderFeature

@Suite("ReaderFeature")
struct ReaderFeatureTests {
    @Test("Tabs cover the four destinations in order")
    func tabs() {
        #expect(ReaderTab.allCases.count == 4)
        #expect(ReaderTab.allCases.map { $0.label(.zh) } == ["今日", "经文", "书签", "我的"])
        #expect(ReaderTab.allCases.map { $0.label(.en) } == ["Today", "Text", "Bookmarks", "Me"])
    }

    @Test("Each tab has a symbol")
    func symbols() {
        for tab in ReaderTab.allCases {
            #expect(!tab.symbol.isEmpty)
        }
    }
}
