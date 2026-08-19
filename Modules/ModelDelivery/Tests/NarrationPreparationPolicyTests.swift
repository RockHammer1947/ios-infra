// swiftlint:disable force_try
import Foundation
import ProductContracts
import Testing
@testable import ModelDelivery

@Suite("Narration preparation consent")
struct NarrationPreparationPolicyTests {
    private let key = NarrationConsentKey(
        resourcePackID: try! ResourcePackID(validating: "base-narration"),
        modelRelease: "melo-en-fp32-v1",
        installedSize: 175_420_465
    )

    @Test("Launch never downloads or re-prompts before consent")
    func launchIsIdle() {
        #expect(NarrationPreparationPolicy.action(
            consent: .notDecided,
            trigger: .appLaunch,
            network: .wifi,
            isReady: false
        ) == .idle)
        #expect(NarrationPreparationPolicy.action(
            consent: .deferred,
            trigger: .appLaunch,
            network: .wifi,
            isReady: false
        ) == .idle)
    }

    @Test("Explicit preparation intent discloses on both Wi-Fi and cellular")
    func explicitIntentDiscloses() {
        for network in [NarrationNetwork.wifi, .cellular] {
            #expect(NarrationPreparationPolicy.action(
                consent: .notDecided,
                trigger: .listenIntent,
                network: network,
                isReady: false
            ) == .showInitialDisclosure)
        }
    }

    @Test("Wi-Fi consent pauses when the route becomes cellular")
    func wifiDoesNotAuthorizeCellular() {
        #expect(NarrationPreparationPolicy.action(
            consent: .wifiApproved,
            trigger: .resume,
            network: .wifi,
            isReady: false
        ) == .startOrResume)
        #expect(NarrationPreparationPolicy.action(
            consent: .wifiApproved,
            trigger: .resume,
            network: .cellular,
            isReady: false
        ) == .pauseForCellularConsent)
    }

    @Test("Consent is scoped to pack, release, and installed size")
    func consentKeyChanges() {
        let changedRelease = NarrationConsentKey(
            resourcePackID: key.resourcePackID,
            modelRelease: "melo-en-fp32-v2",
            installedSize: key.installedSize
        )
        let changedSize = NarrationConsentKey(
            resourcePackID: key.resourcePackID,
            modelRelease: key.modelRelease,
            installedSize: key.installedSize + 1
        )

        #expect(key != changedRelease)
        #expect(key != changedSize)
    }

    @Test("Pending narration expires and only explicit listen creates it")
    func pendingNarrationTTL() {
        let now = Date(timeIntervalSince1970: 1000)
        let pending = PendingNarrationRequest.fromExplicitListen(
            productID: try! ProductID(validating: "zhuangzi"),
            unitID: try! UnitID(validating: "zhuangzi.chapter.02"),
            sectionID: try! SectionID(validating: "zhuangzi.chapter.02.section.butterfly-dream"),
            mode: .narration,
            styleID: "single-narrator",
            createdAt: now
        )

        #expect(pending.isValid(at: now.addingTimeInterval(1799)))
        #expect(!pending.isValid(at: now.addingTimeInterval(1801)))
    }
}

// swiftlint:enable force_try
