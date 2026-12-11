import Foundation
import XCTest

/// Uses an isolated simulator with a test-only staged content manifest and
/// inert catalogs. Never grant download consent or exercise a checkout.
@MainActor
final class RecordedEditionUITests: XCTestCase {
    override func setUpWithError() throws {
        try XCTSkipUnless(ProcessInfo.processInfo.environment["CHANGDAO_STAGED_EDITION_UI_TEST"] == "1",
                          "Requires the isolated multilingual UI fixture")
        continueAfterFailure = false
    }

    func testGerman() { verifyLocale("de-DE", title: "Audio vorbereiten", wifi: "Nur WLAN verwenden", cancel: "Nicht jetzt") }
    func testFrench() { verifyLocale("fr-FR", title: "Préparer l’audio", wifi: "Wi-Fi uniquement", cancel: "Pas maintenant") }
    func testSpanish() { verifyLocale("es-ES", title: "Preparar el audio", wifi: "Solo por wifi", cancel: "Ahora no") }
    func testItalian() { verifyLocale("it-IT", title: "Prepara l’audio", wifi: "Solo Wi-Fi", cancel: "Non ora") }
    func testEuropeanPortuguese() { verifyLocale("pt-PT", title: "Preparar áudio", wifi: "Apenas Wi-Fi", cancel: "Agora não") }
    func testBrazilianPortuguese() { verifyLocale("pt-BR", title: "Preparar áudio", wifi: "Somente Wi-Fi", cancel: "Agora não") }

    func testSwitchingLanguageKeepsSettingsOpen() {
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation", "-AppleLanguages", "(en)"]
        app.launch()
        let profile = app.buttons["reader-tab-profile"]
        XCTAssertTrue(profile.waitForExistence(timeout: 15))
        profile.tap()
        let settings = app.buttons["open-settings"]
        XCTAssertTrue(settings.waitForExistence(timeout: 10))
        settings.tap()
        let picker = app.buttons["settings-language"]
        XCTAssertTrue(picker.waitForExistence(timeout: 8))
        picker.tap()
        let german = app.buttons["Deutsch"]
        XCTAssertTrue(german.waitForExistence(timeout: 5))
        german.tap()
        let done = app.buttons["settings-done"]
        XCTAssertTrue(done.waitForExistence(timeout: 5), "A language change must not dismiss Settings")
        XCTAssertTrue(waitForLabel("Fertig", on: done), "Settings should immediately reflect the new locale")
        done.tap()
        XCTAssertTrue(settings.waitForExistence(timeout: 5), "Closing Settings should return to Profile")
        XCTAssertTrue(profile.isSelected, "The active tab should expose selected state")
    }

    private func verifyLocale(_ locale: String, title: String, wifi: String, cancel: String) {
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation", "-contentLanguage", locale]
        app.launchEnvironment["DAODEJING_UNLOCK_ALL"] = "1"
        app.launch()

        let listen = app.buttons["today-listen"]
        XCTAssertTrue(listen.waitForExistence(timeout: 15))
        listen.tap()
        let notNow = app.buttons["narration-not-now"]
        XCTAssertTrue(notNow.waitForExistence(timeout: 8), "Recorded narration must disclose download before starting")
        XCTAssertTrue(app.staticTexts[title].exists)
        XCTAssertEqual(notNow.label, cancel)
        XCTAssertEqual(app.buttons["narration-wifi-only"].label, wifi)
        XCTAssertTrue(app.buttons["narration-allow-cellular"].exists)
        let shot = XCTAttachment(screenshot: app.screenshot())
        shot.name = "\(locale)-diagnostic-consent"
        shot.lifetime = .keepAlways
        add(shot)

        if !notNow.isHittable { app.swipeUp() }
        XCTAssertTrue(notNow.isHittable, "Decline must be reachable")
        notNow.tap()
        expectation(for: NSPredicate(format: "exists == false"), evaluatedWith: notNow)
        waitForExpectations(timeout: 5)
        XCTAssertTrue(listen.isEnabled)
        let contents = app.buttons["reader-tab-contents"]
        contents.tap()
        let chapter = app.staticTexts["UI fixture \(locale) 1"]
        XCTAssertTrue(chapter.waitForExistence(timeout: 8), "Declining must keep the correct edition readable")
        XCTAssertTrue(contents.isSelected, "The active tab should expose selected state")
    }

    private func waitForLabel(_ label: String, on element: XCUIElement) -> Bool {
        XCTWaiter.wait(for: [XCTNSPredicateExpectation(predicate: NSPredicate(format: "label == %@", label),
                                                       object: element)], timeout: 6) == .completed
    }
}
