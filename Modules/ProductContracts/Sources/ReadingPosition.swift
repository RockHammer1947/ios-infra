import Foundation

public struct ReadingPosition: Codable, Hashable, Sendable {
    public let productID: ProductID
    public let unitID: UnitID
    public let sectionID: SectionID
    public let blockID: BlockID?
    public let semanticAnchorID: SemanticAnchorID
    public let tokenOrCharacterOffset: Int?
    public let quoteHash: String?
    public let contentRevision: String

    public init(
        productID: ProductID,
        unitID: UnitID,
        sectionID: SectionID,
        blockID: BlockID? = nil,
        semanticAnchorID: SemanticAnchorID,
        tokenOrCharacterOffset: Int? = nil,
        quoteHash: String? = nil,
        contentRevision: String
    ) {
        self.productID = productID
        self.unitID = unitID
        self.sectionID = sectionID
        self.blockID = blockID
        self.semanticAnchorID = semanticAnchorID
        self.tokenOrCharacterOffset = tokenOrCharacterOffset
        self.quoteHash = quoteHash
        self.contentRevision = contentRevision
    }
}

public struct ReadingProgress: Codable, Hashable, Sendable {
    public let productID: ProductID
    public let unitID: UnitID
    public let lastPosition: ReadingPosition?
    public let highestFraction: Double
    public let completedSectionIDs: Set<SectionID>
    public let readCount: Int
    public let listenSeconds: Int
    public let contentRevision: String

    public init(
        productID: ProductID,
        unitID: UnitID,
        lastPosition: ReadingPosition?,
        highestFraction: Double,
        completedSectionIDs: Set<SectionID>,
        readCount: Int,
        listenSeconds: Int,
        contentRevision: String
    ) {
        self.productID = productID
        self.unitID = unitID
        self.lastPosition = lastPosition
        self.highestFraction = min(1, max(0, highestFraction))
        self.completedSectionIDs = completedSectionIDs
        self.readCount = max(0, readCount)
        self.listenSeconds = max(0, listenSeconds)
        self.contentRevision = contentRevision
    }
}

public struct ReadingPositionResolver: Sendable {
    public init() {}

    public func resolve(_ position: ReadingPosition, in unit: ReadingUnit) -> ReadingPosition? {
        guard unit.id == position.unitID else { return nil }
        let orderedSections = unit.sections.sorted { $0.ordinal < $1.ordinal }

        if let match = firstBlock(
            in: orderedSections,
            preferredSectionID: position.sectionID,
            where: { $0.semanticAnchorID == position.semanticAnchorID }
        ) {
            return recovered(position, section: match.section, block: match.block, unit: unit)
        }
        if let quoteHash = position.quoteHash,
           let section = orderedSections.first(where: { $0.id == position.sectionID }),
           let block = section.blocks.sorted(by: { $0.ordinal < $1.ordinal }).first(where: { $0.quoteHash == quoteHash }) {
            return recovered(position, section: section, block: block, unit: unit)
        }
        if let section = orderedSections.first(where: { $0.id == position.sectionID }),
           let block = section.blocks.min(by: { $0.ordinal < $1.ordinal }) {
            return recovered(position, section: section, block: block, unit: unit)
        }
        guard let section = orderedSections.first,
              let block = section.blocks.min(by: { $0.ordinal < $1.ordinal })
        else { return nil }
        return recovered(position, section: section, block: block, unit: unit)
    }

    private func firstBlock(
        in sections: [ReadingSection],
        preferredSectionID: SectionID,
        where predicate: (ContentBlock) -> Bool
    ) -> (section: ReadingSection, block: ContentBlock)? {
        let prioritized = sections.sorted { lhs, rhs in
            if lhs.id == preferredSectionID { return true }
            if rhs.id == preferredSectionID { return false }
            return lhs.ordinal < rhs.ordinal
        }
        for section in prioritized {
            if let block = section.blocks.sorted(by: { $0.ordinal < $1.ordinal }).first(where: predicate) {
                return (section, block)
            }
        }
        return nil
    }

    private func recovered(
        _ old: ReadingPosition,
        section: ReadingSection,
        block: ContentBlock,
        unit: ReadingUnit
    ) -> ReadingPosition {
        ReadingPosition(
            productID: old.productID,
            unitID: unit.id,
            sectionID: section.id,
            blockID: block.id,
            semanticAnchorID: block.semanticAnchorID,
            tokenOrCharacterOffset: old.tokenOrCharacterOffset,
            quoteHash: block.quoteHash,
            contentRevision: unit.contentRevision.isEmpty ? old.contentRevision : unit.contentRevision
        )
    }
}
