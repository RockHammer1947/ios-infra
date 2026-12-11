import XCTest

final class ZhuangziUITests: XCTestCase {
    /// Actual English UI captures, using the same chapter-choice flow as readers.
    /// No entitlement override or simulated narration is used for these images.
    @MainActor
    func testEnglishLaunchScreenshots() {
        let app = XCUIApplication()
        app.launchArguments += ["-contentLanguage", "en"]
        app.launchEnvironment["ZHUANGZI_TEST_READ_SUITE"] = UUID().uuidString
        app.launch()
        func capture(_ name: String) {
            let attachment = XCTAttachment(screenshot: app.screenshot())
            attachment.name = name
            attachment.lifetime = .keepAlways
            add(attachment)
        }
        XCTAssertTrue(app.staticTexts["Read, reflect, listen"].waitForExistence(timeout: 5))
        capture("01-explore-en")
        app.tabBars.buttons["Chapters"].tap()
        XCTAssertTrue(app.staticTexts["Free and Easy Wandering"].firstMatch.waitForExistence(timeout: 5))
        capture("02-chapters-en")
        app.staticTexts["Free and Easy Wandering"].firstMatch.tap()
        let choice = app.buttons["zhuangzi.access.choose"]
        XCTAssertTrue(choice.waitForExistence(timeout: 5))
        capture("03-chapter-choice-en")
        choice.tap()
        XCTAssertTrue(app.buttons["Text"].waitForExistence(timeout: 5))
        XCTAssertFalse(app.tabBars.firstMatch.exists)
        capture("04-reading-text-en")
        app.buttons["Reflection"].tap()
        XCTAssertTrue(app.descendants(matching: .any)["zhuangzi.reader.reflection-body"].waitForExistence(timeout: 5))
        capture("05-reflection-en")
        app.buttons["Stories"].tap()
        let bird = app.buttons["zhuangzi.story.row.zhuangzi.chapter.01.story.2"]
        XCTAssertTrue(bird.waitForExistence(timeout: 5))
        capture("06-story-list-en")
        bird.tap()
        XCTAssertEqual(bird.value as? String, "Expanded")
        let secondStory = app.buttons["zhuangzi.story.row.zhuangzi.chapter.01.story.3"]
        let firstParagraph = app.staticTexts["zhuangzi.story.line.1.zhuangzi.chapter.01.story.2"]
        XCTAssertTrue(firstParagraph.waitForExistence(timeout: 5))
        XCTAssertGreaterThan(firstParagraph.frame.minY, bird.frame.maxY)
        if secondStory.isHittable { XCTAssertGreaterThanOrEqual(secondStory.frame.minY, firstParagraph.frame.maxY) }
        capture("07-story-expanded-en")
    }

    /// Runs the genuine download from a fresh install on the isolated QA device.
    @MainActor
    func testFirstListenRequiresConsentAndPlaysWhenReady() throws {
        let app = XCUIApplication()
        app.launchArguments += ["-contentLanguage", "en"]
        app.launchEnvironment["ZHUANGZI_TEST_READ_SUITE"] = UUID().uuidString
        app.launch()
        app.tabBars.buttons["Settings"].tap()
        let status = app.descendants(matching: .any)["zhuangzi.review.narrationStatus"].firstMatch
        for _ in 0..<4 where !status.exists { app.swipeUp() }
        XCTAssertTrue(status.exists)
        if status.value as? String == "Narration ready" {
            throw XCTSkip("Use the fresh consent simulator before narration is installed.")
        }
        XCTAssertEqual(status.value as? String, "Not prepared")
        app.tabBars.buttons["Chapters"].tap()
        app.staticTexts["Free and Easy Wandering"].firstMatch.tap()
        let choice = app.buttons["zhuangzi.access.choose"]
        XCTAssertTrue(choice.waitForExistence(timeout: 5))
        choice.tap()
        let listen = app.buttons["zhuangzi.reader.narration"]
        let disclosure = app.staticTexts["Prepare narration"]
        XCTAssertTrue(listen.waitForExistence(timeout: 5))
        XCTAssertFalse(disclosure.exists)
        XCTAssertFalse(app.staticTexts["Now reading"].exists)

        listen.tap()
        XCTAssertTrue(disclosure.waitForExistence(timeout: 5))
        let consentShot = XCTAttachment(screenshot: app.screenshot())
        consentShot.name = "08-narration-disclosure-en"
        consentShot.lifetime = .keepAlways
        add(consentShot)
        app.buttons["Not Now"].tap()
        XCTAssertTrue(disclosure.waitForNonExistence(timeout: 5))
        XCTAssertFalse(app.staticTexts["zhuangzi.reader.preparation-status"].exists)
        XCTAssertFalse(app.staticTexts["Now reading"].exists)

        listen.tap()
        let wifi = app.buttons["Prepare on Wi-Fi"]
        XCTAssertTrue(wifi.waitForExistence(timeout: 5))
        wifi.tap()
        let nowReading = app.staticTexts["Now reading"]
        XCTAssertTrue(nowReading.waitForExistence(timeout: 130))
        let playbackShot = XCTAttachment(screenshot: app.screenshot())
        playbackShot.name = "09-narration-playing-en"
        playbackShot.lifetime = .keepAlways
        add(playbackShot)

        let toggle = app.buttons["zhuangzi.reader.playback-toggle"]
        toggle.tap()
        XCTAssertTrue(app.staticTexts["Paused"].waitForExistence(timeout: 5))
        toggle.tap()
        XCTAssertTrue(nowReading.waitForExistence(timeout: 5))
        app.buttons["Reflection"].tap()
        XCTAssertTrue(nowReading.waitForNonExistence(timeout: 5))
        XCTAssertFalse(toggle.exists)
        XCTAssertTrue(app.descendants(matching: .any)["zhuangzi.reader.reflection-body"].exists)
    }

