import Foundation

public enum StableIdentifierError: Error, Equatable, Sendable {
    case empty
    case containsWhitespace
}

/// A string identifier whose type prevents accidental cross-domain reuse.
/// It encodes as a plain JSON string so Swift, Kotlin, and validation scripts
/// all consume the same fixtures.
public struct StableIdentifier<Tag>: Codable, Hashable, Sendable, Comparable, CustomStringConvertible {
    public let rawValue: String

    public init(validating rawValue: String) throws {
        guard !rawValue.isEmpty,
              !rawValue.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        else { throw StableIdentifierError.empty }
        guard rawValue.rangeOfCharacter(from: .whitespacesAndNewlines) == nil else {
            throw StableIdentifierError.containsWhitespace
        }
        self.rawValue = rawValue
    }

    public init(from decoder: any Decoder) throws {
        let container = try decoder.singleValueContainer()
        try self.init(validating: container.decode(String.self))
    }

    public func encode(to encoder: any Encoder) throws {
        var container = encoder.singleValueContainer()
        try container.encode(rawValue)
    }

    public static func < (lhs: Self, rhs: Self) -> Bool {
        lhs.rawValue < rhs.rawValue
    }

    public var description: String { rawValue }
}

public enum ProductIDTag: Sendable {}
public enum WorkIDTag: Sendable {}
public enum DivisionIDTag: Sendable {}
public enum UnitIDTag: Sendable {}
public enum SectionIDTag: Sendable {}
public enum BlockIDTag: Sendable {}
public enum SemanticAnchorIDTag: Sendable {}
public enum AccessGrantIDTag: Sendable {}
public enum EntitlementIDTag: Sendable {}
public enum FeatureIDTag: Sendable {}
public enum ResourcePackIDTag: Sendable {}

public typealias ProductID = StableIdentifier<ProductIDTag>
public typealias WorkID = StableIdentifier<WorkIDTag>
public typealias DivisionID = StableIdentifier<DivisionIDTag>
public typealias UnitID = StableIdentifier<UnitIDTag>
public typealias SectionID = StableIdentifier<SectionIDTag>
public typealias BlockID = StableIdentifier<BlockIDTag>
public typealias SemanticAnchorID = StableIdentifier<SemanticAnchorIDTag>
public typealias AccessGrantID = StableIdentifier<AccessGrantIDTag>
public typealias EntitlementID = StableIdentifier<EntitlementIDTag>
public typealias FeatureID = StableIdentifier<FeatureIDTag>
public typealias ResourcePackID = StableIdentifier<ResourcePackIDTag>
