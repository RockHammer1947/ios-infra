import Foundation
import Testing
@testable import Audio

@Suite("Audio privacy manifest")
struct AudioPrivacyManifestTests {
    private func manifest() throws -> [String: Any] {
        // Resolve the shipped Audio framework, not this XCTest bundle or a
        // source-tree file that might never be copied into the app.
        let bundle = Bundle(for: BackgroundRemoteModelTransferDriver.self)
        try #require(bundle.bundleURL.lastPathComponent == "Audio.framework")
        let url = try #require(bundle.url(forResource: "PrivacyInfo", withExtension: "xcprivacy"))
        let object = try PropertyListSerialization.propertyList(from: Data(contentsOf: url), format: nil)
        return try #require(object as? [String: Any])
    }

    @Test("The shipped Audio framework declares its exact required-reason API uses")
    func frameworkDeclaresRequiredReasons() throws {
        let entries = try #require(try manifest()["NSPrivacyAccessedAPITypes"] as? [[String: Any]])
        let expected: [String: [String]] = [
            "NSPrivacyAccessedAPICategoryUserDefaults": ["CA92.1"],
            "NSPrivacyAccessedAPICategoryFileTimestamp": ["C617.1"],
            "NSPrivacyAccessedAPICategoryDiskSpace": ["E174.1"],
            "NSPrivacyAccessedAPICategorySystemBootTime": ["35F9.1"],
        ]
        #expect(entries.count == expected.count)
        var seen = Set<String>()
        for entry in entries {
            let category = try #require(entry["NSPrivacyAccessedAPIType"] as? String)
            let reasons = try #require(entry["NSPrivacyAccessedAPITypeReasons"] as? [String])
            #expect(seen.insert(category).inserted, "Duplicate categories can conceal a missing declaration")
            #expect(reasons == expected[category])
        }
        #expect(seen == Set(expected.keys))
    }

    @Test("The Audio framework declares no tracking or collected user data")
    func noTrackingOrCollectedData() throws {
        let value = try manifest()
        #expect(value["NSPrivacyTracking"] as? Bool == false)
        #expect((try #require(value["NSPrivacyTrackingDomains"] as? [String])).isEmpty)
        #expect((try #require(value["NSPrivacyCollectedDataTypes"] as? [[String: Any]])).isEmpty)
        #expect(Set(value.keys) == ["NSPrivacyTracking", "NSPrivacyTrackingDomains",
                                    "NSPrivacyCollectedDataTypes", "NSPrivacyAccessedAPITypes"])
    }
}
