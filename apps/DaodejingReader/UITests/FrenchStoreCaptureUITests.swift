import XCTest

/// Collects local review artwork from a French-first simulator fixture.
/// Does not purchase, download narration, or approve the content for release.
@MainActor
final class FrenchStoreCaptureUITests: XCTestCase {
    func testCaptureFrenchStoreScreens() throws {
        #if !targetEnvironment(simulator)
        throw XCTSkip("Captures are simulator-only")
        #else
        try XCTSkipUnless(ProcessInfo.processInfo.environment["CHANGDAO_FRENCH_STORE_CAPTURE"] == "1",
                          "Requires the dedicated French-first capture simulator")
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation", "-contentLanguage", "fr-FR", "-theme", "dark"]
        // Capture the reader, not the trial paywall. Keep this on the isolated simulator.
        app.launchEnvironment["DAODEJING_UNLOCK_ALL"] = "1"
        app.launch()

        let contents = app.buttons["reader-tab-contents"]
        XCTAssertTrue(contents.waitForExistence(timeout: 15))
        XCTAssertFalse(app.staticTexts["listening-qa-banner"].exists, "Use the release-layout fixture")
        contents.tap()
        let first = app.staticTexts["La porte de l'invisible"]
        XCTAssertTrue(first.waitForExistence(timeout: 8))
        XCTAssertTrue(app.staticTexts["Les contraires se répondent"].exists)
        capture(app, "fr-store-03-contents")

        first.tap()
        let text = app.buttons["Texte"]
        let reflection = app.buttons["Réflexion"]
        XCTAssertTrue(text.waitForExistence(timeout: 8))
        XCTAssertTrue(reflection.exists)
        XCTAssertTrue(app.buttons["reader-listen"].exists)
        XCTAssertFalse(app.buttons["trial-read"].exists)
        capture(app, "fr-store-01-text")

        reflection.tap()
        XCTAssertTrue(app.staticTexts["Commencer sans tout définir"].waitForExistence(timeout: 8))
        capture(app, "fr-store-02-reflection")

        app.buttons["reader-back"].tap()
        let bookmarks = app.buttons["reader-tab-bookmarks"]
        bookmarks.tap()
        if !first.exists {
            contents.tap()
            first.tap()
            let bookmark = app.buttons["reader-bookmark"]
            XCTAssertTrue(bookmark.waitForExistence(timeout: 5))
            bookmark.tap()
            app.buttons["reader-back"].tap()
            bookmarks.tap()
        }
        XCTAssertTrue(first.waitForExistence(timeout: 8))
        capture(app, "fr-store-05-bookmarks")

        app.terminate()
        app.launchEnvironment["DAODEJING_UNLOCK_ALL"] = "0"
        app.launch()
        contents.tap()
        let second = app.staticTexts["Les contraires se répondent"]
        XCTAssertTrue(second.waitForExistence(timeout: 8))
        second.tap()
        let trial = app.buttons["trial-read"]
        XCTAssertTrue(trial.waitForExistence(timeout: 8))
        XCTAssertEqual(trial.label, "Lire ce chapitre")
        XCTAssertTrue(app.buttons["restore-purchases"].exists)
        capture(app, "fr-store-06-five-free")
        #endif
    }

    private func capture(_ app: XCUIApplication, _ name: String) {
        let attachment = XCTAttachment(screenshot: app.screenshot())
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}
