// swiftlint:disable force_try function_body_length
import ProductContracts
import Testing
@testable import ClassicContentCore

@Suite("Authorized content repository")
struct ClassicContentRepositoryTests {
    @Test("Directory summaries never contain protected content")
    func summariesAreMetadataOnly() {
        let fixture = Fixture.make()
        let summaries = fixture.repository.unitSummaries(in: nil, access: fixture.freeContext)

        #expect(summaries.count == 1)
        #expect(summaries[0].accessState == .partiallyUnlocked)
        #expect(summaries[0].synopsis == "A discoverable, non-sensitive outline.")
    }

    @Test("Free access returns only the explicitly authorized block")
    func unitIsFiltered() {
        let fixture = Fixture.make()
        let authorized = fixture.repository.unit(id: fixture.unit.id, access: fixture.freeContext)

        #expect(authorized?.sections.flatMap(\.blocks).map(\.id) == [fixture.freeBlockID])
    }

    @Test("Locked body text never enters full-text search")
    func searchCannotLeakLockedBody() {
        let fixture = Fixture.make()

        #expect(fixture.repository.search(
            SearchQuery(text: "secret paid phrase"),
            access: fixture.freeContext
        ).isEmpty)
        #expect(fixture.repository.search(
            SearchQuery(text: "butterfly"),
            access: fixture.freeContext
        ).count == 1)
    }

    @Test("Unknown entitlement returns no body content")
    func unknownFailsClosed() {
        let fixture = Fixture.make()
        let context = AccessContext(productID: fixture.productID, entitlement: .unknown)

        #expect(fixture.repository.unit(id: fixture.unit.id, access: context) == nil)
        #expect(fixture.repository.search(SearchQuery(text: "butterfly"), access: context).isEmpty)
    }
}

private struct Fixture {
    let productID: ProductID
    let unit: ReadingUnit
    let freeBlockID: BlockID
    let freeContext: AccessContext
    let repository: InMemoryClassicContentRepository

    static func make() -> Fixture {
        let productID = try! ProductID(validating: "zhuangzi")
        let workID = try! WorkID(validating: "zhuangzi")
        let divisionID = try! DivisionID(validating: "zhuangzi.division.inner")
        let unitID = try! UnitID(validating: "zhuangzi.chapter.02")
        let sectionID = try! SectionID(validating: "zhuangzi.chapter.02.section.butterfly-dream")
        let paidSectionID = try! SectionID(validating: "zhuangzi.chapter.02.section.paid")
        let freeBlockID = try! BlockID(validating: "zhuangzi.chapter.02.section.butterfly-dream.block.translation")
        let paidBlockID = try! BlockID(validating: "zhuangzi.chapter.02.section.paid.block.translation")
        let grantID = try! AccessGrantID(validating: "zhuangzi.free.butterfly-dream")
        let unit = ReadingUnit(
            id: unitID,
            divisionID: divisionID,
            ordinal: 2,
            title: "The Equality of Things",
            synopsis: "A discoverable, non-sensitive outline.",
            estimatedDurationSeconds: 600,
            sections: [
                ReadingSection(
                    id: sectionID,
                    ordinal: 1,
                    title: "The Butterfly Dream",
                    blocks: [ContentBlock(
                        id: freeBlockID,
                        ordinal: 1,
                        kind: .translation,
                        text: "Once Zhuang Zhou dreamed he was a butterfly.",
                        semanticAnchorID: try! SemanticAnchorID(validating: "zhuangzi.anchor.butterfly.01")
                    )]
                ),
                ReadingSection(
                    id: paidSectionID,
                    ordinal: 2,
                    title: "A Locked Passage",
                    blocks: [ContentBlock(
                        id: paidBlockID,
                        ordinal: 1,
                        kind: .translation,
                        text: "A secret paid phrase must never leak.",
                        semanticAnchorID: try! SemanticAnchorID(validating: "zhuangzi.anchor.paid.01")
                    )]
                ),
            ]
        )
        let authorizer = AccessAuthorizer(
            productID: productID,
            fullEntitlementID: try! EntitlementID(validating: "zhuangzi-full-access"),
            grants: [AccessGrant(
                id: grantID,
                productID: productID,
                ranges: [AccessRange(unitID: unitID, sectionID: sectionID)],
                allowedBlockKinds: [.translation, .insight, .original],
                allowedModes: [.story, .fullText, .insight, .narration]
            )]
        )
        return Fixture(
            productID: productID,
            unit: unit,
            freeBlockID: freeBlockID,
            freeContext: AccessContext(
                productID: productID,
                entitlement: .known([]),
                activeGrantIDs: [grantID]
            ),
            repository: InMemoryClassicContentRepository(
                work: WorkDescriptor(
                    productID: productID,
                    id: workID,
                    title: "Zhuangzi",
                    defaultLocale: "en-US",
                    contentRevision: "draft-0"
                ),
                divisions: [Division(id: divisionID, workID: workID, ordinal: 1, title: "Inner Chapters")],
                units: [unit],
                authorizer: authorizer
            )
        )
    }
}

// swiftlint:enable force_try function_body_length
