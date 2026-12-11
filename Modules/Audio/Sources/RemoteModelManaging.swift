import Foundation

public enum ModelPreparationPurpose: Hashable, Sendable { case reading, voicePreview }

@MainActor
public protocol RemoteModelManaging: AnyObject {
    var state: ModelDownloadState { get }
    var readyDirectory: URL? { get }
    var isApplicationActive: Bool { get }
    var isPreparationDeferred: Bool { get }
    func inspectLocalInstallation() async
    func setDownloadAuthorization(_ allowed: Bool)
    func cancelPreparationIntent()
    func cancelPreparationIntent(for purpose: ModelPreparationPurpose)
    func isPreparationDeferred(for purpose: ModelPreparationPurpose) -> Bool
    func requestPreparation(for purpose: ModelPreparationPurpose)
    func startIfNeeded()
    func retry()
    func setAllowsCellularAccess(_ allowed: Bool)
}

public extension RemoteModelManaging {
    var isPreparationDeferred: Bool { false }
    func inspectLocalInstallation() async {}
    func setDownloadAuthorization(_: Bool) {}
    func cancelPreparationIntent() {}
    func cancelPreparationIntent(for _: ModelPreparationPurpose) { cancelPreparationIntent() }
    func isPreparationDeferred(for _: ModelPreparationPurpose) -> Bool { isPreparationDeferred }
    func requestPreparation(for _: ModelPreparationPurpose) { startIfNeeded() }
}
