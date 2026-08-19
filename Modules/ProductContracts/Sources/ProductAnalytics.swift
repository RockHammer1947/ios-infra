import Foundation

public enum AnalyticsDurationBucket: String, Codable, Hashable, Sendable {
    case underThirtySeconds
    case thirtySecondsToTwoMinutes
    case twoToTenMinutes
    case tenToThirtyMinutes
    case overThirtyMinutes

    public static func bucket(seconds: TimeInterval) -> Self {
        switch max(0, seconds) {
        case ..<30: .underThirtySeconds
        case ..<120: .thirtySecondsToTwoMinutes
        case ..<600: .twoToTenMinutes
        case ..<1800: .tenToThirtyMinutes
        default: .overThirtyMinutes
        }
    }
}

public enum AnalyticsCompletionBucket: String, Codable, Hashable, Sendable {
    case started
    case quarter
    case half
    case threeQuarters
    case completed

    public static func bucket(fraction: Double) -> Self {
        switch min(1, max(0, fraction)) {
        case ..<0.25: .started
        case ..<0.5: .quarter
        case ..<0.75: .half
        case ..<1: .threeQuarters
        default: .completed
        }
    }
}

public enum ProductAnalyticsEventName: String, Codable, Hashable, Sendable {
    case appOpened
    case readingSessionEnded
    case narrationSessionEnded
    case savedStateChanged
    case purchaseFlowEnded
    case narrationPreparationEnded
}

public enum ProductAnalyticsOutcome: String, Codable, Hashable, Sendable {
    case saved
    case removed
    case purchased
    case restored
    case cancelled
    case failed
    case ready
    case deferred
    case waitingForWiFi
}

/// A deliberately closed event vocabulary. It cannot carry passage text,
/// search queries, account identifiers, URLs, or arbitrary error strings.
public struct ProductAnalyticsEvent: Codable, Hashable, Sendable {
    public let name: ProductAnalyticsEventName
    public let unitID: UnitID?
    public let readingMode: ReadingModeID?
    public let duration: AnalyticsDurationBucket?
    public let completion: AnalyticsCompletionBucket?
    public let outcome: ProductAnalyticsOutcome?

    private init(
        name: ProductAnalyticsEventName,
        unitID: UnitID? = nil,
        readingMode: ReadingModeID? = nil,
        duration: AnalyticsDurationBucket? = nil,
        completion: AnalyticsCompletionBucket? = nil,
        outcome: ProductAnalyticsOutcome? = nil
    ) {
        self.name = name
        self.unitID = unitID
        self.readingMode = readingMode
        self.duration = duration
        self.completion = completion
        self.outcome = outcome
    }

    public static var appOpened: Self { Self(name: .appOpened) }

    public static func readingSession(
        unitID: UnitID,
        mode: ReadingModeID,
        activeSeconds: TimeInterval,
        completionFraction: Double
    ) -> Self {
        Self(
            name: .readingSessionEnded,
            unitID: unitID,
            readingMode: mode,
            duration: .bucket(seconds: activeSeconds),
            completion: .bucket(fraction: completionFraction)
        )
    }

    public static func narrationSession(
        unitID: UnitID,
        activeSeconds: TimeInterval,
        completionFraction: Double
    ) -> Self {
        Self(
            name: .narrationSessionEnded,
            unitID: unitID,
            readingMode: .narration,
            duration: .bucket(seconds: activeSeconds),
            completion: .bucket(fraction: completionFraction)
        )
    }

    public static func savedState(unitID: UnitID, isSaved: Bool) -> Self {
        Self(name: .savedStateChanged, unitID: unitID, outcome: isSaved ? .saved : .removed)
    }

    public static func purchase(outcome: ProductAnalyticsOutcome) -> Self {
        Self(name: .purchaseFlowEnded, outcome: outcome)
    }

    public static func narrationPreparation(outcome: ProductAnalyticsOutcome) -> Self {
        Self(name: .narrationPreparationEnded, outcome: outcome)
    }
}
