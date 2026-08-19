import XCTest

/// Walks the app and attaches a screenshot of every key screen. The Screenshots
/// workflow extracts these from the .xcresult with xcparse.
@MainActor
final class ScreenshotTests: XCTestCase {
    override func setUp() {
        super.setUp()
        // Best-effort: keep capturing later screens even if one step misses.
        continueAfterFailure = true
    }

    func testReaderListenButtonIsCentered() {
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation"]
        app.launchEnvironment["DAODEJING_UNLOCK_ALL"] = "1"
        app.launch()

        XCTAssertTrue(app.staticTexts["Today"].waitForExistence(timeout: 15))
        tap(app.staticTexts["Text"])
        tap(app.staticTexts["The Nameless Source"])
        XCTAssertTrue(app.staticTexts["Chapter 1"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.buttons["reader-listen"].waitForExistence(timeout: 5))
        assertListenButtonIsCentered(app)
        capture(app, "reader-listen-centered")
    }

    // TEMP: listening 2.0 smoke — mode-aware playback, resume dialog, cache+filler.
    func testListeningExperience() throws {
        try XCTSkipUnless(
            ProcessInfo.processInfo.environment["RUN_REMOTE_TTS_UI_TEST"] == "1",
            "Set RUN_REMOTE_TTS_UI_TEST=1 in an environment with the remote voice model"
        )

        let app = XCUIApplication()
        // Pre-seed chapter 1 as trial-unlocked via the UserDefaults argument
        // domain, so this test exercises the listening stack, not the gate tap.
        app.launchArguments = [
            "skip-launch-animation",
            "-contentLanguage", "en",
            "-trial.unlockedChapters", "<array><integer>1</integer></array>",
            // This flow owns the interpretation start; a prior interrupted UI
            // test must not turn the tap below into an unexpected resume sheet.
            "-tts.progress.en.1.interpretation", "<array></array>",
        ]
        app.launch()

        _ = app.staticTexts["Today"].waitForExistence(timeout: 15)
        tap(app.staticTexts["Text"])
        tap(app.staticTexts["The Nameless Source"])
        _ = app.staticTexts["Chapter 1"].waitForExistence(timeout: 5)
        Thread.sleep(forTimeInterval: 1)
        XCTAssertFalse(app.staticTexts["Free preview"].exists, "chapter 1 should be pre-unlocked")
        XCTAssertTrue(app.buttons["reader-listen"].waitForExistence(timeout: 5), "listen button must exist")
        assertListenButtonIsCentered(app)
        capture(app, "L0-before-listen")

        // 1. 原文 playback starts (no resume point yet → no dialog).
        tap(app.buttons["reader-listen"])
        XCTAssertTrue(app.buttons["listen-toggle"].waitForExistence(timeout: 5))
        capture(app, "L1-original-playing")
        Thread.sleep(forTimeInterval: 9) // let a couple of segments play
        tap(app.buttons["listen-stop"])

        // 2. Idle: the filler should keep synthesizing chapter 1 silently.
        Thread.sleep(forTimeInterval: 25)

        // 3. Re-tap → resume dialog with 继续/从头.
        tap(app.buttons["reader-listen"])
        let resume = app.buttons.matching(
            NSPredicate(format: "label BEGINSWITH %@", "Resume")
        ).firstMatch
        XCTAssertTrue(resume.waitForExistence(timeout: 4), "resume dialog should appear")
        capture(app, "L2-resume-dialog")
        resume.tap()
        XCTAssertTrue(app.buttons["listen-toggle"].waitForExistence(timeout: 5))
        Thread.sleep(forTimeInterval: 3)

        // 4. Reflection reads the interpretation (fresh mode, own progress).
        // Switching mode stops any original-text audio that has not already
        // completed naturally, so there is no race against a disappearing
        // player-bar stop button here.
        tap(app.buttons["Reflection"])
        tap(app.buttons["reader-listen"])
        XCTAssertTrue(app.buttons["listen-toggle"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.staticTexts.matching(
            NSPredicate(format: "label CONTAINS %@", "Reflection")
        ).firstMatch.exists)
        capture(app, "L3-interpretation-playing")
        Thread.sleep(forTimeInterval: 4)
    }

    func testCaptureScreens() {
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation"]
        // Content screens need every chapter reachable; the gate flow below
        // relaunches WITHOUT this to capture the real trial gate.
        app.launchEnvironment["DAODEJING_UNLOCK_ALL"] = "1"
        app.launch()

        captureUnlockedScreens(app)
        captureGatedScreen()
    }

    func testSettingsUsesEnglishLabels() {
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation"]
        app.launch()

        XCTAssertTrue(app.staticTexts["Today"].waitForExistence(timeout: 15))
        tap(app.staticTexts["Me"])
        tap(app.buttons["open-settings"])
        XCTAssertTrue(app.staticTexts["Appearance"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.staticTexts["System"].exists)
        XCTAssertTrue(app.staticTexts["Light"].exists)
        XCTAssertTrue(app.staticTexts["Dark"].exists)
        capture(app, "settings-english-only")
    }

    private func captureUnlockedScreens(_ app: XCUIApplication) {
        _ = app.staticTexts["Today"].waitForExistence(timeout: 15)
        Thread.sleep(forTimeInterval: 1.5) // let the first frame paint
        capture(app, "01-today")

        tap(app.staticTexts["Text"])
        _ = app.staticTexts["The Nameless Source"].waitForExistence(timeout: 5)
        capture(app, "02-contents")

        tap(app.staticTexts["The Nameless Source"])
        _ = app.staticTexts["Chapter 1"].waitForExistence(timeout: 5)
        XCTAssertTrue(app.buttons["reader-listen"].waitForExistence(timeout: 5))
        assertListenButtonIsCentered(app)
        capture(app, "03-reader-original")

        let paragraph = app.staticTexts.containing(
            NSPredicate(format: "label CONTAINS %@", "The Tao that can be trodden")
        ).firstMatch
        // Pulling down at the top toggles this chapter's bookmark.
        if paragraph.waitForExistence(timeout: 6) {
            app.scrollViews.firstMatch.swipeDown()
        }
        _ = app.staticTexts["Bookmark added"].waitForExistence(timeout: 3)

        // Tap the 原文 line to reveal its 白话.
        tap(paragraph)
        capture(app, "04-reader-reveal")

        // Reflection.
        tap(app.buttons["Reflection"])
        capture(app, "05-reader-interpretation")

        // M9: start 聆听 — the audio player bar slides up.
        tap(app.buttons["reader-listen"])
        _ = app.buttons["listen-toggle"].waitForExistence(timeout: 3)
        capture(app, "06b-reader-listen")
        tap(app.buttons["listen-stop"])

        tap(app.buttons["reader-back"])

        tap(app.staticTexts["Bookmarks"])
        _ = app.staticTexts["Chapter 1"].waitForExistence(timeout: 5)
        capture(app, "08-bookmarks")

        tap(app.staticTexts["Me"])
        capture(app, "09-profile")

        // M8: 设置 sheet.
        tap(app.buttons["open-settings"])
        _ = app.staticTexts["Appearance"].waitForExistence(timeout: 4)
        capture(app, "10-settings")
        tap(app.buttons["settings-done"])
    }

    private func captureGatedScreen() {
        // Relaunch WITHOUT the unlock override: an un-trialed chapter shows
        // the real gate (trial offer while free reads remain, else paywall).
        let gated = XCUIApplication()
        gated.launchArguments = ["skip-launch-animation"]
        gated.launch()
        _ = gated.staticTexts["Today"].waitForExistence(timeout: 15)
        tap(gated.staticTexts["Text"])
        tap(gated.staticTexts["Be Like Water"])
        _ = gated.staticTexts["Free preview"].waitForExistence(timeout: 5)
        XCTAssertTrue(
            gated.buttons["unlock-all"].waitForExistence(timeout: 5),
            "Unlock All must remain available while free previews remain"
        )
        XCTAssertTrue(
            gated.buttons["restore-purchases"].waitForExistence(timeout: 5),
            "Restore Purchases must be visible before free previews are exhausted"
        )
        capture(gated, "07-gate")
    }

    private func tap(_ element: XCUIElement) {
        if element.waitForExistence(timeout: 6) {
            element.tap()
            Thread.sleep(forTimeInterval: 0.6) // let the transition settle
        }
    }

    private func assertListenButtonIsCentered(_ app: XCUIApplication) {
        let button = app.buttons["reader-listen"]
        let window = app.windows.firstMatch
        XCTAssertEqual(
            button.frame.midX,
            window.frame.midX,
            accuracy: 3,
            "listen button should sit between Previous and Next"
        )
    }

    private func capture(_ app: XCUIApplication, _ name: String) {
        let visibleChineseLabels = app.staticTexts.allElementsBoundByIndex
            .map(\.label)
            .filter { label in
                label.unicodeScalars.contains { scalar in
                    (0x4E00 ... 0x9FFF).contains(scalar.value)
                }
            }
        XCTAssertTrue(
            visibleChineseLabels.isEmpty,
            "\(name) contains visible Chinese text: \(visibleChineseLabels)"
        )
        let attachment = XCTAttachment(screenshot: app.screenshot())
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}
