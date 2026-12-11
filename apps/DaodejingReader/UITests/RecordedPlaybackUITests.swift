import Foundation
import XCTest

/// Opt-in only: a synthetic German chapter served by the task-local HTTPS
/// fixture on a dedicated simulator. Never run this with a release stage.
@MainActor
final class RecordedPlaybackUITests: XCTestCase {
    func testVerifiedDownloadPlaysAndReusesCacheWithoutServer() throws {
        continueAfterFailure = false
        let configuredEndpoint = ProcessInfo.processInfo.environment["CHANGDAO_PLAYBACK_FIXTURE_CONTROL"]
        try XCTSkipUnless(configuredEndpoint != nil, "Requires the dedicated HTTPS playback simulator")
        let endpoint = try XCTUnwrap(configuredEndpoint.flatMap { URLComponents(string: $0) })
        XCTAssertEqual(endpoint.scheme, "http")
        XCTAssertEqual(endpoint.host, "127.0.0.1")
        XCTAssertNotNil(endpoint.port)
        XCTAssertNil(endpoint.user)
        XCTAssertNil(endpoint.password)
        XCTAssertNil(endpoint.query)
        XCTAssertNil(endpoint.fragment)
        XCTAssertEqual(endpoint.path, "/offline")
        let controlURL = try XCTUnwrap(endpoint.url)
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation", "-contentLanguage", "de-DE"]
        app.launch()
        openChapter(app)
        let trial = app.buttons["trial-read"]
        XCTAssertTrue(trial.waitForExistence(timeout: 8))
        trial.tap()
        let line = app.staticTexts["Leise Worte tragen weit."]
        XCTAssertTrue(line.waitForExistence(timeout: 8))
        shot(line, "01-before")
        app.buttons["reader-listen"].tap()
        let consent = app.buttons["narration-wifi-only"]
        XCTAssertTrue(consent.waitForExistence(timeout: 8))
        consent.tap()
        XCTAssertTrue(app.staticTexts["Audio wird vorbereitet"].waitForExistence(timeout: 8))
        let control = app.buttons["listen-toggle"]
        XCTAssertTrue(waitForLabel("Audio pausieren", on: control, timeout: 25))
        shot(line, "02-playing-early")
        // A screenshot before and after pausing lets the harness verify that
        // only the spoken prefix advances and remains stationary while paused.
        let advanced = XCTWaiter.wait(for: [XCTNSPredicateExpectation(
            predicate: NSPredicate(format: "exists == false"), object: control)], timeout: 3)
        XCTAssertEqual(advanced, .timedOut)
        control.tap()
        XCTAssertTrue(waitForLabel("Audio fortsetzen", on: control, timeout: 5))
        shot(line, "03-paused")
        let stillPaused = XCTWaiter.wait(for: [XCTNSPredicateExpectation(
            predicate: NSPredicate(format: "label == %@", "Audio pausieren"), object: control)], timeout: 1)
        XCTAssertEqual(stillPaused, .timedOut)
        shot(line, "04-paused-still")
        control.tap()
        XCTAssertTrue(waitForLabel("Audio pausieren", on: control, timeout: 5))
        app.buttons["Deutung"].tap()
        XCTAssertTrue(app.staticTexts["Nachdenken"].waitForExistence(timeout: 5))
        XCTAssertFalse(control.exists, "Switching to Reflection must stop Text playback")

        app.terminate()
        disableFixtureOrigin(controlURL)
        app.launch()
        openChapter(app)
        XCTAssertFalse(app.buttons["trial-read"].exists, "The same chapter must stay unlocked after relaunch")
        XCTAssertTrue(line.waitForExistence(timeout: 5))
        app.buttons["reader-listen"].tap()
        XCTAssertTrue(waitForLabel("Audio pausieren", on: control, timeout: 8))
        XCTAssertFalse(consent.exists, "An intact offline cache must not request consent again")
        let beforeBackground = try progressPercent(app)
        XCUIDevice.shared.press(.home)
        XCTAssertTrue(app.wait(for: .runningBackground, timeout: 5))
        let dwell = XCTestExpectation(description: "Allow the audio clock to advance in the background")
        XCTAssertEqual(XCTWaiter.wait(for: [dwell], timeout: 3), .timedOut)
        app.activate()
        XCTAssertTrue(waitForLabel("Audio pausieren", on: control, timeout: 5))
        let afterBackground = try progressPercent(app)
        XCTAssertGreaterThanOrEqual(afterBackground - beforeBackground, 15)
        let evidence = XCTAttachment(string: "Decoder progress before Home: \(beforeBackground)%; after return: \(afterBackground)%")
        evidence.name = "background-progress"
        evidence.lifetime = .keepAlways
        add(evidence)
        app.buttons["listen-stop"].tap()
        XCTAssertTrue(app.buttons["reader-listen"].waitForExistence(timeout: 5))
        shot(line, "05-stopped")
    }

    private func progressPercent(_ app: XCUIApplication) throws -> Int {
        let element = app.descendants(matching: .any)
            .matching(NSPredicate(format: "label == %@", "Wiedergabefortschritt")).firstMatch
        XCTAssertTrue(element.waitForExistence(timeout: 5))
        let value = try XCTUnwrap(element.value as? String)
        return try XCTUnwrap(Int(value.filter(\.isNumber)))
    }

    private func openChapter(_ app: XCUIApplication) {
        let contents = app.buttons["reader-tab-contents"]
        XCTAssertTrue(contents.waitForExistence(timeout: 15))
        contents.tap()
        let chapter = app.staticTexts["UI fixture de-DE 1"]
        XCTAssertTrue(chapter.waitForExistence(timeout: 8))
        chapter.tap()
        XCTAssertTrue(app.buttons["reader-back"].waitForExistence(timeout: 8))
    }

    private func waitForLabel(_ label: String, on element: XCUIElement, timeout: TimeInterval) -> Bool {
        XCTWaiter.wait(for: [XCTNSPredicateExpectation(
            predicate: NSPredicate(format: "exists == true AND label == %@", label), object: element)],
            timeout: timeout) == .completed
    }

    private func shot(_ element: XCUIElement, _ name: String) {
        let image = XCTAttachment(screenshot: element.screenshot())
        image.name = name
        image.lifetime = .keepAlways
        add(image)
    }

    private func disableFixtureOrigin(_ url: URL) {
        let done = expectation(description: "Local fixture origin disabled")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        URLSession.shared.dataTask(with: request) { _, response, error in
            XCTAssertNil(error)
            XCTAssertEqual((response as? HTTPURLResponse)?.statusCode, 204)
            done.fulfill()
        }.resume()
        wait(for: [done], timeout: 5)
    }
}
