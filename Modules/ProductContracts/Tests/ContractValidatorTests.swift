// swiftlint:disable force_try
import Testing
@testable import ProductContracts

@Suite("Content contract validation")
struct ContractValidatorTests {
    @Test("A range cannot point at a missing block")
    func missingBlockIsReported() {
        let fixture = ContractFixture.make()
        let missing = try! BlockID(validating: "zhuangzi.missing.block")
        let invalidGrant = AccessGrant(
            id: fixture.grant.id,
            productID: fixture.grant.productID,
            ranges: [AccessRange(
                unitID: fixture.unit.id,
                sectionID: fixture.unit.sections[0].id,
                startBlockID: missing,
                endBlockID: missing
            )],
            allowedBlockKinds: [.translation],
            allowedModes: [.story]
        )

        let violations = ContentContractValidator.validate(
            work: fixture.work,
            divisions: [fixture.division],
            units: [fixture.unit],
            grants: [invalidGrant]
        )

        #expect(violations.contains(.unknownBlock(missing)))
    }

    @Test("A valid product has no contract violations")
    func validFixture() {
        let fixture = ContractFixture.make()
        #expect(ContentContractValidator.validate(
            work: fixture.work,
            divisions: [fixture.division],
            units: [fixture.unit],
            grants: [fixture.grant]
        ).isEmpty)
    }
}

private struct ContractFixture {
    let work: WorkDescriptor
    let division: Division
    let unit: ReadingUnit
    let grant: AccessGrant

    static func make() -> ContractFixture {
        let productID = try! ProductID(validating: "zhuangzi")
        let workID = try! WorkID(validating: "zhuangzi")
        let divisionID = try! DivisionID(validating: "zhuangzi.division.inner")
        let unitID = try! UnitID(validating: "zhuangzi.chapter.01")
        let sectionID = try! SectionID(validating: "zhuangzi.chapter.01.section.butterfly")
        let blockID = try! BlockID(validating: "zhuangzi.chapter.01.section.butterfly.block.english")
        let work = WorkDescriptor(
            productID: productID,
            id: workID,
            title: "Zhuangzi",
            defaultLocale: "en-US",
            contentRevision: "development-1"
        )
        let division = Division(id: divisionID, workID: workID, ordinal: 1, title: "Inner Chapters")
        let unit = ReadingUnit(
            id: unitID,
            divisionID: divisionID,
            ordinal: 1,
            title: "Free and Easy Wandering",
            synopsis: "Development fixture",
            estimatedDurationSeconds: 600,
            sections: [ReadingSection(
                id: sectionID,
                ordinal: 1,
                title: "The Butterfly Dream",
                blocks: [ContentBlock(
                    id: blockID,
                    ordinal: 1,
                    kind: .translation,
                    text: "Once Zhuang Zhou dreamed he was a butterfly.",
                    semanticAnchorID: try! SemanticAnchorID(validating: "zhuangzi.anchor.butterfly.01")
                )]
            )]
        )
        let grant = AccessGrant(
            id: try! AccessGrantID(validating: "zhuangzi.free.butterfly-dream"),
            productID: productID,
            ranges: [AccessRange(unitID: unitID, sectionID: sectionID)],
            allowedBlockKinds: [.translation],
            allowedModes: [.story, .narration]
        )
        return ContractFixture(work: work, division: division, unit: unit, grant: grant)
    }
}

// swiftlint:enable force_try
