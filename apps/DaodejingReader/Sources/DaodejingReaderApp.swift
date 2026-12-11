import AppCore
import Audio
import DaodejingContent
import ReaderFeature
import SwiftUI
import UIKit

@main
struct DaodejingReaderApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate
    @Environment(\.scenePhase) private var scenePhase

    init() {
        // Preserve existing English installs. Only brand-new installs follow
        // the system language; the Chinese editorial source is not a release UI.
        let defaults = UserDefaults.standard
        if defaults.string(forKey: "contentLanguage") == nil {
            defaults.set(ContentLanguage.deviceDefault.rawValue, forKey: "contentLanguage")
        } else if defaults.string(forKey: "contentLanguage") == "zh" {
            defaults.set(ContentLanguage.en.rawValue, forKey: "contentLanguage")
        }

        #if os(iOS) && DEBUG
            // Headless on-device TTS benchmark: launch with `run-tts-bench` to
            // run every model and write results.json into the app container.
            if ProcessInfo.processInfo.arguments.contains("run-tts-bench") {
                Task { await TTSBenchmark.runAllToFile() }
            }
        #endif
    }

    var body: some Scene {
        WindowGroup {
            #if DEBUG && targetEnvironment(simulator)
            if Self.shouldIsolateLocalStoreKitTestHost(environment: ProcessInfo.processInfo.environment) {
                Color.clear.onAppear { print("Chang Dao local StoreKit test host isolated: ReaderRoot not mounted") }
            } else {
                ReaderRoot()
            }
            #else
            ReaderRoot()
            #endif
        }
        .onChange(of: scenePhase, initial: true) { _, phase in
            AppSceneActivity.update(phase)
            if phase == .active {
                SandboxStoreKitQA.onActivation()
            }
        }
        #if os(macOS)
        .defaultSize(width: 420, height: 820)
        #endif
    }

    static func shouldIsolateLocalStoreKitTestHost(environment: [String: String]) -> Bool {
        #if DEBUG && targetEnvironment(simulator)
        environment["XCTestConfigurationFilePath"] != nil
            && environment["RUN_STOREKIT_FLOW_TESTS"] == "1"
            && environment["CHANGDAO_ISOLATE_STOREKIT_HOST"] == "1"
        #else
        false
        #endif
    }
}

enum AppSceneActivity {
    static func isActive(_ phase: ScenePhase) -> Bool {
        phase == .active
    }

    @MainActor
    static func update(_ phase: ScenePhase) {
        RemoteModelManager.shared.setApplicationActive(isActive(phase))
    }
}

final class AppDelegate: NSObject, UIApplicationDelegate {
    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions _: [UIApplication.LaunchOptionsKey: Any]? = nil
    ) -> Bool {
        LocalMetricMonitor.shared.start()
        let preparation = EnglishNarrationServices.preparation
        let manager = RemoteModelManager.shared
        manager.setApplicationActive(application.applicationState == .active)
        Task { await RecordedNarrationServices.restoreDownloads() }
        let process = ProcessInfo.processInfo
        if Self.shouldStartModelDownload(
            arguments: process.arguments,
            environment: process.environment
        ) {
            // Restore only a previously accepted download. A new install and
            // chapter prefetch must not infer permission from connectivity.
            Task { await preparation.restoreIfAuthorized() }
        }
        return true
    }

    nonisolated static func shouldStartModelDownload(
        arguments: [String],
        environment: [String: String]
    ) -> Bool {
        environment["XCTestConfigurationFilePath"] == nil
            && !arguments.contains("skip-launch-animation")
    }

    func applicationDidBecomeActive(_: UIApplication) {
        RemoteModelManager.shared.setApplicationActive(true)
    }

    func applicationWillResignActive(_: UIApplication) {
        RemoteModelManager.shared.setApplicationActive(false)
    }

    func application(
        _: UIApplication,
        handleEventsForBackgroundURLSession identifier: String,
        completionHandler: @escaping () -> Void
    ) {
        if let downloads = RecordedNarrationServices.downloads,
           identifier == downloads.backgroundSessionIdentifier {
            downloads.registerBackgroundCompletion(identifier: identifier, completion: completionHandler)
            return
        }
        RemoteModelManager.shared.registerBackgroundCompletion(
            identifier: identifier,
            completion: completionHandler
        )
    }
}
