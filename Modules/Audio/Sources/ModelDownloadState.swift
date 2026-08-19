import Foundation
import Observation

public enum ModelDownloadFailure: Error, Equatable, Sendable {
    case manifest
    case network
    case server(statusCode: Int)
    case integrity
    case insufficientStorage
    case unknown

    public var userMessage: String {
        switch self {
        case .manifest:
            "Narration is temporarily unavailable."
        case .network:
            "Narration setup was interrupted. Check your connection and try again."
        case let .server(statusCode):
            "Narration is temporarily unavailable (\(statusCode))."
        case .integrity:
            "Narration setup could not be completed. Please try again."
        case .insufficientStorage:
            "There is not enough storage to prepare narration."
        case .unknown:
            "Narration setup could not be completed. Please try again."
        }
    }
}

public enum ModelDownloadPhase: Equatable, Sendable {
    case notInstalled
    case queued
    case waitingForNetwork
    case downloading
    case verifying
    case ready
    case failed(ModelDownloadFailure)
}

/// One observable source of truth shared by playback, audition, and SwiftUI.
@MainActor
@Observable
public final class ModelDownloadState {
    public private(set) var phase: ModelDownloadPhase
    public private(set) var bytes: Int64
    public private(set) var total: Int64

    @ObservationIgnored private var observers: [UUID: @MainActor () -> Void] = [:]

    public init(
        phase: ModelDownloadPhase = .notInstalled,
        downloadedBytes: Int64 = 0,
        totalBytes: Int64 = 0
    ) {
        self.phase = phase
        bytes = max(0, downloadedBytes)
        total = max(0, totalBytes)
    }

    public var progress: Double? {
        guard total > 0 else { return nil }
        return min(1, max(0, Double(bytes) / Double(total)))
    }

    public var canRetry: Bool {
        if case .failed = phase { return true }
        return false
    }

    public var statusText: String {
        switch phase {
        case .notInstalled, .queued:
            "Preparing narration"
        case .waitingForNetwork:
            "Waiting for a network connection"
        case .downloading:
            if let progress {
                "Preparing narration · \(Int((progress * 100).rounded(.down)))%"
            } else {
                "Preparing narration"
            }
        case .verifying:
            "Finishing narration setup"
        case .ready:
            "Narration ready"
        case let .failed(failure):
            failure.userMessage
        }
    }

    func transition(
        to phase: ModelDownloadPhase,
        downloadedBytes: Int64? = nil,
        totalBytes: Int64? = nil
    ) {
        if let totalBytes { total = max(0, totalBytes) }
        if let downloadedBytes {
            bytes = min(max(0, downloadedBytes), total > 0 ? total : Int64.max)
        }
        self.phase = phase
        notifyObservers()
    }

    @discardableResult
    func observe(_ observer: @escaping @MainActor () -> Void) -> UUID {
        let id = UUID()
        observers[id] = observer
        return id
    }

    func removeObserver(_ id: UUID) {
        observers[id] = nil
    }

    func notifyObservers() {
        for observer in observers.values {
            observer()
        }
    }
}
