// swiftlint:disable force_try function_body_length
import Testing
@testable import ProductContracts

@Suite("Reading position recovery")
struct ReadingPositionResolverTests {
    @Test("Recovery prefers semantic anchor, then quote hash, then section start")
    func fallbackOrder() {
        let fixture = PositionFixture.make()
        let resolver = ReadingPositionResolver()

        let byAnchor = resolver.resolve(fixture.position, in: fixture.anchorMovedUnit)
        #expect(byAnchor?.blockID == fixture.anchorMovedBlockID)

        let byQuote = resolver.resolve(fixture.position, in: fixture.quoteOnlyUnit)
        #expect(byQuote?.blockID == fixture.quoteMatchedBlockID)

        let bySection = resolver.resolve(fixture.position, in: fixture.sectionOnlyUnit)
        #expect(bySection?.blockID == fixture.sectionStartBlockID)
    }
}

private struct PositionFixture {
    let position: ReadingPosition
    let anchorMovedUnit: ReadingUnit
    let quoteOnlyUnit: ReadingUnit
    let sectionOnlyUnit: ReadingUnit
    let anchorMovedBlockID: BlockID
    let quoteMatchedBlockID: BlockID
    let sectionStartBlockID: BlockID

    static func make() -> PositionFixture {
        let productID = try! ProductID(validating: "zhuangzi")
        let unitID = try! UnitID(validating: "zhuangzi.chapter.01")
        let divisionID = try! DivisionID(validating: "zhuangzi.division.inner")
        let sectionID = try! SectionID(validating: "zhuangzi.chapter.01.section.butterfly")
        let anchor = try! SemanticAnchorID(validating: "zhuangzi.anchor.butterfly.01")
        let oldBlockID = try! BlockID(validating: "zhuangzi.old.block")
        let anchorMovedBlockID = try! BlockID(validating: "zhuangzi.new.anchor.block")
        let quoteMatchedBlockID = try! BlockID(validating: "zhuangzi.new.quote.block")
        let sectionStartBlockID = try! BlockID(validating: "zhuangzi.new.section.block")
        let position = ReadingPosition(
            productID: productID,
            unitID: unitID,
            sectionID: sectionID,
            blockID: oldBlockID,
            semanticAnchorID: anchor,
            tokenOrCharacterOffset: 12,
            quoteHash: "quote-hash",
            contentRevision: "v1"
        )

        func unit(block: ContentBlock) -> ReadingUnit {
            ReadingUnit(
                id: unitID,
                divisionID: divisionID,
                ordinal: 1,
                title: "Free and Easy Wandering",
                synopsis: "",
                estimatedDurationSeconds: 600,
                sections: [ReadingSection(id: sectionID, ordinal: 1, title: "Butterfly", blocks: [block])]
            )
        }

        return PositionFixture(
            position: position,
            anchorMovedUnit: unit(block: ContentBlock(
                id: anchorMovedBlockID,
                ordinal: 1,
                kind: .translation,
                text: "Rewritten English",
                semanticAnchorID: anchor,
                quoteHash: "different"
            )),
            quoteOnlyUnit: unit(block: ContentBlock(
                id: quoteMatchedBlockID,
                ordinal: 1,
                kind: .translation,
                text: "Rewritten English",
                semanticAnchorID: try! SemanticAnchorID(validating: "zhuangzi.anchor.changed"),
                quoteHash: "quote-hash"
            )),
            sectionOnlyUnit: unit(block: ContentBlock(
                id: sectionStartBlockID,
                ordinal: 1,
                kind: .translation,
                text: "Rewritten English",
                semanticAnchorID: try! SemanticAnchorID(validating: "zhuangzi.anchor.changed"),
                quoteHash: "different"
            )),
            anchorMovedBlockID: anchorMovedBlockID,
            quoteMatchedBlockID: quoteMatchedBlockID,
            sectionStartBlockID: sectionStartBlockID
        )
    }
}

// swiftlint:enable force_try function_body_length
