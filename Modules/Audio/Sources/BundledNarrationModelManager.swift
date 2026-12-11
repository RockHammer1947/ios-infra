import Foundation

/// A development-time model source that satisfies the same contract as the
/// resumable remote model manager. Removing the model resource from the app
/// target is enough to make the product fall back to remote delivery.
@MainActor
public final class BundledNarrationModelManager: RemoteModelManaging {
    public let state: ModelDownloadState
    public private(set) var readyDirectory: URL?
    public private(set) var isApplicationActive = true

    public init(directory: URL) {
        if MeloModelLayout(directory: directory).isComplete {
            readyDirectory = directory
            state = ModelDownloadState(phase: .ready)
        } else {
            readyDirectory = nil
            state = ModelDownloadState(phase: .failed(.manifest))
        }
    }

    public convenience init(bundle: Bundle = .main, directoryName: String = "melo-en") {
        let directory = bundle.resourceURL?.appendingPathComponent(directoryName, isDirectory: true)
            ?? URL(fileURLWithPath: "/missing-bundled-narration-model", isDirectory: true)
        self.init(directory: directory)
    }

    public func startIfNeeded() {}
    public func retry() {}
    public func setAllowsCellularAccess(_: Bool) {}

    public func setApplicationActive(_ active: Bool) {
        isApplicationActive = active
    }
}
