// swiftlint:disable force_try function_body_length large_tuple
import Testing
@testable import ProductContracts

@Suite("Access authorization")
struct AccessAuthorizerTests {
    private let productID = try! ProductID(validating: "zhuangzi")
    private let entitlementID = try! EntitlementID(validating: "zhuangzi-full-access")
    private let grantID = try! AccessGrantID(validating: "zhuangzi.free.butterfly-dream")
    private let unitID = try! UnitID(validating: "zhuangzi.chapter.01")
    private let sectionID = try! SectionID(validating: "zhuangzi.chapter.01.section.butterfly-dream")
    private let otherSectionID = try! SectionID(validating: "zhuangzi.chapter.01.section.afterword")

    @Test("Unknown entitlement state denies content")
    func unknownEntitlementDenies() {
        let fixture = makeFixture()
        let context = AccessContext(productID: productID, entitlement: .unknown)

        #expect(!fixture.authorizer.canAccess(
            blockID: fixture.translationID,
            in: fixture.unit,
            mode: .story,
            context: context
        ))
    }

    @Test("Full entitlement unlocks every block")
    func fullEntitlementUnlocks() {
        let fixture = makeFixture()
        let context = AccessContext(
            productID: productID,
            entitlement: .known([entitlementID])
        )

        #expect(fixture.authorizer.canAccess(
            blockID: fixture.lockedInsightID,
            in: fixture.unit,
            mode: .insight,
            context: context
        ))
    }

    @Test("A free grant exposes only its declared block range and mode")
    func grantIsRangeBounded() {
        let fixture = makeFixture()
        let context = AccessContext(
            productID: productID,
            entitlement: .known([]),
            activeGrantIDs: [grantID]
        )

        #expect(fixture.authorizer.canAccess(
            blockID: fixture.translationID,
            in: fixture.unit,
            mode: .story,
            context: context
        ))
        #expect(!fixture.authorizer.canAccess(
            blockID: fixture.originalID,
            in: fixture.unit,
            mode: .fullText,
            context: context
        ))
        #expect(!fixture.authorizer.canAccess(
            blockID: fixture.lockedInsightID,
            in: fixture.unit,
            mode: .insight,
            context: context
        ))
    }

    @Test("A grant from another product never authorizes content")
    func crossProductDenied() {
        let fixture = makeFixture()
        let context = AccessContext(
            productID: try! ProductID(validating: "changdao"),
            entitlement: .known([]),
            activeGrantIDs: [grantID]
        )

        #expect(!fixture.authorizer.canAccess(
            blockID: fixture.translationID,
            in: fixture.unit,
            mode: .story,
            context: context
        ))
    }

    private func makeFixture() -> (
        unit: ReadingUnit,
        authorizer: AccessAuthorizer,
        translationID: BlockID,
        originalID: BlockID,
        lockedInsightID: BlockID
    ) {
        let translationID = try! BlockID(validating: "zhuangzi.chapter.01.section.butterfly-dream.block.english")
        let originalID = try! BlockID(validating: "zhuangzi.chapter.01.section.butterfly-dream.block.original")
        let lockedInsightID = try! BlockID(validating: "zhuangzi.chapter.01.section.afterword.block.insight")
        let unit = ReadingUnit(
            id: unitID,
            divisionID: try! DivisionID(validating: "zhuangzi.division.inner"),
            ordinal: 1,
            title: "Free and Easy Wandering",
            synopsis: "Development fixture",
            estimatedDurationSeconds: 600,
            sections: [
                ReadingSection(
                    id: sectionID,
                    ordinal: 1,
                    title: "The Butterfly Dream",
                    blocks: [
                        ContentBlock(
                            id: translationID,
                            ordinal: 1,
                            kind: .translation,
                            text: "Once Zhuang Zhou dreamed he was a butterfly.",
                            semanticAnchorID: try! SemanticAnchorID(validating: "zhuangzi.anchor.butterfly.01")
                        ),
                        ContentBlock(
                            id: originalID,
                            ordinal: 2,
                            kind: .original,
                            text: "昔者庄周梦为胡蝶。",
                            semanticAnchorID: try! SemanticAnchorID(validating: "zhuangzi.anchor.butterfly.01")
                        ),
                    ]
                ),
                ReadingSection(
                    id: otherSectionID,
                    ordinal: 2,
                    title: "Afterword",
                    blocks: [
                        ContentBlock(
                            id: lockedInsightID,
                            ordinal: 1,
                            kind: .insight,
                            text: "A locked editorial insight.",
                            semanticAnchorID: try! SemanticAnchorID(validating: "zhuangzi.anchor.afterword.01")
                        ),
                    ]
                ),
            ]
        )
        let grant = AccessGrant(
            id: grantID,
            productID: productID,
            ranges: [AccessRange(
                unitID: unitID,
                sectionID: sectionID,
                startBlockID: translationID,
                endBlockID: translationID
            )],
            allowedBlockKinds: [.translation],
            allowedModes: [.story, .narration]
        )
        return (
            unit,
            AccessAuthorizer(
                productID: productID,
                fullEntitlementID: entitlementID,
                grants: [grant]
            ),
            translationID,
            originalID,
            lockedInsightID
        )
    }
}

// swiftlint:enable force_try function_body_length large_tuple
