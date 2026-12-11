import Audio
import DaodejingContent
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

    @Test("Today uses the same English Text narration as the chapter reader")
    func englishTodayNarration() {
        let chapter = Chapter(
            number: 1,
            title: "The Nameless Source",
            original: ["The Tao that can be trodden is not the enduring Tao."],
            vernacular: ["Any account of the Way is not the permanent Way."]
        )

        let narration = TodayNarration.resolve(chapter: chapter, language: .en)

        #expect(narration.mode == .original)
        #expect(narration.lines == chapter.original)
    }

    @Test("Today keeps the Chinese plain-language narration")
    func chineseTodayNarration() {
        let chapter = Chapter(
            number: 1,
            title: "众妙之门",
            original: ["道可道，非常道。"],
            vernacular: ["可以说出来的道，就不是恒常不变的道。"]
        )

        let narration = TodayNarration.resolve(chapter: chapter, language: .zh)

        #expect(narration.mode == .vernacular)
        #expect(narration.lines == chapter.vernacular)
    }
}
