import Foundation

public enum ReadingModeID: String, Codable, CaseIterable, Hashable, Sendable {
    case story
    case fullText
    case insight
    case narration
}

public struct AccessRange: Codable, Hashable, Sendable {
    public let unitID: UnitID
    public let sectionID: SectionID
    public let startBlockID: BlockID?
    public let endBlockID: BlockID?

    public init(
        unitID: UnitID,
        sectionID: SectionID,
        startBlockID: BlockID? = nil,
        endBlockID: BlockID? = nil
    ) {
        self.unitID = unitID
        self.sectionID = sectionID
        self.startBlockID = startBlockID
        self.endBlockID = endBlockID
    }
}

public struct AccessGrant: Codable, Hashable, Sendable, Identifiable {
    public let id: AccessGrantID
    public let productID: ProductID
    public let ranges: [AccessRange]
    public let allowedBlockKinds: Set<ContentBlockKind>
    public let allowedModes: Set<ReadingModeID>

    public init(
        id: AccessGrantID,
        productID: ProductID,
        ranges: [AccessRange],
        allowedBlockKinds: Set<ContentBlockKind>,
        allowedModes: Set<ReadingModeID>
    ) {
        self.id = id
        self.productID = productID
        self.ranges = ranges
        self.allowedBlockKinds = allowedBlockKinds
        self.allowedModes = allowedModes
    }
}

public enum EntitlementSnapshot: Equatable, Sendable {
    case unknown
    case known(Set<EntitlementID>)
}

public struct AccessContext: Equatable, Sendable {
    public let productID: ProductID
    public let entitlement: EntitlementSnapshot
    public let activeGrantIDs: Set<AccessGrantID>

    public init(
        productID: ProductID,
        entitlement: EntitlementSnapshot,
        activeGrantIDs: Set<AccessGrantID> = []
    ) {
        self.productID = productID
        self.entitlement = entitlement
        self.activeGrantIDs = activeGrantIDs
    }
}

public struct AccessAuthorizer: Sendable {
    public let productID: ProductID
    public let fullEntitlementID: EntitlementID
    private let grantsByID: [AccessGrantID: AccessGrant]

    public init(
        productID: ProductID,
        fullEntitlementID: EntitlementID,
        grants: [AccessGrant]
    ) {
        self.productID = productID
        self.fullEntitlementID = fullEntitlementID
        grantsByID = Dictionary(uniqueKeysWithValues: grants.map { ($0.id, $0) })
    }

    public func canAccess(
        blockID: BlockID,
        in unit: ReadingUnit,
        mode: ReadingModeID,
        context: AccessContext
    ) -> Bool {
        guard context.productID == productID else { return false }
        guard case let .known(entitlements) = context.entitlement else { return false }
        if entitlements.contains(fullEntitlementID) { return true }

        guard let (section, block) = locate(blockID: blockID, in: unit) else { return false }
        return context.activeGrantIDs.contains { grantID in
            guard let grant = grantsByID[grantID],
                  grant.productID == productID,
                  grant.allowedModes.contains(mode),
                  grant.allowedBlockKinds.contains(block.kind)
            else { return false }
            return grant.ranges.contains { range in
                rangeContains(range, unit: unit, section: section, block: block)
            }
        }
    }

    public func accessState(for unit: ReadingUnit, context: AccessContext) -> UnitAccessState {
        guard context.productID == productID else { return .unknown }
        guard case let .known(entitlements) = context.entitlement else { return .unknown }
        if entitlements.contains(fullEntitlementID) { return .unlocked }
        let blocks = unit.sections.flatMap(\.blocks)
        guard !blocks.isEmpty else { return .locked }
        let accessible = blocks.filter { block in
            canAccess(blockID: block.id, in: unit, mode: mode(for: block.kind), context: context)
        }.count
        if accessible == blocks.count { return .unlocked }
        if accessible > 0 { return .partiallyUnlocked }
        return .locked
    }

    private func locate(blockID: BlockID, in unit: ReadingUnit) -> (ReadingSection, ContentBlock)? {
        for section in unit.sections {
            if let block = section.blocks.first(where: { $0.id == blockID }) {
                return (section, block)
            }
        }
        return nil
    }

    private func rangeContains(
        _ range: AccessRange,
        unit: ReadingUnit,
        section: ReadingSection,
        block: ContentBlock
    ) -> Bool {
        guard range.unitID == unit.id, range.sectionID == section.id else { return false }
        switch (range.startBlockID, range.endBlockID) {
        case (nil, nil):
            return true
        case let (startID?, endID?):
            guard let start = section.blocks.first(where: { $0.id == startID }),
                  let end = section.blocks.first(where: { $0.id == endID })
            else { return false }
            return block.ordinal >= start.ordinal && block.ordinal <= end.ordinal
        default:
            return false
        }
    }

    private func mode(for kind: ContentBlockKind) -> ReadingModeID {
        switch kind {
        case .insight, .reflectionPrompt:
            .insight
        case .original:
            .fullText
        default:
            .story
        }
    }
}
