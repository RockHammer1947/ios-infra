import Foundation
import Testing
import Audio
import StoreKit
@testable import Zhuangzi
@testable import ZhuangziExperience

@MainActor
private final class ReceiptEngine: NeuralTTSEngine {
    var onSegmentFinished: (@MainActor () -> Void)?
    var onPlaybackStarted: (@MainActor () -> Void)?
    var onSegmentProgress: (@MainActor (Double) -> Void)?
    var isPaused = false
    var skippedAudioInThisRequest = false
    func speak(request: SpeechRequest, from startIndex: Int, rateScale: Double) -> Bool {
        skippedAudioInThisRequest = false
        isPaused = false
        return true
    }
    func pause() { isPaused = true }
    func resume() { isPaused = false }
    func stop() { isPaused = false }
}

@Suite("Zhuangzi app assembly")
struct ZhuangziTests {
    @Test("StoreKit catalog exposes the configured non-consumable")
    func storeCatalogContract() async throws {
        // Read-only catalog contract. The scheme may use local StoreKit Testing;
        // this is not evidence of Sandbox purchase or live catalog availability.
        let products = try await Product.products(for: ["com.rockhammerlabs.zhuangzi.fullaccess"])
        let product = try #require(products.first { $0.id == "com.rockhammerlabs.zhuangzi.fullaccess" })
        #expect(product.type == .nonConsumable)
        #expect(product.price > 0)
        #expect(!product.displayPrice.isEmpty)
    }

