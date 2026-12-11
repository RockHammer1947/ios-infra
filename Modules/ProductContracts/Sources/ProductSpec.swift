import Foundation

public struct ProductSpec: Codable, Hashable, Sendable {
    public let schemaVersion: Int
    public let productID: ProductID
    public let identity: ProductIdentity
    public let storeSpec: String
    public let work: ProductWorkSpec
    public let experience: ProductExperienceSpec
    public let narration: ProductNarrationSpec
    public let analytics: ProductAnalyticsSpec
    public let commerce: ProductCommerceSpec

    enum CodingKeys: String, CodingKey {
        case schemaVersion
        case productID = "productId"
        case identity, storeSpec, work, experience, narration, analytics, commerce
    }
}

public struct ProductIdentity: Codable, Hashable, Sendable {
    public let displayName: String
    public let iosBundleID: String
    public let androidApplicationID: String

    enum CodingKeys: String, CodingKey {
        case displayName
        case iosBundleID = "iosBundleId"
        case androidApplicationID = "androidApplicationId"
    }
}

public struct ProductWorkSpec: Codable, Hashable, Sendable {
    public let workID: WorkID
    public let defaultLocale: String
    public let contentManifest: String

    enum CodingKeys: String, CodingKey {
        case workID = "workId"
        case defaultLocale, contentManifest
    }
}

public struct ProductExperienceSpec: Codable, Hashable, Sendable {
    public let primaryJourney: String
    public let featureIDs: [FeatureID]

    enum CodingKeys: String, CodingKey {
        case primaryJourney
        case featureIDs = "featureIds"
    }
}

public struct ProductNarrationSpec: Codable, Hashable, Sendable {
    public let strategyID: String
    public let resourcePacks: [NarrationResourcePack]
    public let deliveryPolicy: NarrationDeliveryPolicy

    enum CodingKeys: String, CodingKey {
        case strategyID = "strategyId"
        case resourcePacks, deliveryPolicy
    }
}

public struct NarrationResourcePack: Codable, Hashable, Sendable, Identifiable {
    public let id: ResourcePackID
    public let manifest: String
    public let required: Bool
    public let maxInstalledBytes: Int64
}

public enum NarrationActivationPolicy: String, Codable, Hashable, Sendable {
    case afterUserConsent = "after-user-consent"
}

public enum NarrationWiFiPolicy: String, Codable, Hashable, Sendable {
    case continueInBackground = "continue-in-background"
}

public enum NarrationCellularPolicy: String, Codable, Hashable, Sendable {
    case requireExplicitConsent = "require-explicit-consent"
    case waitForWiFi = "wait-for-wifi"
}

public struct NarrationDeliveryPolicy: Codable, Hashable, Sendable {
    public let initialDisclosureRequired: Bool
    public let activation: NarrationActivationPolicy
    public let wifiPolicy: NarrationWiFiPolicy
    public let cellularPolicy: NarrationCellularPolicy
    public let minimumFreeDiskHeadroomBytes: Int64
    public let maxInstalledBytes: Int64
    public let softSynthesisCacheBytes: Int64
    public let maxSynthesisCacheBytes: Int64
}

public struct ProductCommerceSpec: Codable, Hashable, Sendable {
    public let entitlementID: EntitlementID
    public let iosProductID: String
    public let androidProductID: String
    public let appleFamilySharing: Bool
    public let freeAccessGrantIDs: [AccessGrantID]

    enum CodingKeys: String, CodingKey {
        case entitlementID = "entitlementId"
        case iosProductID = "iosProductId"
        case androidProductID = "androidProductId"
        case appleFamilySharing
        case freeAccessGrantIDs = "freeAccessGrantIds"
    }
}

public enum ProductAnalyticsMode: String, Codable, Hashable, Sendable {
    case appScopedPseudonymous = "app-scoped-pseudonymous"
}

public enum ProductAnalyticsDeletionControl: String, Codable, Hashable, Sendable {
    case inApp = "in-app"
}

public enum ProductAnalyticsTransport: String, Codable, Hashable, Sendable {
    case disabled
    case unconfigured
    case posthog
}

public struct ProductAnalyticsSpec: Codable, Hashable, Sendable {
    public let mode: ProductAnalyticsMode
    public let enabledByDefault: Bool
    public let rawContentCollection: Bool
    public let preciseLocationCollection: Bool
    public let accountIdentifierCollection: Bool
    public let deletionControl: ProductAnalyticsDeletionControl
    public let transport: ProductAnalyticsTransport
}

public enum ProductSpecViolation: Hashable, Sendable {
    case unsupportedSchemaVersion(Int)
    case unknownFeature(FeatureID)
    case unknownGrant(AccessGrantID)
    case duplicateResourcePack(ResourcePackID)
    case wrongFreeGrantCount(expected: Int, actual: Int)
    case requiredResourcesExceedBudget(required: Int64, maximum: Int64)
    case synthesisCacheBudgetInvalid
    case initialDisclosureDisabled
    case unsafeAnalyticsCollection
}

public enum ProductSpecValidator {
    public static func validate(
        _ spec: ProductSpec,
        registeredFeatureIDs: Set<FeatureID>,
        knownGrantIDs: Set<AccessGrantID>,
        expectedFreeGrantCount: Int? = nil
    ) -> [ProductSpecViolation] {
        var violations: [ProductSpecViolation] = []
        if spec.schemaVersion != 1 {
            violations.append(.unsupportedSchemaVersion(spec.schemaVersion))
        }
        for featureID in spec.experience.featureIDs where !registeredFeatureIDs.contains(featureID) {
            violations.append(.unknownFeature(featureID))
        }
        for grantID in spec.commerce.freeAccessGrantIDs where !knownGrantIDs.contains(grantID) {
            violations.append(.unknownGrant(grantID))
        }
        var packIDs: Set<ResourcePackID> = []
        for pack in spec.narration.resourcePacks where !packIDs.insert(pack.id).inserted {
            violations.append(.duplicateResourcePack(pack.id))
        }
        if let expectedFreeGrantCount,
           spec.commerce.freeAccessGrantIDs.count != expectedFreeGrantCount {
            violations.append(.wrongFreeGrantCount(
                expected: expectedFreeGrantCount,
                actual: spec.commerce.freeAccessGrantIDs.count
            ))
        }
        let requiredBytes = spec.narration.resourcePacks
            .filter(\.required)
            .reduce(Int64(0)) { $0 + $1.maxInstalledBytes }
        if requiredBytes > spec.narration.deliveryPolicy.maxInstalledBytes {
            violations.append(.requiredResourcesExceedBudget(
                required: requiredBytes,
                maximum: spec.narration.deliveryPolicy.maxInstalledBytes
            ))
        }
        if spec.narration.deliveryPolicy.softSynthesisCacheBytes
            > spec.narration.deliveryPolicy.maxSynthesisCacheBytes {
            violations.append(.synthesisCacheBudgetInvalid)
        }
        if !spec.narration.deliveryPolicy.initialDisclosureRequired {
            violations.append(.initialDisclosureDisabled)
        }
        if spec.analytics.rawContentCollection
            || spec.analytics.preciseLocationCollection
            || spec.analytics.accountIdentifierCollection {
            violations.append(.unsafeAnalyticsCollection)
        }
        return violations
    }
}
