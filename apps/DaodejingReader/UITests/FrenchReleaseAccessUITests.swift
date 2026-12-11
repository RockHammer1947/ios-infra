import XCTest

/// Runs against the isolated two-edition, full-catalog simulator fixture.
/// Never accepts a download or taps StoreKit purchase/restore.
@MainActor
final class FrenchReleaseAccessUITests: XCTestCase {
    override func setUpWithError() throws {
        try XCTSkipUnless(ProcessInfo.processInfo.environment["CHANGDAO_FRENCH_ACCESS_UI_TEST"] == "1",
                          "Requires the isolated French-first full-catalog fixture")
        continueAfterFailure = false
    }

    func testOnlyFrenchIsAddedAndOneTrialAppliesToBothEditions() throws {
        let app = launch(language: "de-DE", unlocked: false)
        let contents = app.buttons["reader-tab-contents"]
        contents.tap()
        open("The Nameless Source", in: app)
        let read = app.buttons["trial-read"]
        XCTAssertTrue(read.waitForExistence(timeout: 8), "An excluded system locale falls back to English")
        XCTAssertTrue(app.buttons["restore-purchases"].exists)
        read.tap()
        XCTAssertTrue(app.buttons["reader-bookmark"].waitForExistence(timeout: 8))
        app.buttons["reader-back"].tap()

        let done = showSettings(app)
        let picker = app.buttons["settings-language"]
        XCTAssertTrue(picker.waitForExistence(timeout: 8))
        picker.tap()
        let french = app.buttons["Français"]
        XCTAssertTrue(french.waitForExistence(timeout: 8))
        XCTAssertTrue(app.buttons["English"].exists)
        for excluded in ["Deutsch", "Español", "Italiano", "Português (Portugal)", "Português (Brasil)", "中文"] {
            XCTAssertFalse(app.buttons[excluded].exists)
        }
        french.tap()
        XCTAssertTrue(done.waitForExistence(timeout: 8))
        XCTAssertTrue(waitForLabel("Terminé", on: done))
        XCTAssertTrue(app.buttons["restore-purchases"].exists)
        try verifyPreparation(for: 1, in: app)
        done.tap()
        contents.tap()
        open("La porte de l'invisible", in: app)
        XCTAssertTrue(app.buttons["reader-bookmark"].waitForExistence(timeout: 8))
        XCTAssertFalse(read.exists, "English chapter one already consumed the shared trial")
        app.buttons["reader-next"].tap()
        XCTAssertTrue(read.waitForExistence(timeout: 8), "The next canonical chapter must still require a free read")
        XCTAssertEqual(read.label, "Lire ce chapitre")
        XCTAssertTrue(app.buttons["restore-purchases"].exists)
    }

    func testFullAccessUIPlansAllFrenchChaptersWithoutCheckout() throws {
        let app = launch(language: "fr-FR", unlocked: true)
        let done = showSettings(app)
        XCTAssertTrue(waitForLabel("Terminé", on: done))
        try verifyPreparation(for: 81, in: app)
        done.tap()
        app.buttons["reader-tab-contents"].tap()
        open("Les contraires se répondent", in: app)
        XCTAssertTrue(app.buttons["reader-bookmark"].waitForExistence(timeout: 8))
        XCTAssertFalse(app.buttons["trial-read"].exists)
    }

    private func launch(language: String, unlocked: Bool) -> XCUIApplication {
        let app = XCUIApplication()
        // Do not override contentLanguage in the argument domain: that takes
        // priority over the persistent setting the picker is trying to change.
        app.launchArguments = ["skip-launch-animation", "-AppleLanguages", "(\(language))"]
        if unlocked { app.launchArguments += ["-contentLanguage", "fr-FR"] }
        app.launchEnvironment["DAODEJING_UNLOCK_ALL"] = unlocked ? "1" : "0"
        app.launch()
        XCTAssertTrue(app.buttons["reader-tab-contents"].waitForExistence(timeout: 15))
        XCTAssertFalse(app.staticTexts["listening-qa-banner"].exists, "Review-only access must not be active")
        return app
    }

    private func showSettings(_ app: XCUIApplication) -> XCUIElement {
        app.buttons["reader-tab-profile"].tap()
        let settings = app.buttons["open-settings"]
        XCTAssertTrue(settings.waitForExistence(timeout: 8))
        settings.tap()
        return app.buttons["settings-done"]
    }

    private func open(_ title: String, in app: XCUIApplication) {
        let row = app.staticTexts[title]
        XCTAssertTrue(row.waitForExistence(timeout: 8))
        row.tap()
    }

    private func verifyPreparation(for count: Int, in app: XCUIApplication) throws {
        let prepare = app.buttons["settings-prepare-narration"]
        for _ in 0..<3 where !prepare.isHittable { app.scrollViews.firstMatch.swipeUp() }
        XCTAssertTrue(prepare.isHittable)
        prepare.tap()
        let unit = count == 1 ? "chapitre" : "chapitres"
        let detail = app.staticTexts.matching(NSPredicate(format: "label BEGINSWITH %@",
                                                          "Préparez \(count) \(unit) en ")).firstMatch
        XCTAssertTrue(detail.waitForExistence(timeout: 8))
        XCTAssertTrue(detail.label.contains("Aucune autre langue"))
        let wifi = app.buttons["narration-wifi-only"]
        XCTAssertTrue(wifi.exists)
        XCTAssertTrue(app.buttons["narration-allow-cellular"].exists)
        let cancel = app.buttons["narration-not-now"]
        if !cancel.isHittable { app.swipeUp() }
        XCTAssertTrue(cancel.isHittable)
        cancel.tap()
        XCTAssertEqual(XCTWaiter.wait(for: [XCTNSPredicateExpectation(predicate: NSPredicate(format: "exists == false"),
                                                                       object: cancel)], timeout: 8), .completed)
    }

    private func waitForLabel(_ label: String, on element: XCUIElement) -> Bool {
        XCTWaiter.wait(for: [XCTNSPredicateExpectation(predicate: NSPredicate(format: "label == %@", label),
                                                       object: element)], timeout: 8) == .completed
    }
}
