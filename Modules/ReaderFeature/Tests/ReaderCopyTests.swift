import Foundation
import Testing
@testable import ReaderFeature

@Suite("Reader localization contract")
struct ReaderCopyTests {
    @Test("Every catalog row covers six locales without empty values or damaged format fields")
    func catalog() throws {
        let pattern = #"%(?:[0-9]+\$)?[0-9.]*[@df]"#
        let expression = try NSRegularExpression(pattern: pattern)
        func fields(_ value: String) -> [String] {
            expression.matches(in: value, range: NSRange(value.startIndex..., in: value)).map {
                String(value[Range($0.range, in: value)!])
            }
        }
        for (key, values) in ReaderCopy.translations {
            #expect(values.count == ReaderCopy.locales.count, "\(key)")
            for value in values {
                #expect(!value.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty, "\(key)")
                #expect(fields(value) == fields(key), "\(key): \(value)")
                #expect(!value.unicodeScalars.contains { (0x4E00...0x9FFF).contains($0.value) }, "\(key)")
            }
            #expect(ReaderCopy.text(key, locale: "en-US") == key)
        }
    }

    @Test("Critical controls and download errors are localized", arguments: ReaderCopy.locales)
    func controls(locale: String) {
        for key in ["Settings", "Prepare narration", "Use Wi-Fi only", "Allow mobile data",
                    "Restore Purchases", "Purchases", "Full Access is available.",
                    "No previous purchase found for this Apple Account.", "Unlock all", "Not enough storage to prepare narration.",
                    "Narration could not be verified. Please retry.", "The download was interrupted. Please retry.",
                    "The download size changed. Please review it again.",
                    "A chapter for today. Take a quiet moment to read."] {
            #expect(ReaderCopy.text(key, locale: locale) != key)
        }
        let resume = ReaderCopy.text("Resume (line %d/%d)", locale: locale, arguments: [7, 81])
        #expect(resume.contains("7/81"))
        let bytes = ReaderCopy.text("Download size: %@", locale: locale, arguments: ["24 MB"])
        #expect(bytes.contains("24 MB"))
    }

    @Test("Restore outcomes distinguish existing entitlement, no purchase and StoreKit failure")
    func restoreFeedback() {
        #expect(RestorePurchaseFeedback(restored: true, issue: nil) == .available)
        #expect(RestorePurchaseFeedback(restored: false, issue: nil) == .notFound)
        #expect(RestorePurchaseFeedback(restored: false, issue: .restoreFailed) == .failed)
    }

    @Test("Portuguese regions keep their own copy and unknown content remains untouched")
    func regionalAndFallback() {
        #expect(ReaderCopy.text("Settings", locale: "pt-PT") == "Definições")
        #expect(ReaderCopy.text("Settings", locale: "pt-BR") == "Configurações")
        #expect(ReaderCopy.text("A passage with 100% of its original text.", locale: "de-DE")
            == "A passage with 100% of its original text.")
    }

    @Test("Narration accessibility actions describe the current action in every edition", arguments: ReaderCopy.locales)
    func narrationAccessibilityCopy(locale: String) {
        for key in ["Start prepared narration", "Pause narration", "Resume narration",
                    "Stop narration", "Playback progress", "Narrator", "Change voice"] {
            #expect(ReaderCopy.translations[key]?.count == ReaderCopy.locales.count, "\(key)")
            #expect(ReaderCopy.text(key, locale: locale) != key, "\(locale): \(key)")
        }
    }

    @Test("The primary playback action prioritizes preparation over stale playing state")
    func narrationToggleAction() {
        #expect(NarrationAccessibility.toggleKey(waitingForPreparation: true, readyToStart: false, isPlaying: false)
            == "Cancel pending playback")
        #expect(NarrationAccessibility.toggleKey(waitingForPreparation: true, readyToStart: false, isPlaying: true)
            == "Cancel pending playback")
        #expect(NarrationAccessibility.toggleKey(waitingForPreparation: true, readyToStart: true, isPlaying: false)
            == "Start prepared narration")
        #expect(NarrationAccessibility.toggleKey(waitingForPreparation: false, readyToStart: false, isPlaying: true)
            == "Pause narration")
        #expect(NarrationAccessibility.toggleKey(waitingForPreparation: false, readyToStart: false, isPlaying: false)
            == "Resume narration")
        #expect(NarrationAccessibility.toggleKey(waitingForPreparation: false, readyToStart: true, isPlaying: false)
            == "Resume narration")
    }

    @Test("Spoken progress is localized, bounded and safe for invalid values", arguments: ReaderCopy.locales)
    func narrationProgressValue(locale: String) {
        for (value, percent) in [(-1.0, 0), (0.0, 0), (0.579, 58), (1.0, 100), (2.0, 100),
                                 (Double.nan, 0), (Double.infinity, 0), (-Double.infinity, 0)] {
            #expect(NarrationAccessibility.progressValue(value, locale: locale)
                == ReaderCopy.text("%d percent", locale: locale, arguments: [percent]))
        }
        #expect(NarrationAccessibility.progressValue(0.57, locale: "en-US") == "57 percent")
    }
}