    @MainActor
    func testThreeChapterChoiceAndFourthChapterPaywall() {
        let app = XCUIApplication()
        app.launchArguments += ["-contentLanguage", "zh"]
        app.launchEnvironment["ZHUANGZI_TEST_READ_SUITE"] = UUID().uuidString
        app.launch()
        app.tabBars.buttons["篇章"].tap()
        for number in 1...3 {
            let row = app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", String(format: "%02d,", number))).firstMatch
            XCTAssertTrue(row.waitForExistence(timeout: 5))
            row.tap()
            let choice = app.buttons["zhuangzi.access.choose"]
            XCTAssertTrue(choice.waitForExistence(timeout: 5))
            choice.tap()
            XCTAssertTrue(app.buttons["原文"].waitForExistence(timeout: 5))
            app.navigationBars.buttons.element(boundBy: 0).tap()
        }
        let fourth = app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "04,")).firstMatch
        if !fourth.isHittable { app.swipeUp() }
        fourth.tap()
        XCTAssertTrue(app.buttons["恢复购买"].waitForExistence(timeout: 5))
        XCTAssertFalse(app.buttons["zhuangzi.access.choose"].exists)
        XCTAssertFalse(app.buttons["原文"].exists)
        app.navigationBars.buttons.element(boundBy: 0).tap()
        let first = app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "01,")).firstMatch
        for _ in 0..<3 where !first.isHittable { app.swipeDown() }
        first.tap()
        XCTAssertTrue(app.buttons["原文"].waitForExistence(timeout: 5))
        XCTAssertFalse(app.buttons["zhuangzi.access.choose"].exists)
    }

    @MainActor
    func testReadOneStoryAtItsEndAndUndoAfterRelaunch() {
        let app = XCUIApplication()
        app.launchArguments += ["-contentLanguage", "zh"]
        app.launchEnvironment["ZHUANGZI_TEST_READ_SUITE"] = UUID().uuidString
        func openList() {
            app.launch()
            app.tabBars.buttons["篇章"].tap()
            app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "01, 逍遥游")).firstMatch.tap()
            let choice = app.buttons["zhuangzi.access.choose"]
            if choice.waitForExistence(timeout: 2) { choice.tap() }
            app.buttons["故事提炼"].tap()
        }
        let bird = app.buttons["zhuangzi.story.row.zhuangzi.chapter.01.story.2"]
        let branch = app.buttons["zhuangzi.story.row.zhuangzi.chapter.01.story.3"]
        let footer = app.buttons["zhuangzi.read.zh.zhuangzi.chapter.01.story.2"]
        openList()
        XCTAssertEqual(bird.value as? String, "已收起")
        bird.tap()
        XCTAssertEqual(bird.value as? String, "已展开")
        for _ in 0..<8 where !footer.isHittable { app.swipeUp() }
        XCTAssertTrue(footer.isHittable)
        let done = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label == %@", "已读"), object: footer)
        XCTAssertEqual(XCTWaiter.wait(for: [done], timeout: 6), .completed)
        app.terminate()
        openList()
        XCTAssertEqual(bird.value as? String, "已收起，已读")
        XCTAssertEqual(branch.value as? String, "已收起")
        bird.tap()
        for _ in 0..<8 where !footer.isHittable { app.swipeUp() }
        footer.tap()
        let notReset = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label == %@", "已读"), object: footer)
        notReset.isInverted = true
        XCTAssertEqual(XCTWaiter.wait(for: [notReset], timeout: 3), .completed)
        app.terminate()
        openList()
        XCTAssertEqual(bird.value as? String, "已收起")
    }

    @MainActor
    func testReadAReadingLayerWithoutMarkingItsStories() {
        let app = XCUIApplication()
        app.launchArguments += ["-contentLanguage", "zh"]
        app.launchEnvironment["ZHUANGZI_TEST_READ_SUITE"] = UUID().uuidString
        app.launch()
        app.tabBars.buttons["篇章"].tap()
        app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "03, 养生主")).firstMatch.tap()
        let choice = app.buttons["zhuangzi.access.choose"]
        XCTAssertTrue(choice.waitForExistence(timeout: 5))
        choice.tap()
        app.buttons["解读"].tap()
        let footer = app.buttons["zhuangzi.read.zh.zhuangzi.chapter.03.insight"]
        for _ in 0..<16 where !footer.isHittable { app.swipeUp() }
        XCTAssertTrue(footer.isHittable)
        let read = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label == %@", "已读"), object: footer)
        XCTAssertEqual(XCTWaiter.wait(for: [read], timeout: 6), .completed)
        app.buttons["故事提炼"].tap()
        XCTAssertTrue(app.staticTexts["已读 0/3 则 · 点标题展开"].exists)
        XCTAssertEqual(app.buttons["zhuangzi.story.row.zhuangzi.chapter.03.story.1"].value as? String, "已收起")
    }

    @MainActor
    func testChineseCookDingStoryAndWisdom() {
        let app = XCUIApplication()
        app.launchArguments += ["-contentLanguage", "zh"]
        app.launchEnvironment["ZHUANGZI_TEST_READ_SUITE"] = UUID().uuidString
        app.launch()
        app.tabBars.buttons["篇章"].tap()
        let chapter = app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "03, 养生主")).firstMatch
        XCTAssertTrue(chapter.waitForExistence(timeout: 6))
        chapter.tap()
        app.buttons["故事提炼"].tap()
        let ding = app.buttons["zhuangzi.story.row.zhuangzi.chapter.03.story.1"]
        let pheasant = app.buttons["zhuangzi.story.row.zhuangzi.chapter.03.story.2"]
        let summary = app.staticTexts["zhuangzi.story.wisdom.zhuangzi.chapter.03.story.1"]
        XCTAssertTrue(ding.waitForExistence(timeout: 5))
        XCTAssertTrue(pheasant.isHittable)
        XCTAssertFalse(summary.exists)
        ding.tap()
        for _ in 0 ..< 8 where !summary.isHittable { app.swipeUp() }
        XCTAssertTrue(summary.isHittable)
        for _ in 0 ..< 6 where !pheasant.isHittable { app.swipeUp() }
        pheasant.tap()
        XCTAssertFalse(summary.exists)
        XCTAssertEqual(pheasant.value as? String, "已展开")
        app.buttons["白话"].tap()
        app.buttons["故事提炼"].tap()
        XCTAssertEqual(pheasant.value as? String, "已展开")
        pheasant.tap()
        XCTAssertEqual(pheasant.value as? String, "已收起")
    }

    @MainActor
    func testEnglishStoryStartsNarrationAndSwitchStopsIt() {
        let app = XCUIApplication()
        app.launchEnvironment["ZHUANGZI_TEST_READ_SUITE"] = UUID().uuidString
        app.launchArguments += ["-contentLanguage", "en"]
        app.launch()
        app.tabBars.buttons["Chapters"].tap()
        app.staticTexts["Free and Easy Wandering"].firstMatch.tap()
        app.buttons["Stories"].tap()
        let bird = app.buttons["zhuangzi.story.row.zhuangzi.chapter.01.story.2"]
        let branch = app.buttons["zhuangzi.story.row.zhuangzi.chapter.01.story.3"]
        XCTAssertTrue(bird.waitForExistence(timeout: 5))
        bird.tap()
        app.buttons["zhuangzi.story.listen.zhuangzi.chapter.01.story.2"].tap()
        XCTAssertTrue(app.staticTexts["Now reading"].waitForExistence(timeout: 50))
        for _ in 0 ..< 8 where !branch.isHittable { app.swipeUp() }
        branch.tap()
        XCTAssertTrue(app.staticTexts["Now reading"].waitForNonExistence(timeout: 5))
        let nextListen = app.buttons["zhuangzi.story.listen.zhuangzi.chapter.01.story.3"]
        XCTAssertTrue(nextListen.waitForExistence(timeout: 5))
        nextListen.tap()
        XCTAssertTrue(app.staticTexts["Now reading"].waitForExistence(timeout: 50))
        app.buttons["Reflection"].tap()
        XCTAssertTrue(app.staticTexts["Now reading"].waitForNonExistence(timeout: 5))
    }

    @MainActor
    func testPreviousAndNextMoveBetweenChapters() {
        let app = XCUIApplication()
        app.launchArguments += ["-contentLanguage", "zh"]
        app.launch()

        XCTAssertTrue(app.tabBars.buttons["篇章"].waitForExistence(timeout: 5))
        app.tabBars.buttons["篇章"].tap()
        let openingChapter = app.buttons.matching(
            NSPredicate(format: "label BEGINSWITH %@", "01, 逍遥游")
        ).firstMatch
        XCTAssertTrue(openingChapter.waitForExistence(timeout: 3))
        openingChapter.tap()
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
        app.launchArguments += ["-contentLanguage", "zh"]
        app.launch()

        XCTAssertTrue(app.tabBars.buttons["漫游"].waitForExistence(timeout: 5))
        app.staticTexts["内篇"].firstMatch.tap()

        XCTAssertTrue(app.staticTexts["三十三篇"].waitForExistence(timeout: 3))
        let openingChapter = app.buttons.matching(
            NSPredicate(format: "label BEGINSWITH %@", "01, 逍遥游")
        ).firstMatch
        XCTAssertTrue(openingChapter.waitForExistence(timeout: 3))
        openingChapter.tap()

        XCTAssertTrue(app.staticTexts["第 1 篇"].waitForExistence(timeout: 3))
        XCTAssertTrue(app.buttons["白话"].exists)
        XCTAssertTrue(app.buttons["原文"].exists)
        XCTAssertTrue(app.buttons["解读"].exists)

        app.buttons["解读"].tap()
        XCTAssertTrue(app.descendants(matching: .any)["zhuangzi.reader.insight-body"].waitForExistence(timeout: 3))
        XCTAssertFalse(app.staticTexts["本篇解读"].exists)
        let commentaryOpening = app.staticTexts.matching(
            NSPredicate(format: "label BEGINSWITH %@", "《逍遥游》开头，鲲鹏一下把人的眼界")
        ).firstMatch
        XCTAssertTrue(commentaryOpening.waitForExistence(timeout: 3))
    }

    @MainActor
    func testEqualityOfThingsChineseReviewLayersAreAvailable() {
        let app = XCUIApplication()
        app.launchArguments += ["-contentLanguage", "zh"]
        app.launch()

        XCTAssertTrue(app.tabBars.buttons["篇章"].waitForExistence(timeout: 5))
        app.tabBars.buttons["篇章"].tap()
        let chapter = app.buttons.matching(
            NSPredicate(format: "label BEGINSWITH %@", "02, 齐物论")
        ).firstMatch
        XCTAssertTrue(chapter.waitForExistence(timeout: 3))
        chapter.tap()

        XCTAssertTrue(app.staticTexts["第 2 篇"].waitForExistence(timeout: 3))
        app.buttons["白话"].tap()
        XCTAssertTrue(app.staticTexts.matching(
            NSPredicate(format: "label BEGINSWITH %@", "南郭子綦靠着几案坐着")
        ).firstMatch.waitForExistence(timeout: 3))

        app.buttons["解读"].tap()
        XCTAssertTrue(app.staticTexts.matching(
            NSPredicate(format: "label BEGINSWITH %@", "《齐物论》的“齐”")
        ).firstMatch.waitForExistence(timeout: 3))
    }

    @MainActor
    func testNourishingLifeChineseReviewLayersAreAvailable() {
        let app = XCUIApplication()
        app.launchArguments += ["-contentLanguage", "zh"]
        app.launch()

        XCTAssertTrue(app.tabBars.buttons["篇章"].waitForExistence(timeout: 5))
        app.tabBars.buttons["篇章"].tap()
        let chapter = app.buttons.matching(
            NSPredicate(format: "label BEGINSWITH %@", "03, 养生主")
        ).firstMatch
        XCTAssertTrue(chapter.waitForExistence(timeout: 3))
        chapter.tap()

        XCTAssertTrue(app.staticTexts["第 3 篇"].waitForExistence(timeout: 3))
        app.buttons["白话"].tap()
        XCTAssertTrue(app.staticTexts.matching(
            NSPredicate(format: "label BEGINSWITH %@", "人的生命有尽头")
        ).firstMatch.waitForExistence(timeout: 3))

        app.buttons["解读"].tap()
        XCTAssertTrue(app.staticTexts.matching(
            NSPredicate(format: "label BEGINSWITH %@", "《养生主》不讲食补")
        ).firstMatch.waitForExistence(timeout: 3))
    }

    @MainActor
    func testChineseReviewNavigationAndContentAreAvailable() {
        let app = XCUIApplication()
        app.launchArguments += ["-contentLanguage", "zh"]
        app.launch()

        XCTAssertTrue(app.tabBars.buttons["漫游"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.tabBars.buttons["篇章"].exists)
        XCTAssertTrue(app.tabBars.buttons["书签"].exists)
        XCTAssertTrue(app.tabBars.buttons["设置"].exists)
        XCTAssertTrue(app.staticTexts["读故事，也读其中的智慧"].exists)
        XCTAssertTrue(app.staticTexts["全书三十三篇"].exists)

        app.tabBars.buttons["篇章"].tap()
        XCTAssertTrue(app.staticTexts["三十三篇"].waitForExistence(timeout: 3))
        XCTAssertTrue(app.staticTexts["逍遥游"].firstMatch.exists)

        app.staticTexts["逍遥游"].firstMatch.tap()
        XCTAssertTrue(app.staticTexts["第 1 篇"].waitForExistence(timeout: 3))
        XCTAssertTrue(app.buttons["白话"].exists)
        XCTAssertTrue(app.buttons["原文"].exists)
        XCTAssertTrue(app.buttons["解读"].exists)

        app.buttons["原文"].tap()
        let opening = app.staticTexts.matching(
            NSPredicate(format: "label BEGINSWITH %@", "北冥有鱼")
        ).firstMatch
        XCTAssertTrue(opening.waitForExistence(timeout: 3))

        app.tabBars.buttons["设置"].tap()
        XCTAssertTrue(app.descendants(matching: .any)["zhuangzi.settings.language"].waitForExistence(timeout: 3))
        XCTAssertTrue(app.staticTexts["中文朗读"].exists)
    }

    @MainActor
    func testEnglishEditionAndNarrationAreAvailable() {
        let app = XCUIApplication()
        app.launchArguments += ["-contentLanguage", "en"]
        app.launch()

        XCTAssertTrue(app.tabBars.buttons["Explore"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.staticTexts["Read, reflect, listen"].exists)
        XCTAssertTrue(app.staticTexts["Free and Easy Wandering"].firstMatch.exists)

        app.tabBars.buttons["Chapters"].tap()
        app.staticTexts["Free and Easy Wandering"].firstMatch.tap()

        XCTAssertTrue(app.staticTexts["Chapter 1"].waitForExistence(timeout: 3))
        XCTAssertFalse(app.tabBars.firstMatch.exists)
        XCTAssertTrue(app.buttons["Text"].exists)
        XCTAssertFalse(app.buttons["Plain English"].exists)
        XCTAssertTrue(app.buttons["Reflection"].exists)
        let narration = app.descendants(matching: .any)["zhuangzi.reader.narration"]
        XCTAssertTrue(narration.exists)
        XCTAssertLessThan(narration.frame.width, 70)
        XCTAssertLessThan(narration.frame.height, 70)
        narration.tap()
        XCTAssertTrue(app.staticTexts["Now reading"].waitForExistence(timeout: 45))

        app.swipeUp()
        app.swipeUp()
        XCTAssertFalse(app.staticTexts["Free and Easy Wandering"].firstMatch.isHittable)
        XCTAssertTrue(app.buttons["Text"].isHittable)
        XCTAssertTrue(app.buttons["Reflection"].isHittable)

        app.buttons["Reflection"].tap()
        XCTAssertTrue(app.descendants(matching: .any)["zhuangzi.reader.reflection-body"].waitForExistence(timeout: 3))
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
