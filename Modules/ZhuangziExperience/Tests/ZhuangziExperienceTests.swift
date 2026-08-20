import Testing
@testable import ZhuangziExperience

@Suite("Zhuangzi experience contracts")
struct ZhuangziExperienceTests {
    @Test("Original Text starts collapsed")
    func originalTextIsCollapsed() {
        var disclosure = OriginalTextDisclosure()
        #expect(!disclosure.isExpanded)
        disclosure.toggle()
        #expect(disclosure.isExpanded)
    }

    @Test("Parable Atlas searches aliases and composes filters")
    func atlasFiltering() {
        let catalog = ZhuangziDevelopmentCatalog.featured

        #expect(ParableAtlas.filter(catalog, using: ParableAtlasQuery(text: "Butcher Ding")).map(\.title) == ["Cook Ding"])
        #expect(ParableAtlas.filter(
            catalog,
            using: ParableAtlasQuery(theme: "Perspective", person: "Huizi", division: .outer)
        ).map(\.title) == ["The Happy Fish"])
    }

    @Test("All five development entries represent the approved free grants")
    func fiveFreeEntries() {
        let allAreFree = ZhuangziDevelopmentCatalog.featured.allSatisfy(\.isFree)
        #expect(ZhuangziDevelopmentCatalog.featured.count == 5)
        #expect(allAreFree)
    }

    @Test("Unlock remains available regardless of free-story progress")
    func unlockAvailability() {
        #expect(ZhuangziPurchasePolicy.canStartPurchase(
            isUnlocked: false,
            isLoading: false,
            isPurchasing: false
        ))
        #expect(!ZhuangziPurchasePolicy.canStartPurchase(
            isUnlocked: true,
            isLoading: false,
            isPurchasing: false
        ))
    }

    @Test("Chinese review master contains all 33 complete chapters")
    func chineseReviewCatalogIsComplete() throws {
        let chapters = try ZhuangziChineseReviewCatalog.load()

        #expect(chapters.count == 33)
        #expect(chapters.map(\.number) == Array(1 ... 33))
        #expect(Set(chapters.map(\.id)).count == 33)
        #expect(chapters.prefix(7).allSatisfy { $0.division == .inner })
        #expect(chapters.dropFirst(7).prefix(15).allSatisfy { $0.division == .outer })
        #expect(chapters.suffix(11).allSatisfy { $0.division == .miscellaneous })

        for chapter in chapters {
            #expect(!chapter.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            #expect(chapter.overview.count >= 40)
            #expect(chapter.insight.count >= 40)
            #expect(chapter.originalText.count >= 100)
            #expect(chapter.sourceURL.host == "zh.wikisource.org")
        }
    }

    @Test("Chinese review master preserves the canonical chapter order")
    func chineseReviewCatalogChapterOrder() throws {
        let expectedTitles = [
            "逍遥游", "齐物论", "养生主", "人间世", "德充符", "大宗师", "应帝王",
            "骈拇", "马蹄", "胠箧", "在宥", "天地", "天道", "天运", "刻意", "缮性",
            "秋水", "至乐", "达生", "山木", "田子方", "知北游", "庚桑楚", "徐无鬼",
            "则阳", "外物", "寓言", "让王", "盗跖", "说剑", "渔父", "列御寇", "天下",
        ]

        #expect(try ZhuangziChineseReviewCatalog.load().map(\.title) == expectedTitles)
    }

    @Test("Free and Easy Wandering has full editorial commentary")
    func freeAndEasyWanderingHasFormalCommentary() throws {
        let chapter = try #require(ZhuangziChineseReviewCatalog.load().first)

        #expect(chapter.insight.count >= 1_200)
        for anchor in ["有所待", "无所待", "无己", "无功", "无名", "五石之瓠", "无用"] {
            #expect(chapter.insight.contains(anchor))
        }
    }
}
