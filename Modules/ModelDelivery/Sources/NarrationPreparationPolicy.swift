import Foundation
import ProductContracts

public struct NarrationConsentKey: Codable, Hashable, Sendable {
    public let resourcePackID: ResourcePackID
    public let modelRelease: String
    public let installedSize: Int64

    public init(resourcePackID: ResourcePackID, modelRelease: String, installedSize: Int64) {
        self.resourcePackID = resourcePackID
        self.modelRelease = modelRelease
        self.installedSize = installedSize
    }
}

public enum NarrationConsentState: String, Codable, Hashable, Sendable {
    case notDecided
    case deferred
    case wifiApproved
    case cellularApproved
}

public enum NarrationPreparationTrigger: String, Codable, Hashable, Sendable {
    case appLaunch
    case listenIntent
    case settingsPrepare
    case resume

    var isExplicitUserIntent: Bool {
        self == .listenIntent || self == .settingsPrepare
    }
}

public enum NarrationNetwork: String, Codable, Hashable, Sendable {
    case wifi
    case cellular
    case offline
}

public enum NarrationPreparationAction: String, Codable, Hashable, Sendable {
    case idle
    case ready
    case showInitialDisclosure
    case startOrResume
    case pauseForCellularConsent
    case waitForNetwork
}

public enum NarrationPreparationPolicy {
    public static func action(
        consent: NarrationConsentState,
        trigger: NarrationPreparationTrigger,
        network: NarrationNetwork,
        isReady: Bool
    ) -> NarrationPreparationAction {
        if isReady { return .ready }
        switch consent {
        case .notDecided, .deferred:
            return trigger.isExplicitUserIntent ? .showInitialDisclosure : .idle
        case .wifiApproved:
            switch network {
            case .wifi: return .startOrResume
            case .cellular: return .pauseForCellularConsent
            case .offline: return .waitForNetwork
            }
        case .cellularApproved:
            return network == .offline ? .waitForNetwork : .startOrResume
        }
    }
}

public struct PendingNarrationRequest: Codable, Hashable, Sendable, Identifiable {
    public static let timeToLive: TimeInterval = 30 * 60

    public let id: UUID
    public let productID: ProductID
    public let unitID: UnitID
    public let sectionID: SectionID
    public let mode: ReadingModeID
    public let styleID: String
    public let createdAt: Date

    private init(
        id: UUID,
        productID: ProductID,
        unitID: UnitID,
        sectionID: SectionID,
        mode: ReadingModeID,
        styleID: String,
        createdAt: Date
    ) {
        self.id = id
        self.productID = productID
        self.unitID = unitID
        self.sectionID = sectionID
        self.mode = mode
        self.styleID = styleID
        self.createdAt = createdAt
    }

    public static func fromExplicitListen(
        productID: ProductID,
        unitID: UnitID,
        sectionID: SectionID,
        mode: ReadingModeID,
        styleID: String,
        createdAt: Date = Date(),
        id: UUID = UUID()
    ) -> PendingNarrationRequest {
        PendingNarrationRequest(
            id: id,
            productID: productID,
            unitID: unitID,
            sectionID: sectionID,
            mode: mode,
            styleID: styleID,
            createdAt: createdAt
        )
    }

    public func isValid(at date: Date) -> Bool {
        date >= createdAt && date.timeIntervalSince(createdAt) <= Self.timeToLive
    }
}
