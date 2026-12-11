import XCTest
import UIKit

@MainActor
final class PrivateNarrationQAUITests: XCTestCase {
    private struct Sample {
        let chapter: Int
        let title: String
        let reflectionHeading: String?
        init(_ chapter: Int, _ title: String, _ reflectionHeading: String? = nil) {
            self.chapter = chapter
            self.title = title
            self.reflectionHeading = reflectionHeading
        }
    }

    func testFullBookReviewShowsLatestMeaningWithoutAnAudioOrPurchaseOffer() throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation", "-contentLanguage", "de-DE"]
        app.launch()
        let banner = app.staticTexts["listening-qa-banner"]
        try XCTSkipUnless(banner.waitForExistence(timeout: 10) && banner.label.contains("FULL TEXT"),
                          "Requires the current full-book private stage")
        let contents = app.buttons["reader-tab-contents"]
        XCTAssertTrue(contents.waitForExistence(timeout: 8))
        contents.tap()
        let virtue = app.descendants(matching: .any)
            .matching(NSPredicate(format: "label == %@", "Buch der Wirkkraft · 38–81")).firstMatch
        XCTAssertTrue(virtue.waitForExistence(timeout: 8))
        virtue.tap()
        let chapter = app.staticTexts["Nähren, ohne zu besitzen"]
        for _ in 0..<7 where !chapter.isHittable { app.scrollViews.firstMatch.swipeUp() }
        XCTAssertTrue(chapter.isHittable, "A chapter outside the preview set must be listed")
        chapter.tap()
        XCTAssertTrue(app.buttons["reader-back"].waitForExistence(timeout: 8))
        XCTAssertFalse(app.buttons["trial-read"].exists)
        XCTAssertFalse(app.buttons["reader-listen"].exists)
        let verse = app.staticTexts.matching(NSPredicate(format: "label BEGINSWITH %@", "Darum bringt der Weg sie hervor")).firstMatch
        for _ in 0..<4 where !verse.isHittable { app.scrollViews.firstMatch.swipeUp() }
        XCTAssertTrue(verse.isHittable)
        verse.tap()
        let revised = app.staticTexts.matching(
            NSPredicate(format: "label CONTAINS %@", "Das nennt der Text verborgene Tugend.")
        ).firstMatch
        XCTAssertTrue(revised.waitForExistence(timeout: 8), "The inline Meaning must come from the confirmed batch")
        let reflection = app.buttons["Deutung"]
        XCTAssertTrue(reflection.isHittable)
        reflection.tap()
        XCTAssertFalse(app.buttons["reader-listen"].exists)
    }

    func testAllGermanPrivateReadings() throws {
        try checkCatalog("de-DE", "Deutung", "Audio pausieren", "Wiedergabefortschritt", "Buch der Wirkkraft · 38–81", [
            Sample(1, "Das Tor zum Verborgenen", "Am Anfang eine Einschränkung"),
            Sample(8, "Wie Wasser", "Ein Vorbild, das nach unten fließt"),
            Sample(38, "Tugend, die sich nicht vorzeigt")
        ])
    }

    func testAllSpanishPrivateReadings() throws {
        try checkCatalog("es-ES", "Reflexión", "Pausar el audio", "Progreso de reproducción", nil, [
            Sample(1, "Una puerta a lo oculto", "Empezar sin cerrarlo todo"), Sample(8, "Como el agua")
        ])
    }

    func testAllFrenchPrivateReadings() throws {
        try checkCatalog("fr-FR", "Réflexion", "Mettre la lecture en pause", "Progression de la lecture", "Livre de la Vertu · 38–81", [
            Sample(1, "La porte de l'invisible", "Commencer sans tout définir"),
            Sample(8, "Comme l'eau"), Sample(38, "La vertu sans la mise en scène")
        ])
    }

    func testAllItalianPrivateReadings() throws {
        try checkCatalog("it-IT", "Riflessione", "Metti in pausa l’audio", "Avanzamento della riproduzione", nil, [
            Sample(1, "Una porta sul mistero", "Cominciare senza definire tutto"),
            Sample(8, "Come l'acqua", "Un esempio che scende verso il basso")
        ])
    }

    func testAllBrazilianPrivateReadings() throws {
        try checkCatalog("pt-BR", "Reflexão", "Pausar áudio", "Progresso da reprodução", "Livro da Virtude · 38–81", [
            Sample(1, "Uma porta para o mistério", "Uma ressalva logo no começo"),
            Sample(8, "Como a água", "Um exemplo que desce em vez de subir"),
            Sample(38, "A virtude que não precisa aparecer")
        ])
    }

    func testAllEuropeanPortuguesePrivateReadings() throws {
        try checkCatalog("pt-PT", "Reflexão", "Pausar áudio", "Progresso da reprodução", nil, [
            Sample(1, "Uma porta para o mistério", "Começar sem resolver tudo"),
            Sample(8, "Como a água", "Um exemplo que desce")
        ])
    }

    private func checkCatalog(_ locale: String, _ reflection: String, _ pauseLabel: String, _ progressLabel: String,
                              _ secondBook: String?, _ samples: [Sample]) throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation", "-contentLanguage", locale]
        app.launch()
        try XCTSkipUnless(app.staticTexts["listening-qa-banner"].waitForExistence(timeout: 10),
                          "Only runs in the isolated listening build")
        let contents = app.buttons["reader-tab-contents"]
        XCTAssertTrue(contents.waitForExistence(timeout: 10))
        contents.tap()
        for sample in samples {
            if sample.chapter >= 38 {
                let label = try XCTUnwrap(secondBook)
                let book = app.descendants(matching: .any).matching(NSPredicate(format: "label == %@", label)).firstMatch
                XCTAssertTrue(book.waitForExistence(timeout: 5))
                book.tap()
            }
            let chapter = app.staticTexts[sample.title]
            XCTAssertTrue(chapter.waitForExistence(timeout: 10))
            chapter.tap()
            let trial = app.buttons["trial-read"]
            if trial.exists { trial.tap() }
            let listen = app.buttons["reader-listen"]
            let wifi = app.buttons["narration-wifi-only"]
            for (mode, heading) in [("original", nil), ("interpretation", sample.reflectionHeading)] {
                if mode == "interpretation" {
                    guard let heading else { continue }
                    let tab = app.buttons[reflection]
                    XCTAssertTrue(tab.waitForExistence(timeout: 5))
                    tab.tap()
                    XCTAssertTrue(app.staticTexts[heading].waitForExistence(timeout: 5))
                }
                XCTAssertTrue(listen.waitForExistence(timeout: 5))
                listen.tap()
                if mode == "original" {
                    XCTAssertTrue(wifi.waitForExistence(timeout: 10), "Fresh chapter must request download consent")
                    wifi.tap()
                }
                waitForPlayback(app, pauseLabel, progressLabel, startTimeout: mode == "original" ? 90 : 10)
                XCTAssertFalse(wifi.exists, "Downloaded chapter must not request consent again for the second tab")
                let stop = app.buttons["listen-stop"]
                XCTAssertTrue(stop.exists)
                stop.tap()
                XCTAssertTrue(listen.waitForExistence(timeout: 5))
                print("CHANGDAO_PRIVATE_QA_READING_PASS \(locale) \(sample.chapter) \(mode)")
            }
            app.buttons["reader-back"].tap()
        }
    }

    func testGermanReflectionDownloadsAndAdvances() throws {
        try checkReflection("de-DE", "Das Tor zum Verborgenen", "Deutung", "Am Anfang eine Einschränkung",
                            "Audio pausieren", "Wiedergabefortschritt", checkSeek: true)
    }

    func testBundledGermanPilotPlaysWithoutDownloadAndHighlights() throws {
        try checkBundledPilot(locale: "de-DE", title: "Das Tor zum Verborgenen", reflectionTab: "Deutung",
            heading: "Am Anfang eine Einschränkung", textTab: "Text", pauseLabel: "Audio pausieren",
            progressLabel: "Wiedergabefortschritt")
    }

    func testBundledFrenchPilotPlaysWithoutDownloadAndHighlights() throws {
        try checkBundledPilot(locale: "fr-FR", title: "La porte de l'invisible", reflectionTab: "Réflexion",
            heading: "Commencer sans tout définir", textTab: "Texte", pauseLabel: "Mettre la lecture en pause",
            progressLabel: "Progression de la lecture")
    }

    func testBundledFrenchReflectionResumesAfterBackgroundTermination() throws {
        continueAfterFailure = false
        let app = XCUIApplication(bundleIdentifier: "com.rockhammerlabs.daodejing.listeningqa")
        app.launchArguments = ["skip-launch-animation", "-contentLanguage", "fr-FR", "-theme", "dark",
                               "-listening-qa-background-probe", UUID().uuidString]
        let banner = app.staticTexts["listening-qa-banner"]
        let listen = app.buttons["reader-listen"]
        let consent = app.buttons["narration-wifi-only"]
        let resume = app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "Reprendre (passage ")).firstMatch
        let progressLabel = "Progression de la lecture"
        let pauseLabel = "Mettre la lecture en pause"
        func open(_ mode: String) {
            openChapter(app, "La porte de l'invisible")
            let tab = app.buttons[mode]
            XCTAssertTrue(tab.waitForExistence(timeout: 8))
            tab.tap()
            XCTAssertTrue(listen.waitForExistence(timeout: 5))
        }
        func meterAtLeast(_ percent: Int, timeout: TimeInterval) {
            let meter = progressMeter(app, progressLabel)
            let advances = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
                (self.playbackPercent(meter) ?? -1) >= percent
            }, object: meter)
            XCTAssertEqual(XCTWaiter.wait(for: [advances], timeout: timeout), .completed)
        }
        app.launch()
        XCTAssertTrue(banner.waitForExistence(timeout: 8),
                      "Do not run this on the App Store build")
        XCTAssertNotEqual(banner.value as? String, "background-observed")
        open("Réflexion")
        listen.tap()
        if resume.waitForExistence(timeout: 2) {
            let restart = app.buttons["Reprendre au début"]
            XCTAssertTrue(restart.waitForExistence(timeout: 3))
            restart.tap()
        }
        waitForPlayback(app, pauseLabel, progressLabel, startTimeout: 10)
        XCTAssertFalse(consent.exists)
        meterAtLeast(6, timeout: 70)
        let before = try XCTUnwrap(playbackPercent(progressMeter(app, progressLabel)))
        // Foreground another app. XCTest reports stale state for the old
        // app on this device, so require actual scene evidence after restart.
        let settings = XCUIApplication(bundleIdentifier: "com.apple.Preferences")
        settings.activate()
        XCTAssertTrue(settings.wait(for: .runningForeground, timeout: 8))
        let dwell = expectation(description: "Allow the scene callback to record a background event")
        XCTAssertEqual(XCTWaiter.wait(for: [dwell], timeout: 3), .timedOut)
        app.terminate() // No user Pause or Stop; test the persisted checkpoint.
        XCTAssertEqual(app.state, .notRunning)
        app.launch()
        XCTAssertTrue(banner.waitForExistence(timeout: 8))
        XCTAssertEqual(banner.value as? String, "background-observed",
                       "The old process must have received a real background event before termination")
        open("Réflexion")
        listen.tap()
        XCTAssertTrue(resume.waitForExistence(timeout: 8), "A new process must offer the saved position")
        let label = resume.label
        resume.tap()
        waitForPlayback(app, pauseLabel, progressLabel, startTimeout: 10)
        XCTAssertFalse(consent.exists)
        let after = try XCTUnwrap(playbackPercent(progressMeter(app, progressLabel)))
        XCTAssertGreaterThanOrEqual(after, before - 2, "Restarting at the beginning must not pass")
        meterAtLeast(after + 1, timeout: 18)
        app.buttons["listen-stop"].tap()
        XCTAssertTrue(listen.waitForExistence(timeout: 5))
        app.buttons["Texte"].tap()
        XCTAssertTrue(listen.waitForExistence(timeout: 5))
        listen.tap()
        // Previous manual QA can have an independent Texte checkpoint. In
        // that case its chapter-sized denominator must not match Reflection.
        if resume.waitForExistence(timeout: 2) {
            let textTotal = resume.label.split(separator: "/").last
            let reflectionTotal = label.split(separator: "/").last
            XCTAssertNotEqual(textTotal, reflectionTotal, "Texte must not inherit the Réflexion checkpoint")
            app.buttons["Reprendre au début"].tap()
        }
        waitForPlayback(app, pauseLabel, progressLabel, startTimeout: 10)
        XCTAssertFalse(consent.exists)
        app.buttons["listen-stop"].tap()
        let evidence = XCTAttachment(string: "Bundled French QA, no download: before background \(before)%, after terminate and \(label): \(after)%")
        evidence.name = "french-bundled-physical-background-resume"
        evidence.lifetime = .keepAlways
        add(evidence)
        print("CHANGDAO_FR_BUNDLED_RESUME \(before)% -> \(after)% via \(label)")
    }

    private func checkBundledPilot(locale: String, title: String, reflectionTab: String, heading: String,
                                   textTab: String, pauseLabel: String, progressLabel: String) throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation", "-contentLanguage", locale, "-theme", "dark"]
        app.launch()
        let banner = app.staticTexts["listening-qa-banner"]
        try XCTSkipUnless(banner.waitForExistence(timeout: 10), "Requires the isolated listening build")
        openChapter(app, title)
        let listen = app.buttons["reader-listen"]
        let wifi = app.buttons["narration-wifi-only"]
        let reflection = app.buttons[reflectionTab]
        XCTAssertTrue(reflection.waitForExistence(timeout: 5))
        reflection.tap()
        XCTAssertTrue(app.staticTexts[heading].waitForExistence(timeout: 5))
        XCTAssertLessThan(try visibleHighlightPixels(in: app), 20)
        XCTAssertTrue(listen.waitForExistence(timeout: 5))
        listen.tap()
        waitForPlayback(app, pauseLabel, progressLabel, startTimeout: 5)
        XCTAssertFalse(wifi.exists)
        XCTAssertGreaterThan(try visibleHighlightPixels(in: app), 200)
        let stop = app.buttons["listen-stop"]
        stop.tap()
        XCTAssertTrue(listen.waitForExistence(timeout: 5))
        XCTAssertLessThan(try visibleHighlightPixels(in: app), 20)

        app.buttons[textTab].tap()
        XCTAssertTrue(listen.waitForExistence(timeout: 5))
        listen.tap()
        waitForPlayback(app, pauseLabel, progressLabel, startTimeout: 5)
        XCTAssertFalse(wifi.exists)
    }

    func testSpanishReflectionDownloadsAndAdvances() throws {
        try checkReflection("es-ES", "Una puerta a lo oculto", "Reflexión", "Empezar sin cerrarlo todo",
                            "Pausar el audio", "Progreso de reproducción")
    }

    func testFrenchReflectionDownloadsAndAdvances() throws {
        try checkReflection("fr-FR", "La porte de l'invisible", "Réflexion", "Commencer sans tout définir",
                            "Mettre la lecture en pause", "Progression de la lecture")
    }

    func testItalianReflectionDownloadsAndAdvances() throws {
        try checkReflection("it-IT", "Una porta sul mistero", "Riflessione", "Cominciare senza definire tutto",
                            "Metti in pausa l’audio", "Avanzamento della riproduzione")
    }

    func testBrazilianReflectionDownloadsAndAdvances() throws {
        try checkReflection("pt-BR", "Uma porta para o mistério", "Reflexão", "Uma ressalva logo no começo",
                            "Pausar áudio", "Progresso da reprodução")
    }

    func testEuropeanPortugueseReflectionDownloadsAndAdvances() throws {
        try checkReflection("pt-PT", "Uma porta para o mistério", "Reflexão", "Começar sem resolver tudo",
                            "Pausar áudio", "Progresso da reprodução")
    }

    func testGermanPilotPlaysBothTabsAfterOriginOutageAndRelaunch() throws {
        try checkReflection("de-DE", "Das Tor zum Verborgenen", "Deutung", "Am Anfang eine Einschränkung",
                            "Audio pausieren", "Wiedergabefortschritt", outageControl: try outageControlURL())
    }

    func testFrenchPilotPlaysBothTabsAfterOriginOutageAndRelaunch() throws {
        try checkReflection("fr-FR", "La porte de l'invisible", "Réflexion", "Commencer sans tout définir",
                            "Mettre la lecture en pause", "Progression de la lecture",
                            outageControl: try outageControlURL(), offlineTextTab: "Texte",
                            offlineResumePrefix: "Reprendre (passage ")
    }

    private func outageControlURL() throws -> URL {
        continueAfterFailure = false
        let control = ProcessInfo.processInfo.environment["CHANGDAO_PRIVATE_QA_OUTAGE_CONTROL"]
        try XCTSkipUnless(control != nil, "Requires the dedicated private narration outage fixture")
        let url = try XCTUnwrap(control.flatMap { URLComponents(string: $0) })
        XCTAssertEqual(url.scheme, "http")
        XCTAssertEqual(url.host, "127.0.0.1")
        XCTAssertNotNil(url.port)
        XCTAssertEqual(url.path, "/offline")
        XCTAssertNil(url.user)
        XCTAssertNil(url.password)
        XCTAssertNil(url.query)
        XCTAssertNil(url.fragment)
        return try XCTUnwrap(url.url)
    }

    private func checkReflection(_ locale: String, _ title: String, _ tab: String, _ heading: String,
                                 _ pauseLabel: String, _ progressLabel: String, outageControl: URL? = nil,
                                 checkSeek: Bool = false, offlineTextTab: String = "Text",
                                 offlineResumePrefix: String = "Fortsetzen (Abschnitt ") throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["skip-launch-animation", "-contentLanguage", locale, "-theme", "dark"]
        app.launch()
        if outageControl == nil {
            try XCTSkipUnless(app.staticTexts["listening-qa-banner"].waitForExistence(timeout: 10),
                              "Only runs in the isolated listening build")
        } else {
            XCTAssertFalse(app.staticTexts["listening-qa-banner"].exists,
                           "Outage fixture must exercise the complete-catalog loader, not bypass the QA host pin")
        }
        openChapter(app, title)
        let trial = app.buttons["trial-read"]
        if trial.waitForExistence(timeout: 3) { trial.tap() }
        let reflection = app.buttons[tab]
        XCTAssertTrue(reflection.waitForExistence(timeout: 10))
        reflection.tap()
        XCTAssertTrue(app.staticTexts[heading].waitForExistence(timeout: 10))
        if checkSeek {
            XCTAssertLessThan(try visibleHighlightPixels(in: app), 20, "No highlight before playback")
        }
        let listen = app.buttons["reader-listen"]
        XCTAssertTrue(listen.waitForExistence(timeout: 5))
        listen.tap()
        let wifi = app.buttons["narration-wifi-only"]
        XCTAssertTrue(wifi.waitForExistence(timeout: 10), "Fresh sample must request download consent")
        wifi.tap()
        waitForPlayback(app, pauseLabel, progressLabel, startTimeout: 90)
        if checkSeek {
            let toggle = app.buttons["listen-toggle"]
            let slider = app.sliders["listening-qa-seek"]
            let clock = app.staticTexts["listening-qa-time"]
            XCTAssertFalse(slider.exists, "Do not seek while playing")
            toggle.tap()
            XCTAssertTrue(slider.waitForExistence(timeout: 5))
            let start = try elapsedSeconds(clock.label)
            slider.adjust(toNormalizedSliderPosition: 0.65)
            let later = try elapsedSeconds(clock.label)
            XCTAssertGreaterThan(later, start + 20)
            let pausedView = app.screenshot()
            let highlight = try visibleHighlightPixels(in: app, screenshot: pausedView)
            let screenshot = XCTAttachment(screenshot: pausedView)
            screenshot.name = "private-R2-German-paused-seek"
            screenshot.lifetime = .keepAlways
            add(screenshot)
            XCTAssertGreaterThan(highlight, 200, "The reading viewport must actually render the spoken color")
            XCTAssertEqual(try elapsedSeconds(clock.label), later)
            XCTAssertEqual(try visibleHighlightPixels(in: app), highlight,
                           "The visible highlighted glyphs must stay still while paused")
            slider.adjust(toNormalizedSliderPosition: 0.15)
            let rewound = try elapsedSeconds(clock.label)
            XCTAssertLessThan(rewound, later - 20)
            XCTAssertGreaterThan(try visibleHighlightPixels(in: app), 200,
                                 "Backward seek must render the highlight at the earlier viewport")
            XCTAssertNotEqual(toggle.label, pauseLabel, "Seeking must not resume playback")
            toggle.tap()
            waitForPlayback(app, pauseLabel, progressLabel, startTimeout: 5)
            XCTAssertFalse(slider.exists)
            let advances = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
                ((try? self.elapsedSeconds(clock.label)) ?? 0) >= rewound + 2
            }, object: clock)
            XCTAssertEqual(XCTWaiter.wait(for: [advances], timeout: 8), .completed)
        }
        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = "\(outageControl == nil ? "private-R2" : "loopback-pilot")-\(locale)-Reflection-playing"
        screenshot.lifetime = .keepAlways
        add(screenshot)
        var beforeBackgroundPercent: Int? = nil
        if outageControl != nil {
            // Wait well past the first paragraph so a restart cannot satisfy
            // the subsequent offline assertion just by beginning to play.
            let meter = progressMeter(app, progressLabel)
            let advanced = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
                (self.playbackPercent(meter) ?? 0) >= 8
            }, object: meter)
            XCTAssertEqual(XCTWaiter.wait(for: [advanced], timeout: 60), .completed)
            beforeBackgroundPercent = try XCTUnwrap(playbackPercent(meter))
            XCUIDevice.shared.press(.home)
            let backgrounded = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
                [.runningBackground, .runningBackgroundSuspended].contains(app.state)
            }, object: app)
            XCTAssertEqual(XCTWaiter.wait(for: [backgrounded], timeout: 5), .completed,
                           "The app must leave the foreground without an explicit Pause or Stop")
        } else {
            app.buttons["listen-stop"].tap()
            XCTAssertTrue(listen.waitForExistence(timeout: 5))
            if checkSeek {
                XCTAssertLessThan(try visibleHighlightPixels(in: app), 20,
                                  "Stopping must clear the visible reading highlight")
            }
        }

        if let outageControl {
            app.terminate()
            let done = expectation(description: "Fixture origin disabled")
            var request = URLRequest(url: outageControl)
            request.httpMethod = "POST"
            URLSession.shared.dataTask(with: request) { _, response, error in
                XCTAssertNil(error)
                XCTAssertEqual((response as? HTTPURLResponse)?.statusCode, 204)
                done.fulfill()
            }.resume()
            wait(for: [done], timeout: 8)
            app.launch()
            openChapter(app, title)
            XCTAssertFalse(trial.exists, "Trial access must persist across relaunch")
            for (label, isReflection) in [(offlineTextTab, false), (tab, true)] {
                let mode = app.buttons[label]
                XCTAssertTrue(mode.waitForExistence(timeout: 10))
                mode.tap()
                if isReflection {
                    XCTAssertTrue(app.staticTexts[heading].waitForExistence(timeout: 10))
                }
                XCTAssertTrue(listen.waitForExistence(timeout: 5))
                listen.tap()
                if isReflection {
                    let resume = app.buttons.matching(
                        NSPredicate(format: "label BEGINSWITH %@", offlineResumePrefix)
                    ).firstMatch
                    XCTAssertTrue(resume.waitForExistence(timeout: 5),
                                  "Relaunch must offer the persisted Reflection position")
                    resume.tap()
                }
                waitForPlayback(app, pauseLabel, progressLabel, startTimeout: 12)
                XCTAssertFalse(wifi.exists, "Cached audio should not prompt again")
                if isReflection {
                    let before = try XCTUnwrap(beforeBackgroundPercent)
                    let restored = try XCTUnwrap(playbackPercent(progressMeter(app, progressLabel)))
                    XCTAssertGreaterThanOrEqual(restored, before - 2,
                        "Offline Resume should return to the saved segment, not start over")
                    let evidence = XCTAttachment(string: "Reflection before background: \(before)%; after termination and offline resume: \(restored)%")
                    evidence.name = "recorded-background-resume"
                    evidence.lifetime = .keepAlways
                    add(evidence)
                    if locale == "fr-FR" {
                        let capture = app.screenshot()
                        XCTAssertGreaterThan(try visibleHighlightPixels(in: app, screenshot: capture), 200)
                        let artwork = XCTAttachment(screenshot: capture)
                        artwork.name = "loopback-pilot-fr-FR-Reflection-offline-resumed"
                        artwork.lifetime = .keepAlways
                        add(artwork)
                    }
                }
                app.buttons["listen-stop"].tap()
            }
        }
    }

    // Count the dark-theme spoken gold (#EAD49A), not the different gold
    // used by buttons or unread quotes. Sample only the reading viewport;
    // the QA banner, navigation and listen bar must not satisfy this check.
    private func visibleHighlightPixels(in app: XCUIApplication, screenshot: XCUIScreenshot? = nil) throws -> Int {
        let whole = try XCTUnwrap((screenshot ?? app.screenshot()).image.cgImage)
        let appFrame = app.frame
        let viewport = app.scrollViews.firstMatch.frame.intersection(appFrame)
        XCTAssertFalse(viewport.isNull || viewport.isEmpty)
        let sx = CGFloat(whole.width) / appFrame.width
        let sy = CGFloat(whole.height) / appFrame.height
        let rect = CGRect(x: (viewport.minX - appFrame.minX) * sx, y: (viewport.minY - appFrame.minY) * sy,
                          width: viewport.width * sx, height: viewport.height * sy).integral
        let image = try XCTUnwrap(whole.cropping(to: rect))
        let width = image.width, height = image.height
        let colorSpace = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        var bytes = [UInt8](repeating: 0, count: width * height * 4)
        return try bytes.withUnsafeMutableBytes { buffer in
            let bitmap = try XCTUnwrap(CGContext(data: buffer.baseAddress, width: width, height: height,
                bitsPerComponent: 8, bytesPerRow: width * 4, space: colorSpace,
                bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue))
            bitmap.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
            let pixels = buffer.bindMemory(to: UInt8.self)
            var count = 0
            for y in 0..<height {
                for x in 0..<width {
                    let i = (y * width + x) * 4
                    if abs(Int(pixels[i]) - 234) <= 6, abs(Int(pixels[i + 1]) - 212) <= 6,
                       abs(Int(pixels[i + 2]) - 154) <= 6 { count += 1 }
                }
            }
            return count
        }
    }

    private func elapsedSeconds(_ clock: String) throws -> Int {
        let parts = clock.split(separator: " ").first?.split(separator: ":").compactMap { Int($0) } ?? []
        XCTAssertEqual(parts.count, 2, "Expected elapsed / duration, got \(clock)")
        return try XCTUnwrap(parts.first) * 60 + XCTUnwrap(parts.last)
    }

    private func openChapter(_ app: XCUIApplication, _ title: String) {
        let contents = app.buttons["reader-tab-contents"]
        XCTAssertTrue(contents.waitForExistence(timeout: 10))
        contents.tap()
        let chapter = app.staticTexts[title]
        XCTAssertTrue(chapter.waitForExistence(timeout: 10))
        chapter.tap()
    }

    private func progressMeter(_ app: XCUIApplication, _ label: String) -> XCUIElement {
        app.descendants(matching: .any).matching(NSPredicate(format: "label == %@", label)).firstMatch
    }

    private func playbackPercent(_ meter: XCUIElement) -> Int? {
        (meter.value as? String).flatMap { Int($0.filter(\.isNumber)) }
    }

    private func waitForPlayback(_ app: XCUIApplication, _ pauseLabel: String, _ progressLabel: String,
                                 startTimeout: TimeInterval) {
        let toggle = app.buttons["listen-toggle"]
        let playing = XCTNSPredicateExpectation(
            predicate: NSPredicate(format: "exists == true AND label == %@", pauseLabel), object: toggle)
        XCTAssertEqual(XCTWaiter.wait(for: [playing], timeout: startTimeout), .completed)
        let meter = progressMeter(app, progressLabel)
        let progress = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
            (self.playbackPercent(meter) ?? 0) >= 1
        }, object: meter)
        XCTAssertEqual(XCTWaiter.wait(for: [progress], timeout: 14), .completed)
    }
}
