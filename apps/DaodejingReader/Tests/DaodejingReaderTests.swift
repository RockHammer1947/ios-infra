import Audio
import Foundation
import SwiftUI
import Testing
@testable import DaodejingReader

@Suite("DaodejingReader app")
struct DaodejingReaderTests {
    @Test("App type is available")
    func appExists() {
        _ = DaodejingReaderApp.self
        #expect(Bool(true))
    }

    @Test("The app bundles the signed English manifest but no Melo model payload")
    func remoteModelResourcesOnly() throws {
        let manifest = try RemoteModelManifestLoader.load(bundle: .main)
        #expect(manifest.release == "melo-en-fp32-v1")

        let forbidden = Set(["model.onnx", "lexicon.txt", "tokens.txt"])
        let paths = FileManager.default.enumerator(
            at: Bundle.main.bundleURL,
            includingPropertiesForKeys: nil
        )?.compactMap { ($0 as? URL)?.lastPathComponent } ?? []
        #expect(forbidden.isDisjoint(with: paths))
    }

    @Test("Production launches auto-start the model while automated test launches do not")
    func modelAutoStartEnvironment() {
        #expect(AppDelegate.shouldStartModelDownload(arguments: [], environment: [:]))
        #expect(!AppDelegate.shouldStartModelDownload(
            arguments: [],
            environment: ["XCTestConfigurationFilePath": "/tmp/tests.xctestconfiguration"]
        ))
        #expect(!AppDelegate.shouldStartModelDownload(
            arguments: ["skip-launch-animation"],
            environment: [:]
        ))
    }

    @Test("SwiftUI scene activity drives the model foreground gate")
    func sceneActivityMapping() {
        #expect(AppSceneActivity.isActive(.active))
        #expect(!AppSceneActivity.isActive(.inactive))
        #expect(!AppSceneActivity.isActive(.background))
    }

    @Test("The isolated StoreKit host requires an opt-in XCTest simulator launch")
    func storeKitHostIsolationPolicy() {
        let requested = ["RUN_STOREKIT_FLOW_TESTS": "1", "CHANGDAO_ISOLATE_STOREKIT_HOST": "1"]
        #expect(!DaodejingReaderApp.shouldIsolateLocalStoreKitTestHost(environment: requested))
        #expect(!DaodejingReaderApp.shouldIsolateLocalStoreKitTestHost(
            environment: ["XCTestConfigurationFilePath": "/tmp/tests.xctestconfiguration"]
        ))
        let host = requested.merging(["XCTestConfigurationFilePath": "/tmp/tests.xctestconfiguration"]) { _, new in new }
        #if DEBUG && targetEnvironment(simulator)
        #expect(DaodejingReaderApp.shouldIsolateLocalStoreKitTestHost(environment: host))
        #else
        #expect(!DaodejingReaderApp.shouldIsolateLocalStoreKitTestHost(environment: host))
        #endif
    }
}
