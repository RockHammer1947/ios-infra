import Foundation
import Testing
@testable import ProductContracts

@Suite("Product spec")
struct ProductSpecTests {
    @Test("Explicitly disabled analytics transport decodes")
    func disabledAnalyticsTransport() throws {
        let json = Self.json
            .replacingOccurrences(of: "\"transport\": \"unconfigured\"", with: "\"transport\": \"disabled\"")
            .replacingOccurrences(of: "\"enabledByDefault\": true", with: "\"enabledByDefault\": false")
        let spec = try JSONDecoder().decode(ProductSpec.self, from: Data(json.utf8))
        #expect(spec.analytics.transport == .disabled)
        #expect(spec.analytics.enabledByDefault == false)
    }

    @Test("Zhuangzi-shaped product spec decodes and validates")
    func decodes() throws {
        let spec = try JSONDecoder().decode(ProductSpec.self, from: Data(Self.json.utf8))
        let features: Set<FeatureID> = try [
            FeatureID(validating: "story-path"),
            FeatureID(validating: "parable-atlas"),
            FeatureID(validating: "voices-in-debate"),
        ]
        let grants: Set<AccessGrantID> = try [
            AccessGrantID(validating: "zhuangzi.free.butterfly-dream"),
            AccessGrantID(validating: "zhuangzi.free.cook-ding"),
            AccessGrantID(validating: "zhuangzi.free.useless-tree"),
            AccessGrantID(validating: "zhuangzi.free.happy-fish"),
            AccessGrantID(validating: "zhuangzi.free.frog-in-the-well"),
        ]

        #expect(spec.identity.displayName == "Zhuangzi: Taoist Stories")
        #expect(spec.narration.deliveryPolicy.activation == .afterUserConsent)
        #expect(spec.analytics.mode == .appScopedPseudonymous)
        #expect(spec.analytics.rawContentCollection == false)
        #expect(ProductSpecValidator.validate(
            spec,
            registeredFeatureIDs: features,
            knownGrantIDs: grants,
            expectedFreeGrantCount: 5
        ).isEmpty)
    }

    @Test("Unknown features and missing grants fail the build contract")
    func registryViolations() throws {
        let spec = try JSONDecoder().decode(ProductSpec.self, from: Data(Self.json.utf8))
        let violations = ProductSpecValidator.validate(
            spec,
            registeredFeatureIDs: [],
            knownGrantIDs: [],
            expectedFreeGrantCount: 5
        )

        #expect(try violations.contains(.unknownFeature(FeatureID(validating: "story-path"))))
        #expect(try violations.contains(.unknownGrant(AccessGrantID(validating: "zhuangzi.free.butterfly-dream"))))
    }

    private static let json = #"""
    {
      "schemaVersion": 1,
      "productId": "zhuangzi",
      "identity": {
        "displayName": "Zhuangzi: Taoist Stories",
        "iosBundleId": "com.rockhammerlabs.zhuangzi",
        "androidApplicationId": "com.rockhammerlabs.zhuangzi"
      },
      "storeSpec": "Store/store.json",
      "work": {
        "workId": "zhuangzi",
        "defaultLocale": "en-US",
        "contentManifest": "Content/manifest.json"
      },
      "experience": {
        "primaryJourney": "fable-exploration",
        "featureIds": ["story-path", "parable-atlas", "voices-in-debate"]
      },
      "narration": {
        "strategyId": "dialogue-aware",
        "resourcePacks": [{
          "id": "base-narration",
          "manifest": "RemoteModels/melo-en-fp32-v1.json",
          "required": true,
          "maxInstalledBytes": 200000000
        }],
        "deliveryPolicy": {
          "initialDisclosureRequired": true,
          "activation": "after-user-consent",
          "wifiPolicy": "continue-in-background",
          "cellularPolicy": "require-explicit-consent",
          "minimumFreeDiskHeadroomBytes": 500000000,
          "maxInstalledBytes": 250000000,
          "softSynthesisCacheBytes": 80000000,
          "maxSynthesisCacheBytes": 100000000
        }
      },
      "analytics": {
        "mode": "app-scoped-pseudonymous",
        "enabledByDefault": true,
        "rawContentCollection": false,
        "preciseLocationCollection": false,
        "accountIdentifierCollection": false,
        "deletionControl": "in-app",
        "transport": "unconfigured"
      },
      "commerce": {
        "entitlementId": "zhuangzi-full-access",
        "iosProductId": "com.rockhammerlabs.zhuangzi.fullaccess",
        "androidProductId": "zhuangzi_full_access",
        "appleFamilySharing": false,
        "freeAccessGrantIds": [
          "zhuangzi.free.butterfly-dream",
          "zhuangzi.free.cook-ding",
          "zhuangzi.free.useless-tree",
          "zhuangzi.free.happy-fish",
          "zhuangzi.free.frog-in-the-well"
        ]
      }
    }
    """#
}
