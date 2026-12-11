import Audio
import Foundation

/// One coordinator is shared by chapter playback, Settings previews and app
/// lifecycle restoration. Consent remains local to this app and model release.
@MainActor
public enum EnglishNarrationServices {
    public static let preparation: ModelPreparationCoordinator = {
        let manifest = try? RemoteModelManifestLoader.load(bundle: .main)
        return ModelPreparationCoordinator(manager: RemoteModelManager.shared,
            namespace: "changdao", resourcePackID: "base-narration",
            release: manifest?.release ?? "manifest-unavailable",
            installedSize: manifest?.installedSize ?? 0)
    }()
}
