import Foundation

/// The full identity of a Settings preparation plan, including shared chapter grants.
public struct NarrationPreparationSelection: Hashable, Sendable {
    public let locale: String
    public let chapters: Set<Int>

    public init(locale: String, chapters: Set<Int>) {
        self.locale = locale
        self.chapters = chapters
    }
}

public struct NarrationPreparationPlanRequest: Equatable, Sendable {
    public let id: UUID
    public let selection: NarrationPreparationSelection
}

/// Immutable display and authorization scope. A refresh must not change an open sheet.
public struct NarrationStorageConsent: Identifiable, Equatable, Sendable {
    public let id: UUID
    public let selection: NarrationPreparationSelection
    public let additionalBytes: Int64
    public let totalBytes: Int64
}

/// Synchronous state around asynchronous cache scans. SwiftUI owns this state;
/// late results cannot replace the currently selected edition or its consent.
public struct RecordedNarrationPreparationState: Sendable {
    private var request: NarrationPreparationPlanRequest?
    private var currentPlan: NarrationDownloadPlan?
    private var presentedConsent: NarrationStorageConsent?
    public var currentSelection: NarrationPreparationSelection? { request?.selection }

    public init() {}

    @discardableResult
    public mutating func begin(_ selection: NarrationPreparationSelection) -> NarrationPreparationPlanRequest {
        if request?.selection != selection { presentedConsent = nil }
        let next = NarrationPreparationPlanRequest(id: UUID(), selection: selection)
        request = next
        currentPlan = nil
        return next
    }

    public func isCurrent(_ candidate: NarrationPreparationPlanRequest) -> Bool { request == candidate }

    @discardableResult
    public mutating func complete(_ candidate: NarrationPreparationPlanRequest, plan: NarrationDownloadPlan) -> Bool {
        guard isCurrent(candidate), plan.locale == candidate.selection.locale,
              RecordedNarrationManifest.supportedLocales.contains(plan.locale),
              candidate.selection.chapters.isSubset(of: Set(1...81)),
              plan.totalBytes >= 0, plan.additionalBytes >= 0,
              plan.additionalBytes <= plan.totalBytes else { return false }
        currentPlan = plan
        return true
    }

    public func plan(for selection: NarrationPreparationSelection) -> NarrationDownloadPlan? {
        request?.selection == selection ? currentPlan : nil
    }

    public func consent(for selection: NarrationPreparationSelection) -> NarrationStorageConsent? {
        guard request?.selection == selection, presentedConsent?.selection == selection else { return nil }
        return presentedConsent
    }

    @discardableResult
    public mutating func presentConsent(for selection: NarrationPreparationSelection) -> NarrationStorageConsent? {
        guard !selection.chapters.isEmpty, let plan = plan(for: selection), plan.additionalBytes > 0 else { return nil }
        let consent = NarrationStorageConsent(id: UUID(), selection: selection,
            additionalBytes: plan.additionalBytes, totalBytes: plan.totalBytes)
        presentedConsent = consent
        return consent
    }

    public mutating func acceptConsent(_ id: UUID, currentSelection: NarrationPreparationSelection) -> NarrationStorageConsent? {
        defer { presentedConsent = nil }
        guard let consent = consent(for: currentSelection), consent.id == id else { return nil }
        return consent
    }

    public mutating func dismissConsent() { presentedConsent = nil }

    public mutating func invalidate() {
        request = nil
        currentPlan = nil
        presentedConsent = nil
    }
}
