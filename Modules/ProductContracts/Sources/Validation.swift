import Foundation

public enum ContractViolation: Hashable, Sendable {
    case divisionForUnknownWork(DivisionID)
    case unitForUnknownDivision(UnitID)
    case duplicateUnit(UnitID)
    case duplicateSection(SectionID)
    case duplicateBlock(BlockID)
    case grantForWrongProduct(AccessGrantID)
    case emptyGrant(AccessGrantID)
    case unknownUnit(UnitID)
    case unknownSection(SectionID)
    case unknownBlock(BlockID)
    case partialBlockRange(AccessGrantID)
    case reversedBlockRange(AccessGrantID)
    case emptyAllowedKinds(AccessGrantID)
    case emptyAllowedModes(AccessGrantID)
}

public enum ContentContractValidator {
    public static func validate(
        work: WorkDescriptor,
        divisions: [Division],
        units: [ReadingUnit],
        grants: [AccessGrant]
    ) -> [ContractViolation] {
        var violations: [ContractViolation] = []
        validateHierarchy(work: work, divisions: divisions, units: units, into: &violations)
        appendDuplicates(units.map(\.id), as: ContractViolation.duplicateUnit, to: &violations)
        appendDuplicates(
            units.flatMap(\.sections).map(\.id),
            as: ContractViolation.duplicateSection,
            to: &violations
        )
        appendDuplicates(
            units.flatMap(\.sections).flatMap(\.blocks).map(\.id),
            as: ContractViolation.duplicateBlock,
            to: &violations
        )

        let unitsByID = Dictionary(uniqueKeysWithValues: units.map { ($0.id, $0) })
        for grant in grants {
            validateGrant(grant, productID: work.productID, unitsByID: unitsByID, into: &violations)
        }
        return violations
    }

    private static func validateHierarchy(
        work: WorkDescriptor,
        divisions: [Division],
        units: [ReadingUnit],
        into violations: inout [ContractViolation]
    ) {
        for division in divisions where division.workID != work.id {
            violations.append(.divisionForUnknownWork(division.id))
        }
        let divisionIDs = Set(divisions.map(\.id))
        for unit in units where !divisionIDs.contains(unit.divisionID) {
            violations.append(.unitForUnknownDivision(unit.id))
        }
    }

    private static func validateGrant(
        _ grant: AccessGrant,
        productID: ProductID,
        unitsByID: [UnitID: ReadingUnit],
        into violations: inout [ContractViolation]
    ) {
        if grant.productID != productID { violations.append(.grantForWrongProduct(grant.id)) }
        if grant.ranges.isEmpty { violations.append(.emptyGrant(grant.id)) }
        if grant.allowedBlockKinds.isEmpty { violations.append(.emptyAllowedKinds(grant.id)) }
        if grant.allowedModes.isEmpty { violations.append(.emptyAllowedModes(grant.id)) }
        for range in grant.ranges {
            validateRange(range, grantID: grant.id, unitsByID: unitsByID, into: &violations)
        }
    }

    private static func validateRange(
        _ range: AccessRange,
        grantID: AccessGrantID,
        unitsByID: [UnitID: ReadingUnit],
        into violations: inout [ContractViolation]
    ) {
        guard let unit = unitsByID[range.unitID] else {
            violations.append(.unknownUnit(range.unitID))
            return
        }
        guard let section = unit.sections.first(where: { $0.id == range.sectionID }) else {
            violations.append(.unknownSection(range.sectionID))
            return
        }
        switch (range.startBlockID, range.endBlockID) {
        case (nil, nil):
            return
        case let (startID?, endID?):
            let start = section.blocks.first(where: { $0.id == startID })
            let end = section.blocks.first(where: { $0.id == endID })
            if start == nil { violations.append(.unknownBlock(startID)) }
            if end == nil { violations.append(.unknownBlock(endID)) }
            if let start, let end, start.ordinal > end.ordinal {
                violations.append(.reversedBlockRange(grantID))
            }
        default:
            violations.append(.partialBlockRange(grantID))
        }
    }

    private static func appendDuplicates<ID: Hashable>(
        _ ids: [ID],
        as violation: (ID) -> ContractViolation,
        to violations: inout [ContractViolation]
    ) {
        var seen: Set<ID> = []
        var reported: Set<ID> = []
        for id in ids where !seen.insert(id).inserted && reported.insert(id).inserted {
            violations.append(violation(id))
        }
    }
}
