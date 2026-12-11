import Foundation
import Testing

@Suite("App privacy packaging")
struct AppPrivacyManifestTests {
    @Test("Embedded first-party frameworks declare API reasons in their own bundles")
    func embeddedFrameworkManifests() throws {
        try #require(Bundle.main.bundleIdentifier == "com.rockhammerlabs.daodejing")
        let directory = try #require(Bundle.main.privateFrameworksURL)
        let expected: [String: [String: [String]]] = [
            "Audio": [
                "NSPrivacyAccessedAPICategoryUserDefaults": ["CA92.1"],
                "NSPrivacyAccessedAPICategoryFileTimestamp": ["C617.1"],
                "NSPrivacyAccessedAPICategoryDiskSpace": ["E174.1"],
                "NSPrivacyAccessedAPICategorySystemBootTime": ["35F9.1"],
            ],
            "ModelDelivery": ["NSPrivacyAccessedAPICategoryUserDefaults": ["CA92.1"]],
            "ReaderFeature": ["NSPrivacyAccessedAPICategoryUserDefaults": ["CA92.1"]],
        ]
        for name in expected.keys.sorted() {
            let framework = directory.appendingPathComponent("\(name).framework", isDirectory: true)
            let file = framework.appendingPathComponent("PrivacyInfo.xcprivacy")
            try #require(FileManager.default.fileExists(atPath: file.path), "Missing manifest in embedded \(name).framework")
            let object = try PropertyListSerialization.propertyList(from: Data(contentsOf: file), format: nil)
            let manifest = try #require(object as? [String: Any])
            #expect(manifest["NSPrivacyTracking"] as? Bool == false)
            #expect((try #require(manifest["NSPrivacyTrackingDomains"] as? [String])).isEmpty)
            #expect((try #require(manifest["NSPrivacyCollectedDataTypes"] as? [[String: Any]])).isEmpty)
            let entries = try #require(manifest["NSPrivacyAccessedAPITypes"] as? [[String: Any]])
            var actual: [String: [String]] = [:]
            for entry in entries {
                let category = try #require(entry["NSPrivacyAccessedAPIType"] as? String)
                let reasons = try #require(entry["NSPrivacyAccessedAPITypeReasons"] as? [String])
                #expect(actual.updateValue(reasons, forKey: category) == nil)
            }
            #expect(actual == expected[name], "API declaration mismatch in \(name).framework")
        }
    }
}
