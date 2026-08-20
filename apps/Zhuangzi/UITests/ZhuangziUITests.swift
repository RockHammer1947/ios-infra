import XCTest

final class ZhuangziUITests: XCTestCase {
    @MainActor
    func testPreviousAndNextMoveBetweenChapters() {
        let app = XCUIApplication()
        app.launch()

        XCTAssertTrue(app.tabBars.buttons["篇章"].waitForExistence(timeout: 5))
        app.tabBars.buttons["篇章"].tap()
        app.staticTexts["逍遥游"].firstMatch.tap()
        XCTAssertTrue(app.staticTexts["第 1 篇"].waitForExistence(timeout: 3))

        scrollToButton(named: "下一篇", in: app)
        app.buttons["下一篇"].tap()
        XCTAssertTrue(app.staticTexts["第 2 篇"].waitForExistence(timeout: 3))
        XCTAssertTrue(app.staticTexts["齐物论"].exists)

        scrollToButton(named: "上一篇", in: app)
        app.buttons["上一篇"].tap()
        XCTAssertTrue(app.staticTexts["第 1 篇"].waitForExistence(timeout: 3))
        XCTAssertTrue(app.staticTexts["逍遥游"].exists)
    }

    @MainActor
    func testOpeningChapterFromWanderDivisionShowsReader() {
        let app = XCUIApplication()
        app.launch()

        XCTAssertTrue(app.tabBars.buttons["漫游"].waitForExistence(timeout: 5))
        app.staticTexts["内篇"].firstMatch.tap()

        XCTAssertTrue(app.staticTexts["三十三篇"].waitForExistence(timeout: 3))
        app.staticTexts["逍遥游"].firstMatch.tap()

        XCTAssertTrue(app.staticTexts["第 1 篇"].waitForExistence(timeout: 3))
        XCTAssertTrue(app.buttons["导读"].exists)
        XCTAssertTrue(app.buttons["原文"].exists)
        XCTAssertTrue(app.buttons["解读"].exists)

        app.buttons["解读"].tap()
        let commentaryOpening = app.staticTexts.matching(
            NSPredicate(format: "label BEGINSWITH %@", "《逍遥游》一开篇就把日常尺度撤掉了")
        ).firstMatch
        XCTAssertTrue(commentaryOpening.waitForExistence(timeout: 3))
    }

    @MainActor
    func testChineseReviewNavigationAndContentAreAvailable() {
        let app = XCUIApplication()
        app.launch()

        XCTAssertTrue(app.tabBars.buttons["漫游"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.tabBars.buttons["篇章"].exists)
        XCTAssertTrue(app.tabBars.buttons["书签"].exists)
        XCTAssertTrue(app.tabBars.buttons["设置"].exists)
        XCTAssertTrue(app.staticTexts["中文母稿审阅版"].exists)
        XCTAssertTrue(app.staticTexts["全书三十三篇"].exists)

        app.tabBars.buttons["篇章"].tap()
        XCTAssertTrue(app.staticTexts["三十三篇"].waitForExistence(timeout: 3))
        XCTAssertTrue(app.staticTexts["逍遥游"].firstMatch.exists)

        app.staticTexts["逍遥游"].firstMatch.tap()
        XCTAssertTrue(app.staticTexts["第 1 篇"].waitForExistence(timeout: 3))
        XCTAssertTrue(app.buttons["导读"].exists)
        XCTAssertTrue(app.buttons["原文"].exists)
        XCTAssertTrue(app.buttons["解读"].exists)

        app.buttons["原文"].tap()
        let opening = app.staticTexts.matching(
            NSPredicate(format: "label BEGINSWITH %@", "北冥有鱼")
        ).firstMatch
        XCTAssertTrue(opening.waitForExistence(timeout: 3))

        app.tabBars.buttons["设置"].tap()
        XCTAssertTrue(app.descendants(matching: .any)["zhuangzi.review.contentStatus"].waitForExistence(timeout: 3))
        XCTAssertTrue(app.descendants(matching: .any)["zhuangzi.review.languageStatus"].exists)
        XCTAssertTrue(app.descendants(matching: .any)["zhuangzi.review.narrationStatus"].exists)
    }

    @MainActor
    private func scrollToButton(named label: String, in app: XCUIApplication) {
        let button = app.buttons[label]
        for _ in 0 ..< 12 where !button.isHittable {
            app.swipeUp()
        }
        XCTAssertTrue(button.isHittable)
    }
}
