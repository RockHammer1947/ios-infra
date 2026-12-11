import Foundation

public struct WorkDescriptor: Codable, Hashable, Sendable {
    public let productID: ProductID
    public let id: WorkID
    public let title: String
    public let defaultLocale: String
    public let contentRevision: String

    public init(
        productID: ProductID,
        id: WorkID,
        title: String,
        defaultLocale: String,
        contentRevision: String
    ) {
        self.productID = productID
        self.id = id
        self.title = title
        self.defaultLocale = defaultLocale
        self.contentRevision = contentRevision
    }
}

public struct Division: Codable, Hashable, Sendable, Identifiable {
    public let id: DivisionID
    public let workID: WorkID
    public let ordinal: Int
    public let title: String

    public init(id: DivisionID, workID: WorkID, ordinal: Int, title: String) {
        self.id = id
        self.workID = workID
        self.ordinal = ordinal
        self.title = title
    }
}

public enum ContentBlockKind: String, Codable, CaseIterable, Hashable, Sendable {
    case translation
    case original
    case insight
    case dialogue
    case quotation
    case context
    case glossary
    case reflectionPrompt
    case illustration
}

public struct ContentBlock: Codable, Hashable, Sendable, Identifiable {
    public let id: BlockID
    public let ordinal: Int
    public let kind: ContentBlockKind
    public let text: String
    public let semanticAnchorID: SemanticAnchorID
    public let quoteHash: String?

    public init(
        id: BlockID,
        ordinal: Int,
        kind: ContentBlockKind,
        text: String,
        semanticAnchorID: SemanticAnchorID,
        quoteHash: String? = nil
    ) {
        self.id = id
        self.ordinal = ordinal
        self.kind = kind
        self.text = text
        self.semanticAnchorID = semanticAnchorID
        self.quoteHash = quoteHash
    }
}

public struct ReadingSection: Codable, Hashable, Sendable, Identifiable {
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

public struct ReadingUnit: Codable, Hashable, Sendable, Identifiable {
    public let id: UnitID
    public let divisionID: DivisionID
    public let ordinal: Int
    public let title: String
    public let synopsis: String
    public let estimatedDurationSeconds: Int
    public let contentRevision: String
    public let sections: [ReadingSection]

    public init(
        id: UnitID,
        divisionID: DivisionID,
        ordinal: Int,
        title: String,
        synopsis: String,
        estimatedDurationSeconds: Int,
        contentRevision: String = "",
        sections: [ReadingSection]
    ) {
        self.id = id
        self.divisionID = divisionID
        self.ordinal = ordinal
        self.title = title
        self.synopsis = synopsis
        self.estimatedDurationSeconds = estimatedDurationSeconds
        self.contentRevision = contentRevision
        self.sections = sections
    }
}

public enum UnitAccessState: String, Codable, Hashable, Sendable {
    case unlocked
    case partiallyUnlocked
    case locked
    case unknown
}

/// Directory/list payload. It intentionally has no Section or ContentBlock.
public struct AuthorizedReadingUnitSummary: Codable, Hashable, Sendable, Identifiable {
    public let id: UnitID
    public let divisionID: DivisionID
    public let ordinal: Int
    public let title: String
    public let synopsis: String
    public let estimatedDurationSeconds: Int
    public let accessState: UnitAccessState

    public init(
        id: UnitID,
        divisionID: DivisionID,
        ordinal: Int,
        title: String,
        synopsis: String,
        estimatedDurationSeconds: Int,
        accessState: UnitAccessState
    ) {
        self.id = id
        self.divisionID = divisionID
        self.ordinal = ordinal
        self.title = title
        self.synopsis = synopsis
        self.estimatedDurationSeconds = estimatedDurationSeconds
        self.accessState = accessState
    }
}
