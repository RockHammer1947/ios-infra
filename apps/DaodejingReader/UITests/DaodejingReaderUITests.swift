import XCTest

@MainActor
final class DaodejingReaderUITests: XCTestCase {
    override func setUp() {
        super.setUp()
        continueAfterFailure = false
    }

    func testLaunchButtonIsImmediatelyAvailable() {
        let app = XCUIApplication()
        app.launch()

        let beginButton = app.buttons["launch-enter"]
        XCTAssertTrue(
            beginButton.waitForExistence(timeout: 1),
            "Begin should be present without waiting for a fade-in"
        )
        XCTAssertTrue(beginButton.isHittable, "Begin should be actionable as soon as the launch view appears")
    }

    /// One launch covers the whole navigation smoke flow. The simulator can
    /// drop a background assertion on a cold app launch, so we keep this flow
    /// to one launch and lean on generous settle timeouts; genuine flakes are
    /// retried at the `scan` layer.
    func testLaunchTabsAndOpenChapter() {
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation"]
        app.launch()

        // Tabs are visible on launch.
        XCTAssertTrue(
            app.buttons["reader-tab-today"].waitForExistence(timeout: 20),
            "Today tab should be visible after launch"
        )
        XCTAssertEqual(app.buttons["reader-tab-today"].label, "Today")
        XCTAssertTrue(app.buttons["reader-tab-contents"].waitForExistence(timeout: 5), "Text tab should be visible")

        // Open chapter 1 and land on the English reader.
        app.buttons["reader-tab-contents"].tap()
        let chapter = app.staticTexts["The Nameless Source"]
        XCTAssertTrue(chapter.waitForExistence(timeout: 10), "Chapter 1 should appear in the contents list")
        chapter.tap()

        XCTAssertTrue(
            app.staticTexts["Chapter 1"].waitForExistence(timeout: 10),
            "Reader should show the opened chapter header"
        )
    }

    func testSettingsOffersRestoreBeforeOpeningAChapter() {
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation", "-contentLanguage", "en"]
        app.launch()
        let me = app.buttons["reader-tab-profile"]
        XCTAssertTrue(me.waitForExistence(timeout: 15))
        me.tap()
        let settings = app.buttons["open-settings"]
        XCTAssertTrue(settings.waitForExistence(timeout: 8))
        settings.tap()
        let restore = app.buttons["restore-purchases"]
        XCTAssertTrue(restore.waitForExistence(timeout: 5), "Restore must be discoverable without visiting a locked chapter")
        XCTAssertTrue(restore.isHittable)
        XCTAssertTrue(restore.isEnabled, "Restore must not depend on the StoreKit product catalog being loaded")
        XCTAssertEqual(restore.label, "Restore Purchases")
    }

    /// This fixture unlocks reading locally, never buys or authorizes a download.
    /// Run on a dedicated simulator without a prepared English voice.
    func testTodayListenRequestsConsentAndCanBeCancelled() {
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation", "-contentLanguage", "en"]
        app.launchEnvironment["DAODEJING_UNLOCK_ALL"] = "1"
        app.launch()

        let listen = app.buttons["today-listen"]
        XCTAssertTrue(listen.waitForExistence(timeout: 15))
        listen.tap()
        let notNow = app.buttons["narration-not-now"]
        XCTAssertTrue(notNow.waitForExistence(timeout: 10), "Today must expose the first-download consent sheet")
        XCTAssertTrue(app.buttons["narration-wifi-only"].exists)
        XCTAssertTrue(app.buttons["narration-allow-cellular"].exists)
        let consent = XCTAttachment(screenshot: app.screenshot())
        consent.name = "today-narration-consent"
        consent.lifetime = .keepAlways
        add(consent)
        notNow.tap()
        expectation(for: NSPredicate(format: "exists == false"), evaluatedWith: notNow)
        waitForExpectations(timeout: 5)

        XCTAssertTrue(listen.isEnabled, "Declining must not leave an unresponsive preparing button")
        listen.tap()
        XCTAssertTrue(notNow.waitForExistence(timeout: 5), "A new tap must be able to ask again")
        notNow.tap()
        app.buttons["reader-tab-contents"].tap()
        let chapter = app.staticTexts["The Nameless Source"]
        XCTAssertTrue(chapter.waitForExistence(timeout: 10))
        chapter.tap()
        XCTAssertTrue(app.staticTexts["Chapter 1"].waitForExistence(timeout: 5), "Reading stays available after declining narration")
    }
}
