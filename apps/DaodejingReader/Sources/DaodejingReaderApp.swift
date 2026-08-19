import AppCore
import Audio
import ReaderFeature
import SwiftUI
import UIKit

@main
struct DaodejingReaderApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate
    @Environment(\.scenePhase) private var scenePhase

    init() {
        // Version 1 is English-only. This also migrates development installs
        // that may still have the old Chinese preference saved.
        UserDefaults.standard.set("en", forKey: "contentLanguage")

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
            ReaderRoot()
        }
        .onChange(of: scenePhase, initial: true) { _, phase in
            AppSceneActivity.update(phase)
        }
        #if os(macOS)
        .defaultSize(width: 420, height: 820)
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
        let manager = RemoteModelManager.shared
        manager.setApplicationActive(application.applicationState == .active)
        let process = ProcessInfo.processInfo
        if Self.shouldStartModelDownload(
            arguments: process.arguments,
            environment: process.environment
        ) {
            manager.startIfNeeded()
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
        RemoteModelManager.shared.registerBackgroundCompletion(
            identifier: identifier,
            completion: completionHandler
        )
    }
}
