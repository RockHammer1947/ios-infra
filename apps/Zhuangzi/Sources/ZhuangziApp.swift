import AppCore
import Audio
import SwiftUI
import UIKit
import ZhuangziExperience

@main
struct ZhuangziApp: App {
    @UIApplicationDelegateAdaptor(ZhuangziAppDelegate.self) private var appDelegate
    @Environment(\.scenePhase) private var scenePhase
    private let narrationModel: any RemoteModelManaging

    init() {
        let bundled = BundledNarrationModelManager(bundle: .main)
        if bundled.readyDirectory != nil {
            narrationModel = bundled
        } else {
            let remote = RemoteModelManager.shared
            ZhuangziRoot.configureNarrationTransfer(remote)
            narrationModel = remote
        }
    }

    var body: some Scene {
        WindowGroup {
            ZhuangziRoot(modelManager: narrationModel)
        }
        .onChange(of: scenePhase, initial: true) { _, phase in
            if let bundled = narrationModel as? BundledNarrationModelManager {
                bundled.setApplicationActive(phase == .active)
            } else {
                RemoteModelManager.shared.setApplicationActive(phase == .active)
            }
        }
    }
}

final class ZhuangziAppDelegate: NSObject, UIApplicationDelegate {
    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions _: [UIApplication.LaunchOptionsKey: Any]? = nil
    ) -> Bool {
        LocalMetricMonitor.shared.start()
        RemoteModelManager.shared.setApplicationActive(application.applicationState == .active)
        return true
    }

    func application(
        _: UIApplication,
        handleEventsForBackgroundURLSession identifier: String,
        completionHandler: @escaping () -> Void
    ) {
        RemoteModelManager.shared.registerBackgroundCompletion(
            identifier: identifier,
            completion: completionHandler
        )
    }
}
