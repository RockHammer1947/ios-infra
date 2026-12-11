import Foundation
import ProductContracts

public struct AuthorizedReadingSection: Codable, Hashable, Sendable, Identifiable {
    public let id: SectionID
    public let ordinal: Int
    public let title: String
    public let blocks: [ContentBlock]

    public init(id: SectionID, ordinal: Int, title: String, blocks: [ContentBlock]) {
        self.id = id
        self.ordinal = ordinal
        self.title = title
        self.blocks = blocks
    }
}

public struct AuthorizedReadingUnit: Codable, Hashable, Sendable, Identifiable {
    public let id: UnitID
    public let divisionID: DivisionID
    public let ordinal: Int
    public let title: String
    public let synopsis: String
    public let estimatedDurationSeconds: Int
    public let contentRevision: String
    public let accessState: UnitAccessState
    public let sections: [AuthorizedReadingSection]

    public init(
        id: UnitID,
        divisionID: DivisionID,
        ordinal: Int,
        title: String,
        synopsis: String,
        estimatedDurationSeconds: Int,
        contentRevision: String,
        accessState: UnitAccessState,
        sections: [AuthorizedReadingSection]
    ) {
        self.id = id
        self.divisionID = divisionID
        self.ordinal = ordinal
        self.title = title
        self.synopsis = synopsis
        self.estimatedDurationSeconds = estimatedDurationSeconds
        self.contentRevision = contentRevision
        self.accessState = accessState
        self.sections = sections
    }
}

public struct SearchQuery: Hashable, Sendable {
    public let text: String

    public init(text: String) {
        self.text = text.trimmingCharacters(in: .whitespacesAndNewlines)
    }
}

public struct ContentSearchResult: Hashable, Sendable, Identifiable {
    public let unitID: UnitID
    public let sectionID: SectionID?
    public let blockID: BlockID?
    public let title: String
    public let matchedText: String?

    public var id: String {
        [unitID.rawValue, sectionID?.rawValue, blockID?.rawValue]
            .compactMap { $0 }
            .joined(separator: ":")
    }

    public init(
        unitID: UnitID,
        sectionID: SectionID?,
        blockID: BlockID?,
        title: String,
        matchedText: String?
    ) {
        self.unitID = unitID
        self.sectionID = sectionID
        self.blockID = blockID
        self.title = title
        self.matchedText = matchedText
    }
}

public protocol ClassicContentRepository: Sendable {
    var work: WorkDescriptor { get }
    func divisions() -> [Division]
    func unitSummaries(
        in divisionID: DivisionID?,
        access: AccessContext
    ) -> [AuthorizedReadingUnitSummary]
    func unit(id: UnitID, access: AccessContext) -> AuthorizedReadingUnit?
    func search(_ query: SearchQuery, access: AccessContext) -> [ContentSearchResult]
}

public struct InMemoryClassicContentRepository: ClassicContentRepository {
    public let work: WorkDescriptor
    private let registeredDivisions: [Division]
    private let units: [ReadingUnit]
    private let unitsByID: [UnitID: ReadingUnit]
    private let authorizer: AccessAuthorizer

    public init(
        work: WorkDescriptor,
        divisions: [Division],
        units: [ReadingUnit],
        authorizer: AccessAuthorizer
    ) {
        self.work = work
        registeredDivisions = divisions.sorted(by: { $0.ordinal < $1.ordinal })
        self.units = units.sorted(by: { $0.ordinal < $1.ordinal })
        unitsByID = Dictionary(uniqueKeysWithValues: units.map { ($0.id, $0) })
        self.authorizer = authorizer
    }

    public func divisions() -> [Division] {
        registeredDivisions
    }

    public func unitSummaries(
        in divisionID: DivisionID?,
        access: AccessContext
    ) -> [AuthorizedReadingUnitSummary] {
        units.lazy
            .filter { divisionID == nil || $0.divisionID == divisionID }
            .map { unit in
                AuthorizedReadingUnitSummary(
                    id: unit.id,
                    divisionID: unit.divisionID,
                    ordinal: unit.ordinal,
                    title: unit.title,
                    synopsis: unit.synopsis,
                    estimatedDurationSeconds: unit.estimatedDurationSeconds,
                    accessState: authorizer.accessState(for: unit, context: access)
                )
            }
    }

    public func unit(id: UnitID, access: AccessContext) -> AuthorizedReadingUnit? {
        guard let source = unitsByID[id] else { return nil }
        let sections = source.sections.compactMap { section -> AuthorizedReadingSection? in
            let blocks = section.blocks.filter { block in
                authorizer.canAccess(
                    blockID: block.id,
                    in: source,
                    mode: readingMode(for: block.kind),
                    context: access
                )
            }
            guard !blocks.isEmpty else { return nil }
            return AuthorizedReadingSection(
                id: section.id,
                ordinal: section.ordinal,
                title: section.title,
                blocks: blocks
            )
        }
        guard !sections.isEmpty else { return nil }
        return AuthorizedReadingUnit(
            id: source.id,
            divisionID: source.divisionID,
            ordinal: source.ordinal,
            title: source.title,
            synopsis: source.synopsis,
            estimatedDurationSeconds: source.estimatedDurationSeconds,
            contentRevision: source.contentRevision,
            accessState: authorizer.accessState(for: source, context: access),
            sections: sections
        )
    }

    public func search(_ query: SearchQuery, access: AccessContext) -> [ContentSearchResult] {
        guard !query.text.isEmpty else { return [] }
        return units.flatMap { source -> [ContentSearchResult] in
            var results: [ContentSearchResult] = []
            let metadataMatches = source.title.localizedCaseInsensitiveContains(query.text)
                || source.synopsis.localizedCaseInsensitiveContains(query.text)
            for section in source.sections {
                results.append(contentsOf: search(query, in: section, source: source, access: access))
            }
            if metadataMatches, results.isEmpty {
                results.append(ContentSearchResult(
                    unitID: source.id,
                    sectionID: nil,
                    blockID: nil,
                    title: source.title,
                    matchedText: nil
                ))
            }
            return results
        }
    }

    private func search(
        _ query: SearchQuery,
        in section: ReadingSection,
        source: ReadingUnit,
        access: AccessContext
    ) -> [ContentSearchResult] {
        let blockResults = section.blocks.compactMap { block -> ContentSearchResult? in
            guard block.text.localizedCaseInsensitiveContains(query.text),
                  authorizer.canAccess(
                      blockID: block.id,
                      in: source,
                      mode: readingMode(for: block.kind),
                      context: access
                  )
            else { return nil }
            return ContentSearchResult(
                unitID: source.id,
                sectionID: section.id,
                blockID: block.id,
                title: section.title,
                matchedText: block.text
            )
        }
        if !blockResults.isEmpty { return blockResults }
        guard section.title.localizedCaseInsensitiveContains(query.text),
              section.blocks.contains(where: { block in
                  authorizer.canAccess(
                      blockID: block.id,
                      in: source,
                      mode: readingMode(for: block.kind),
                      context: access
                  )
              })
        else { return [] }
        return [ContentSearchResult(
            unitID: source.id,
            sectionID: section.id,
            blockID: nil,
            title: section.title,
            matchedText: nil
        )]
    }

    private func readingMode(for kind: ContentBlockKind) -> ReadingModeID {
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
