import Testing
@testable import DaodejingContent

@Suite("DaodejingContent")
struct ContentTests {
    let repo = BundledContentRepository()

    @Test("Regional editions resolve independently and unfinished editions stay hidden")
    func regionalEditions() {
        let available: [ContentLanguage] = [.en, .de, .fr, .es, .it, .ptPortugal, .ptBrazil]
        #expect(ContentLanguage.preferredEdition(for: ["pt-BR"], available: available) == .ptBrazil)
        #expect(ContentLanguage.preferredEdition(for: ["pt-PT"], available: available) == .ptPortugal)
        #expect(ContentLanguage.preferredEdition(for: ["fr-CA"], available: available) == .fr)
        #expect(ContentLanguage.preferredEdition(for: ["nl-NL", "de-AT"], available: available) == .de)
        #expect(ContentLanguage.preferredEdition(for: ["pt-BR"], available: [.en, .ptPortugal]) == .en)
        #expect(!ContentLanguage.availableEditions.contains(.zh))
        for edition in ContentLanguage.availableEditions {
            #expect(BundledContentRepository(language: edition).allChapters().count == 81)
        }
        #expect(ContentLanguage.ptPortugal.usesRecordedNarration)
        #expect(!ContentLanguage.en.usesRecordedNarration)
    }

    @Test("Chapters load from the bundled JSON")
    func loads() {
        #expect(!repo.allChapters().isEmpty)
    }

    @Test("Chapters are sorted and well-formed")
    func wellFormed() {
        for chapter in repo.allChapters() {
            #expect((1 ... 81).contains(chapter.number))
            #expect(!chapter.title.isEmpty)
            #expect(!chapter.original.isEmpty)
            #expect(!chapter.vernacular.isEmpty)
            #expect(!chapter.firstOriginalLine.isEmpty)
        }
    }

    @Test("Book mapping splits 道经 / 德经 at 37")
    func bookMapping() {
        #expect(repo.chapter(1)?.book == .dao)
        #expect(repo.chapter(37)?.book == .dao)
        #expect(repo.chapter(78)?.book == .de)
        #expect(Book.of(chapterNumber: 38) == .de)
    }

    @Test("Sentence pairs fall back to zipped paragraphs")
    func sentencePairs() {
        let ch1 = repo.chapter(1)
        #expect(ch1?.sentencePairs.isEmpty == false)
        // Chapter 8 authored fine-grained pairs.
        #expect((repo.chapter(8)?.sentencePairs.count ?? 0) >= 4)
    }

    @Test("Interpretation speech inserts its source text before commentary")
    func interpretationSpeech() throws {
        let chapter = try #require(repo.chapter(1))
        let lines = chapter.interpretationSpeechLines(quotePrefix: "原文是：")
        let headingIndex = try #require(lines.firstIndex(of: "无与有"))

        #expect(lines[headingIndex + 1] == "原文是：无名天地之始，有名万物之母。")
        #expect(lines[headingIndex + 2].hasPrefix("上句说道不可言"))
        // 导读 has no source quote and still flows directly into its commentary.
        #expect(lines[0] == "导读")
        #expect(lines[1].hasPrefix("全书从这里开门"))
    }

    @Test("English interpretation uses a natural source-text transition")
    func englishInterpretationSpeech() throws {
        let english = BundledContentRepository(language: .en)
        let chapter = try #require(english.chapter(1))
        #expect(english.speechQuotePrefix == "The original passage reads: ")
        let lines = chapter.interpretationSpeechLines(
            quotePrefix: english.speechQuotePrefix
        )
        let headingIndex = try #require(lines.firstIndex(of: "Nothing and something"))

        #expect(lines[headingIndex + 1].hasPrefix("The original passage reads: (Conceived of as)"))
        #expect(lines[headingIndex + 2].hasPrefix("Having just said the Way can't be spoken"))
    }

    @Test("Chapter 38 keeps each Text reading and reads its variant note in Reflection")
    func chapter38VariantNote() throws {
        let chinese = try #require(BundledContentRepository(language: .zh).chapter(38))
        let english = try #require(BundledContentRepository(language: .en).chapter(38))
        #expect(chinese.original.joined().contains("下德无为而有以为"))
        #expect(!chinese.original.joined().contains("下德为之而有以为"))
        #expect(english.original.joined().contains("were (always) doing"))

        let chineseSection = try #require(chinese.interpretation.first { $0.index == 1 })
        let englishSection = try #require(english.interpretation.first { $0.index == 1 })
        let chineseNote = try #require(chineseSection.paragraphs.last)
        let englishNote = try #require(englishSection.paragraphs.last)
        #expect(chineseNote.hasPrefix("异文说明："))
        #expect(chineseNote.contains("下德为之而有以为"))
        #expect(englishNote.hasPrefix("Textual note:"))
        #expect(englishNote.contains("The English Text follows that second reading."))
        #expect(chinese.interpretationSpeechLines(quotePrefix: "原文是：").filter { $0 == chineseNote }.count == 1)
        #expect(english.interpretationSpeechLines(quotePrefix: "The original passage reads: ").filter { $0 == englishNote }.count == 1)
        #expect(!chinese.original.contains(chineseNote))
        #expect(!english.original.contains(englishNote))
    }

    @Test("Chinese numerals convert correctly")
    func numerals() {
        #expect(ChineseNumber.of(1) == "一")
        #expect(ChineseNumber.of(8) == "八")
        #expect(ChineseNumber.of(10) == "十")
        #expect(ChineseNumber.of(16) == "十六")
        #expect(ChineseNumber.of(37) == "三十七")
        #expect(ChineseNumber.of(81) == "八十一")
    }

    @Test("Search matches original and vernacular")
    func search() {
        #expect(repo.search("上善若水").contains { $0.number == 8 })
        #expect(repo.search("自知").contains { $0.number == 33 })
        #expect(repo.search("").count == repo.allChapters().count)
    }
}