    @Test("Three reader-selected chapters remain open; a fourth requires purchase")
    @MainActor
    func threeChapterTrial() throws {
        let suite = "zhuangzi.trial.test." + UUID().uuidString
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let access = ZhuangziChapterAccess(defaults: defaults)
        let choices = [27, 4, 19].map { String(format: "zhuangzi.chapter.%02d", $0) }
        #expect(!access.select("zhuangzi.chapter.99"))
        for id in choices { #expect(access.select(id)) }
        #expect(access.remaining == 0)
        #expect(access.select(choices[0]))
        #expect(!access.select("zhuangzi.chapter.01"))
        let restored = ZhuangziChapterAccess(defaults: defaults)
        for id in choices { #expect(restored.canRead(id, purchased: false)) }
        #expect(!restored.canRead("zhuangzi.chapter.01", purchased: false))
        #expect(restored.canRead("zhuangzi.chapter.01", purchased: true))
        #expect(!restored.canRead("zhuangzi.chapter.99", purchased: true))
    }
    @Test("Only a fully played reading emits its edition, mode and passage ID")
    @MainActor
    func readingReceipt() {
        let engine = ReceiptEngine()
        let player = SpeechPlayer(engine: engine)
        var receipts: [String] = []
        player.onReadingFinished = { chapter, mode, passage, language in
            receipts.append("\(chapter):\(mode.rawValue):\(passage ?? 0):\(language.rawValue)")
        }
        let chapter = 87018
        player.start(chapter: chapter, mode: .story, lines: ["First.", "Second."], passageID: 3)
        engine.onSegmentFinished?()
        player.pause()
        player.stop()
        #expect(receipts.isEmpty)
        player.start(chapter: chapter, mode: .story, lines: ["Skipped."], passageID: 1)
        engine.skippedAudioInThisRequest = true
        engine.onSegmentFinished?()
        #expect(receipts.isEmpty)
        player.start(chapter: chapter, mode: .story, lines: ["Arrived."], passageID: 2)
        engine.onSegmentFinished?()
        #expect(receipts == ["\(chapter):story:2:\(TTSLanguage.current.rawValue)"])
        PlaybackProgress.clear(chapter: chapter, mode: .story, passageID: 3)
    }

    @Test("The app target is independently addressable")
    func productIdentity() {
        #expect(Bundle.main.bundleIdentifier == "com.rockhammerlabs.zhuangzi")
    }

    @Test("The installed app can open every story in both languages and align each narrated line")
    func bundledStoryReadings() throws {
        let chapters = try ZhuangziChineseReviewCatalog.load()
        let catalog = try ZhuangziStoryCatalog.load()
        #expect(Set(catalog.keys) == Set(chapters.map(\.id)))
        for chapter in chapters {
            let entries = try #require(catalog[chapter.id])
            #expect(entries.count >= 2)
            #expect(Set(entries.map(\.passageID)).count == entries.count)
            for entry in entries {
                #expect(!entry.wisdomAnchor.isEmpty && chapter.originalText.contains(entry.wisdomAnchor))
                let anchor = try #require(chapter.originalText.range(of: entry.sourceAnchor))
                #expect(chapter.originalText[anchor.upperBound...].range(of: entry.sourceAnchor) == nil)
                for language in ZhuangziAppLanguage.allCases {
                    let edition = entry.edition(for: language)
                    let lines = edition.lines(in: language)
                    #expect(lines.first == edition.title && !edition.wisdom.isEmpty)
                    #expect(Array(lines.suffix(edition.wisdom.count)) == edition.wisdom)
                    let layouts = ZhuangziNarrationProgress.lineLayouts(lines)
                    #expect(layouts.flatMap(\.segments) == SpeechScript.segments(from: lines))
                }
            }
        }
    }

    @Test("Read receipts survive relaunch but never cross story, chapter, layer or language")
    @MainActor
    func readHistoryIsolation() throws {
        let suite = "zhuangzi.read.test." + UUID().uuidString
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let first = "zhuangzi.chapter.01"
        let entries = try #require(ZhuangziStoryCatalog.load()[first])
        let progress = ZhuangziReadHistory(defaults: defaults)
        #expect(progress.keys.isEmpty)
        progress.set(true, .story(2), chapter: first, language: .chinese)
        progress.set(true, .story(2), chapter: first, language: .chinese)
        progress.set(true, .layer(.original), chapter: first, language: .english)
        progress.set(true, .layer(.story), chapter: first, language: .chinese)
        #expect(progress.keys.count == 2)
        let reopened = ZhuangziReadHistory(defaults: defaults)
        #expect(reopened.storyCount(entries.reversed(), language: .chinese) == 1)
        #expect(reopened.storyCount(entries, language: .english) == 0)
        #expect(!reopened.contains(.story(1), chapter: first, language: .chinese))
        #expect(!reopened.contains(.story(2), chapter: "zhuangzi.chapter.02", language: .chinese))
        #expect(!reopened.contains(.layer(.original), chapter: first, language: .chinese))
        reopened.set(false, .story(2), chapter: first, language: .chinese)
        #expect(ZhuangziReadHistory(defaults: defaults).keys.count == 1)
    }

    @Test("The review model plays two different stories without carrying over the first highlight",
          .enabled(if: Bundle.main.url(forResource: "model", withExtension: "onnx", subdirectory: "melo-en") != nil))
    @MainActor
    func offlineStorySwitch() async throws {
        // Process-only override. Never change the language saved by the reviewer.
        let defaults = UserDefaults.standard
        let arguments = defaults.volatileDomain(forName: UserDefaults.argumentDomain)
        var english = arguments
        english["contentLanguage"] = "en"
        defaults.setVolatileDomain(english, forName: UserDefaults.argumentDomain)
        defer { defaults.setVolatileDomain(arguments, forName: UserDefaults.argumentDomain) }
        let model = BundledNarrationModelManager()
        _ = try #require(model.readyDirectory)
        let player = SpeechPlayer(modelManager: model)
        defer { player.stop() }
        var finished: [Int] = []
        player.onReadingFinished = { _, mode, passage, language in
            if mode == .story, language == .en, let passage { finished.append(passage) }
        }
        let entries = try #require(ZhuangziStoryCatalog.load()["zhuangzi.chapter.03"])
        let firstTwo = Array(entries.prefix(2))
        #expect(firstTwo.count == 2)
        let fixtureChapter = 93_003 // Keep test playback out of the reader’s real chapter history.
        for story in firstTwo {
            let lines = story.en.lines(in: .english)
            player.toggle(chapter: fixtureChapter, mode: .story, lines: lines, passageID: story.passageID)
            #expect(player.currentSegmentText == SpeechScript.segments(from: [story.en.title]).first)
            let deadline = ContinuousClock.now + .seconds(40)
            while player.spokenCount == 0 && player.currentSegmentProgress == 0 && ContinuousClock.now < deadline {
                try await Task.sleep(for: .milliseconds(80))
            }
            #expect(player.isPlaying && !player.isPreparing)
            #expect(player.spokenCount > 0 || player.currentSegmentProgress > 0)
            #expect(player.isActive(chapter: fixtureChapter, mode: .story, passageID: story.passageID))
            player.stop()
            #expect(!player.isPlaying && player.currentSegmentText == nil && player.currentSegmentProgress == 0)
        }
        #expect(finished.isEmpty) // Neither a voice switch nor a stop is a read receipt.
        player.start(chapter: fixtureChapter, mode: .story, lines: ["The bird flies."], passageID: 99)
        let finishDeadline = ContinuousClock.now + .seconds(35)
        while finished.isEmpty && ContinuousClock.now < finishDeadline {
            try await Task.sleep(for: .milliseconds(80))
        }
        #expect(finished == [99])
        #expect(!player.isPlaying)
    }
}
