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
}
