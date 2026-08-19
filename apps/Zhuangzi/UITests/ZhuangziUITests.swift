import XCTest

final class ZhuangziUITests: XCTestCase {
    @MainActor
    func testPrimaryNavigationIsAvailable() {
        let app = XCUIApplication()
        app.launch()

        XCTAssertTrue(app.tabBars.buttons["Wander"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.tabBars.buttons["Stories"].exists)
        XCTAssertTrue(app.tabBars.buttons["Saved"].exists)
        XCTAssertTrue(app.tabBars.buttons["Settings"].exists)

        app.tabBars.buttons["Settings"].tap()
        let unlock = app.buttons.matching(
            NSPredicate(format: "label BEGINSWITH %@", "Unlock Full Zhuangzi")
        ).firstMatch
        XCTAssertTrue(unlock.waitForExistence(timeout: 3))
        XCTAssertTrue(app.buttons["Restore Purchases"].exists)
    }
}
