import Foundation
import XCTest

/// Opt-in, task-owned simulator only. The old app is built from the released
/// 1.0.1 source and installed first; the test runner targets the same bundle ID.
@MainActor
final class UpgradeStateUITests: XCTestCase {
    func testCreateLegacyReadingState() throws {
        try requirePhase("legacy")
        let app = launch(legacy: true)
        app.staticTexts["Text"].tap()
        open("The Nameless Source", in: app)
        let trial = app.buttons["trial-read"]
        XCTAssertTrue(trial.waitForExistence(timeout: 8))
        trial.tap()
        let bookmark = app.buttons["reader-bookmark"]
        XCTAssertTrue(bookmark.waitForExistence(timeout: 8))
        bookmark.tap()
        app.buttons["reader-next"].tap()
        app.buttons["reader-back"].tap()

        app.staticTexts["Bookmarks"].tap()
        XCTAssertTrue(app.staticTexts["The Nameless Source"].waitForExistence(timeout: 8))
        app.staticTexts["Me"].tap()
        XCTAssertTrue(app.staticTexts["1 / 81 read"].waitForExistence(timeout: 8))
        // Let the released SwiftData store flush on backgrounding. A forced
        // kill immediately after the last edit does not prove a durable seed.
        XCUIDevice.shared.press(.home)
    }

    func testPreserveReadingStateAcrossUpdateAndEditionSwitch() throws {
        try requirePhase("updated")
        let app = launch(legacy: false)
        let profile = app.buttons["reader-tab-profile"]
        let bookmarks = app.buttons["reader-tab-bookmarks"]
        profile.tap()
        XCTAssertTrue(app.staticTexts["1 / 81 read"].waitForExistence(timeout: 8))
        bookmarks.tap()
        open("The Nameless Source", in: app)
        assertUnlockedReader(app)
        app.buttons["reader-back"].tap()

        profile.tap()
        let settings = app.buttons["open-settings"]
        XCTAssertTrue(settings.waitForExistence(timeout: 8))
        settings.tap()
        let picker = app.buttons["settings-language"]
        XCTAssertTrue(picker.waitForExistence(timeout: 8))
        picker.tap()
        let german = app.buttons["Deutsch"]
        XCTAssertTrue(german.waitForExistence(timeout: 8))
        german.tap()
        let done = app.buttons["settings-done"]
        XCTAssertTrue(done.waitForExistence(timeout: 8))
        done.tap()
        bookmarks.tap()
        open("UI fixture de-DE 1", in: app)
        assertUnlockedReader(app)
        app.buttons["reader-next"].tap()
        XCTAssertTrue(app.buttons["trial-read"].waitForExistence(timeout: 8),
                      "A different canonical chapter must remain gated")
        app.buttons["reader-back"].tap()
        profile.tap()
        XCTAssertTrue(app.staticTexts["1 / 81 gelesen"].waitForExistence(timeout: 8))
        app.terminate()
    }

    func testBookmarkAndReadingProgressSurviveImmediateRelaunch() throws {
        try requirePhase("durability")
        let app = launch(legacy: false)
        app.buttons["reader-tab-contents"].tap()
        open("The Nameless Source", in: app)
        let trial = app.buttons["trial-read"]
        XCTAssertTrue(trial.waitForExistence(timeout: 8))
        trial.tap()
        let bookmark = app.buttons["reader-bookmark"]
        XCTAssertTrue(bookmark.waitForExistence(timeout: 8))
        bookmark.tap()
        app.buttons["reader-next"].tap()
        app.terminate()

        app.launch()
        let profile = app.buttons["reader-tab-profile"]
        XCTAssertTrue(profile.waitForExistence(timeout: 15))
        profile.tap()
        XCTAssertTrue(app.staticTexts["1 / 81 read"].waitForExistence(timeout: 8))
        app.buttons["reader-tab-bookmarks"].tap()
        open("The Nameless Source", in: app)
        assertUnlockedReader(app)
        app.terminate()
    }

    private func requirePhase(_ phase: String) throws {
        try XCTSkipUnless(ProcessInfo.processInfo.environment["CHANGDAO_UPGRADE_UI_PHASE"] == phase,
                          "Requires the isolated in-place update fixture")
        continueAfterFailure = false
    }

    private func launch(legacy: Bool) -> XCUIApplication {
        let app = XCUIApplication(bundleIdentifier: "com.rockhammerlabs.daodejing")
        app.launchArguments = ["skip-launch-animation", "-AppleLanguages", "(en)"]
        app.launch()
        let contents = legacy ? app.staticTexts["Text"] : app.buttons["reader-tab-contents"]
        XCTAssertTrue(contents.waitForExistence(timeout: 15))
        return app
    }

    private func open(_ title: String, in app: XCUIApplication) {
        let row = app.staticTexts[title]
        XCTAssertTrue(row.waitForExistence(timeout: 8))
        row.tap()
    }

    private func assertUnlockedReader(_ app: XCUIApplication) {
        XCTAssertTrue(app.buttons["reader-bookmark"].waitForExistence(timeout: 8))
        XCTAssertFalse(app.buttons["trial-read"].exists,
                       "An already redeemed chapter must not consume another free read")
    }
}
