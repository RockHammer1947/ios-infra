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
            app.staticTexts["Today"].waitForExistence(timeout: 20),
            "Today tab should be visible after launch"
        )
        XCTAssertTrue(app.staticTexts["Text"].waitForExistence(timeout: 5), "Text tab should be visible")

        // Open chapter 1 and land on the English reader.
        app.staticTexts["Text"].tap()
        let chapter = app.staticTexts["The Nameless Source"]
        XCTAssertTrue(chapter.waitForExistence(timeout: 10), "Chapter 1 should appear in the contents list")
        chapter.tap()

        XCTAssertTrue(
            app.staticTexts["Chapter 1"].waitForExistence(timeout: 10),
            "Reader should show the opened chapter header"
        )
    }
}
