import Testing
@testable import ZhuangziExperience

@Suite("Zhuangzi experience contracts")
struct ZhuangziExperienceTests {
    @Test("Original Text starts collapsed")
    func originalTextIsCollapsed() {
        var disclosure = OriginalTextDisclosure()
        #expect(!disclosure.isExpanded)
        disclosure.toggle()
        #expect(disclosure.isExpanded)
    }

    @Test("Parable Atlas searches aliases and composes filters")
    func atlasFiltering() {
        let catalog = ZhuangziDevelopmentCatalog.featured

        #expect(ParableAtlas.filter(catalog, using: ParableAtlasQuery(text: "Butcher Ding")).map(\.title) == ["Cook Ding"])
        #expect(ParableAtlas.filter(
            catalog,
            using: ParableAtlasQuery(theme: "Perspective", person: "Huizi", division: .outer)
        ).map(\.title) == ["The Happy Fish"])
    }

    @Test("All five development entries represent the approved free grants")
    func fiveFreeEntries() {
        let allAreFree = ZhuangziDevelopmentCatalog.featured.allSatisfy(\.isFree)
        #expect(ZhuangziDevelopmentCatalog.featured.count == 5)
        #expect(allAreFree)
    }

    @Test("Unlock remains available regardless of free-story progress")
    func unlockAvailability() {
        #expect(ZhuangziPurchasePolicy.canStartPurchase(
            isUnlocked: false,
            isLoading: false,
            isPurchasing: false
        ))
        #expect(!ZhuangziPurchasePolicy.canStartPurchase(
            isUnlocked: true,
            isLoading: false,
            isPurchasing: false
        ))
    }

    @Test("Chinese review master contains all 33 complete chapters")
    func chineseReviewCatalogIsComplete() throws {
        let chapters = try ZhuangziChineseReviewCatalog.load()

        #expect(chapters.count == 33)
        #expect(chapters.map(\.number) == Array(1 ... 33))
        #expect(Set(chapters.map(\.id)).count == 33)
        #expect(chapters.prefix(7).allSatisfy { $0.division == .inner })
        #expect(chapters.dropFirst(7).prefix(15).allSatisfy { $0.division == .outer })
        #expect(chapters.suffix(11).allSatisfy { $0.division == .miscellaneous })

        for chapter in chapters {
            #expect(!chapter.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            #expect(chapter.overview.count >= 40)
            #expect(chapter.insight.count >= 40)
            #expect(chapter.originalText.count >= 100)
            #expect(chapter.sourceURL.host == "zh.wikisource.org")
        }
    }

    @Test("Every Chinese chapter has aligned vernacular and editorial layers")
    func everyChineseChapterHasAlignedEditorialLayers() throws {
        let chapters = try ZhuangziChineseReviewCatalog.load()

        for chapter in chapters {
            #expect(chapter.vernacularParagraphs.count == chapter.originalParagraphs.count)
            #expect(chapter.vernacularText.count >= 400)
            #expect(chapter.insightParagraphs.count >= 6)
            #expect(chapter.insight.count >= 400)
        }
    }

    @Test("Chinese source text contains no unresolved editorial markup")
    func chineseSourceTextHasNoEditorialMarkup() throws {
        let chapters = try ZhuangziChineseReviewCatalog.load()

        for chapter in chapters {
            for artifact in ["■{", "[", "]", "(", ")", "x韲x*", "*"] {
                #expect(!chapter.originalText.contains(artifact))
            }
        }

        let chapter1 = try #require(chapters.first { $0.number == 1 })
        let chapter3 = try #require(chapters.first { $0.number == 3 })
        let chapter9 = try #require(chapters.first { $0.number == 9 })
        let chapter17 = try #require(chapters.first { $0.number == 17 })
        let chapter27 = try #require(chapters.first { $0.number == 27 })

        #expect(chapter1.originalText.contains("三餐而反"))
        #expect(chapter3.originalText.contains("奏刀騞然"))
        #expect(chapter9.originalText.contains("刻之雒之"))
        #expect(chapter17.originalText.contains("吾在天地之间"))
        #expect(chapter17.originalText.contains("知豪末"))
        #expect(chapter27.originalText.contains("向也括而今也被发"))
        #expect(chapter27.originalText.contains("以有待者乎"))
    }

    @Test("Reviewed long chapters retain a complete vernacular reading")
    func reviewedLongChaptersRetainCompleteVernacularReading() throws {
        let chapters = try ZhuangziChineseReviewCatalog.load()

        for number in [4, 6, 29, 33] {
            let chapter = try #require(chapters.first { $0.number == number })
            #expect(chapter.vernacularText.count * 10 >= chapter.originalText.count * 9)
        }
    }

    @Test("Chinese review master preserves the canonical chapter order")
    func chineseReviewCatalogChapterOrder() throws {
        let expectedTitles = [
            "逍遥游", "齐物论", "养生主", "人间世", "德充符", "大宗师", "应帝王",
            "骈拇", "马蹄", "胠箧", "在宥", "天地", "天道", "天运", "刻意", "缮性",
            "秋水", "至乐", "达生", "山木", "田子方", "知北游", "庚桑楚", "徐无鬼",
            "则阳", "外物", "寓言", "让王", "盗跖", "说剑", "渔父", "列御寇", "天下",
        ]

        #expect(try ZhuangziChineseReviewCatalog.load().map(\.title) == expectedTitles)
    }

    @Test("Free and Easy Wandering has full editorial commentary")
    func freeAndEasyWanderingHasFormalCommentary() throws {
        let chapter = try #require(ZhuangziChineseReviewCatalog.load().first)

        #expect(chapter.insight.count >= 1_200)
        #expect(chapter.insightParagraphs.count == 10)
        for anchor in ["有所待", "无所待", "无己", "无功", "无名", "五石之瓠", "无用"] {
            #expect(chapter.insight.contains(anchor))
        }
    }

    @Test("Free and Easy Wandering includes a complete vernacular reading")
    func freeAndEasyWanderingHasVernacularText() throws {
        let chapter = try #require(ZhuangziChineseReviewCatalog.load().first)

        #expect(chapter.vernacularParagraphs.count == chapter.originalParagraphs.count)
        #expect(chapter.vernacularText.count >= 2_000)
        for anchor in ["北海", "宋荣子", "许由", "藐姑射山", "防手皲裂的药", "人们叫它樗"] {
            #expect(chapter.vernacularText.contains(anchor))
        }
        for translationese in ["它大得不知道有几千里", "才算真正乘上风势", "仍有一个没有立稳的地方"] {
            #expect(!chapter.vernacularText.contains(translationese))
        }
        #expect(chapter.vernacularText.hasPrefix("北海有一条鱼，名叫鲲。鲲大得惊人"))
    }

    @Test("The Equality of Things has complete Chinese review layers")
    func equalityOfThingsHasCompleteChineseReviewLayers() throws {
        let chapter = try #require(
            ZhuangziChineseReviewCatalog.load().first { $0.number == 2 }
        )

        #expect(chapter.vernacularParagraphs.count == chapter.originalParagraphs.count)
        #expect(chapter.vernacularParagraphs.count == 12)
        #expect(chapter.vernacularText.count >= 5_000)
        #expect(chapter.insightParagraphs.count == 10)
        #expect(chapter.insight.count >= 1_000)

        for anchor in ["南郭子綦", "道的枢纽", "朝三", "王倪", "丽姬", "庄周梦见自己变成蝴蝶"] {
            #expect(chapter.vernacularText.contains(anchor))
        }
        for anchor in ["吾丧我", "天籁", "成心", "道枢", "两行", "物化"] {
            #expect(chapter.insight.contains(anchor))
        }
        for syntheticPattern in ["此外", "至关重要", "不仅", "——"] {
            #expect(!chapter.vernacularText.contains(syntheticPattern))
            #expect(!chapter.insight.contains(syntheticPattern))
        }
    }

    @Test("Nourishing Life has complete Chinese review layers")
    func nourishingLifeHasCompleteChineseReviewLayers() throws {
        let chapter = try #require(
            ZhuangziChineseReviewCatalog.load().first { $0.number == 3 }
        )

        #expect(chapter.vernacularParagraphs.count == chapter.originalParagraphs.count)
        #expect(chapter.vernacularParagraphs.count == 4)
        #expect(chapter.vernacularText.count >= 1_100)
        #expect(chapter.insightParagraphs.count == 8)
        #expect(chapter.insight.count >= 850)

        for anchor in ["庖丁", "十九年", "右师", "水泽中的野鸡", "秦失", "柴烧尽了"] {
            #expect(chapter.vernacularText.contains(anchor))
        }
        for anchor in ["缘督以为经", "依乎天理", "每至于族", "安时而处顺", "生有涯"] {
            #expect(chapter.insight.contains(anchor))
        }
        for syntheticPattern in ["此外", "至关重要", "不仅", "——"] {
            #expect(!chapter.vernacularText.contains(syntheticPattern))
            #expect(!chapter.insight.contains(syntheticPattern))
        }
    }

    @Test("Free and Easy Wandering glossary is review ready")
    func freeAndEasyWanderingGlossaryIsReviewReady() throws {
        let chapter = try #require(ZhuangziChineseReviewCatalog.load().first)

        #expect(chapter.glossary.count >= 40)
        #expect(Set(chapter.glossary.map(\.id)).count == chapter.glossary.count)
        #expect(Set(chapter.glossary.map(\.term)).count == chapter.glossary.count)
        for term in ["北冥", "鲲", "抟扶摇", "夭阏", "蟪蛄", "斥鴳", "藐姑射", "洴澼絖", "樗", "罔罟"] {
            let entry = try #require(chapter.glossary.first { $0.term == term })
            #expect(!entry.pinyin.isEmpty)
            #expect(entry.definition.count >= 8)
        }
    }

    @Test("Every Chinese chapter has a usable contextual glossary")
    func everyChineseChapterHasAUsableContextualGlossary() throws {
        let chapters = try ZhuangziChineseReviewCatalog.load()

        for chapter in chapters {
            let entries = chapter.readerGlossary
            #expect(entries.count >= (chapter.number == 1 ? 40 : 6))
            #expect(Set(entries.map(\.id)).count == entries.count)
            #expect(Set(entries.map(\.term)).count == entries.count)

            for entry in entries {
                #expect(chapter.originalText.contains(entry.term))
                #expect(!entry.pinyin.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                #expect(entry.definition.count >= 6)
            }
        }
    }

    @Test("Glossary annotation keeps the paragraph intact and links known terms")
    func glossaryAnnotation() throws {
        let chapter = try #require(ZhuangziChineseReviewCatalog.load().first)
        let text = "北冥有鱼，其名为鲲。"
        let segments = ZhuangziGlossary.segments(in: text, entries: chapter.glossary)

        #expect(segments.map(\.text).joined() == text)
        #expect(segments.compactMap(\.entry?.term) == ["北冥", "鲲"])

        let entry = try #require(chapter.glossary.first { $0.term == "北冥" })
        let url = try #require(ZhuangziGlossary.linkURL(for: entry))
        #expect(ZhuangziGlossary.entryID(from: url) == entry.id)
    }

    @Test("Glossary annotation can be disabled without changing the source text")
    func glossaryAnnotationCanBeDisabled() throws {
        let chapter = try #require(ZhuangziChineseReviewCatalog.load().first)
        let text = "北冥有鱼，其名为鲲。"
        let segments = ZhuangziGlossary.segments(
            in: text,
            entries: chapter.glossary,
            highlightsEnabled: false
        )

        #expect(segments == [ZhuangziGlossarySegment(text: text, entry: nil)])
    }

    @Test("Reader remembers each layer and aligns an unvisited parallel layer")
    func readerLayerPositions() {
        var positions = ZhuangziReaderPositionState()

        positions.update(.paragraph(7), for: .original)
        // A paged TabView can lay out an off-screen page before the reader visits it.
        // That layout callback must not defeat first-visit paragraph alignment.
        positions.update(.header, for: .vernacular)
        positions.prepareSelection(from: .original, to: .vernacular)
        #expect(positions.position(for: .vernacular) == .paragraph(7))

        positions.update(.paragraph(10), for: .vernacular)
        positions.prepareSelection(from: .vernacular, to: .original)
        #expect(positions.position(for: .original) == .paragraph(7))
        #expect(positions.position(for: .vernacular) == .paragraph(10))

        positions.prepareSelection(from: .original, to: .insight)
        #expect(positions.position(for: .insight) == nil)
        positions.reset()
        #expect(positions.position(for: .original) == nil)
        #expect(positions.position(for: .vernacular) == nil)
    }

    @Test("Reader hides the guide and starts with the original text")
    func readerSections() {
        #expect(ChineseReaderSection.allCases == [.original, .vernacular, .insight, .story])
        #expect(ChineseReaderSection.sections(for: .chinese) == [.original, .vernacular, .insight, .story])
        #expect(ChineseReaderSection.sections(for: .english) == [.original, .insight, .story])
        #expect(ChineseReaderSection.defaultSection == .original)
    }

    @Test("Each chapter offers multiple distinct bilingual entries in source order, each with its own wisdom")
    func completeStories() throws {
        let stories = try ZhuangziStoryCatalog.load()
        let chapters = try ZhuangziChineseReviewCatalog.load()
        #expect(Set(stories.keys) == Set(chapters.map(\.id)))
        let all = stories.values.flatMap { $0 }
        #expect(Set(all.map(\.id)).count == all.count)
        #expect(Set(all.map(\.zh.title)).count == all.count)
        #expect(Set(all.map(\.en.title)).count == all.count)
        #expect(Set(all.flatMap(\.zh.wisdom)).count == all.flatMap(\.zh.wisdom).count)
        #expect(Set(all.flatMap(\.en.wisdom)).count == all.flatMap(\.en.wisdom).count)
        #expect(ChineseReaderSection.story.readingMode == .story)
        for chapter in chapters {
            let entries = try #require(stories[chapter.id])
            #expect(entries.count >= 2)
            var previous = chapter.originalText.startIndex
            for entry in entries {
                let anchor = try #require(chapter.originalText.range(of: entry.sourceAnchor))
                #expect(entry.sourceAnchor.count >= 3 && anchor.lowerBound >= previous)
                #expect(chapter.originalText[anchor.upperBound...].range(of: entry.sourceAnchor) == nil)
                previous = anchor.upperBound
                for language in ZhuangziAppLanguage.allCases {
                    let edition = entry.edition(for: language)
                    #expect(edition.paragraphs.count >= 2 && !edition.wisdom.isEmpty)
                    let lines = edition.lines(in: language)
                    #expect(lines.allSatisfy { !$0.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty })
                    #expect(lines.first == edition.title)
                    #expect(lines[edition.wisdomHeadingIndex] == language.pick(zh: "蕴含的智慧", en: "The wisdom in the story"))
                    #expect(Array(lines.suffix(edition.wisdom.count)) == edition.wisdom)
                }
            }
        }
    }

    @Test("English review exposes all 33 completed chapters")
    func englishReviewAvailability() throws {
        let chineseChapters = try ZhuangziChineseReviewCatalog.load()
        let englishChapters = ZhuangziEnglishReviewCatalog.availableChapters(from: chineseChapters)

        #expect(englishChapters.map(\.id) == chineseChapters.map(\.id))
        #expect(englishChapters.first?.localizedTitle(for: .english) == "Free and Easy Wandering")
        #expect(englishChapters.last?.localizedTitle(for: .english) == "All Under Heaven")
        #expect(chineseChapters.count == 33)
    }

    @Test("Free and Easy Wandering has complete natural English layers")
    func freeAndEasyWanderingEnglishContent() throws {
        let content = try #require(ZhuangziEnglishReviewCatalog.content(for: "zhuangzi.chapter.01"))

        #expect(content.textParagraphs.count == 7)
        #expect(content.plainTextParagraphs.count == 7)
        #expect(content.reflectionParagraphs.count >= 8)
        #expect(content.readingTextParagraphs.count >= 14)
        #expect(content.readingTextParagraphs.allSatisfy { $0.count <= 620 })
        #expect(content.text.count >= 4_000)
        #expect(content.plainText.count >= 4_000)
        #expect(content.reflection.count >= 6_000)
        #expect(content.title == "Free and Easy Wandering")

        let editorialText = [content.title, content.overview, content.text,
                             content.plainText, content.reflection].joined(separator: "\n")
        #expect(!editorialText.contains("—"))
        #expect(!editorialText.contains("–"))
    }

    @Test("The remaining 32 chapters have aligned natural English reflections")
    func remainingEnglishReflectionsAreComplete() throws {
        let chineseChapters = try ZhuangziChineseReviewCatalog.load()
        let reflections = try ZhuangziEnglishReflectionCatalog.load()

        #expect(reflections.count == 32)
        #expect(reflections.map(\.number) == Array(2 ... 33))
        #expect(reflections.map(\.id) == chineseChapters.dropFirst().map(\.id))
        #expect(Set(reflections.map(\.id)).count == 32)

        let syntheticPatterns = [
            "—", "–", " -- ", "Additionally", "Crucial", "Delve",
            "Pivotal", "Showcase", "Tapestry", "At its core",
            "The real question", "What really matters", "Not only",
        ]

        for content in reflections {
            #expect(!content.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            #expect(content.paragraphs.count >= 6)
            #expect(content.reflection.count >= 2_000)
            for pattern in syntheticPatterns {
                #expect(!content.reflection.localizedCaseInsensitiveContains(pattern))
            }
        }
    }

    @Test("The remaining 32 chapters have complete aligned English texts")
    func remainingEnglishTextsAreComplete() throws {
        let chineseChapters = try ZhuangziChineseReviewCatalog.load()
        let texts = try ZhuangziEnglishTextCatalog.load()

        #expect(texts.count == 32)
        #expect(texts.map(\.number) == Array(2 ... 33))
        #expect(texts.map(\.id) == chineseChapters.dropFirst().map(\.id))
        #expect(Set(texts.map(\.id)).count == 32)

        for content in texts {
            #expect(!content.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            #expect(!content.overview.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            #expect(content.text.count >= 3_500)
            #expect(content.estimatedMinutes >= 3)
            #expect(!content.text.contains("—"))
            #expect(!content.text.contains("–"))
            #expect(!content.text.contains("[Summary by"))
            #expect(!content.text.contains("[This chapter"))
        }
    }

    @Test("Every chapter has complete English text and reflection layers")
    func englishEditorialCoverageIsComplete() throws {
        let chineseChapters = try ZhuangziChineseReviewCatalog.load()
        let availableChapters = ZhuangziEnglishReviewCatalog.availableChapters(from: chineseChapters)

        #expect(availableChapters.map(\.id) == chineseChapters.map(\.id))
        for chapter in chineseChapters {
            let content = try #require(ZhuangziEnglishReviewCatalog.content(for: chapter.id))
            let reflection = try #require(
                ZhuangziEnglishReflectionCatalog.reflection(for: chapter.id)
            )
            #expect(content.text.count >= 3_500)
            #expect(reflection.count >= 2_000)
            if chapter.number > 1 {
                #expect(content.plainText.isEmpty)
                #expect(content.plainTextParagraphs.isEmpty)
            }
        }
    }

    @Test("Language copy and reader labels switch together")
    func bilingualLabels() {
        #expect(ZhuangziAppLanguage.chinese.pick(zh: "原文", en: "Text") == "原文")
        #expect(ZhuangziAppLanguage.english.pick(zh: "原文", en: "Text") == "Text")
        #expect(ChineseReaderSection.original.title(for: .english) == "Text")
        #expect(ChineseReaderSection.insight.title(for: .english) == "Reflection")
    }

    @Test("English reading rhythm scales with the selected text size")
    func englishReadingTypography() {
        let standard = ZhuangziEnglishReadingTypography(fontSize: 19)
        let extraLarge = ZhuangziEnglishReadingTypography(fontSize: 26)

        #expect(abs(standard.targetLineHeight - 27.74) < 0.001)
        #expect(abs(standard.paragraphSpacing - 20.9) < 0.001)
        #expect(standard.lineSpacing > 0)
        #expect(abs(extraLarge.targetLineHeight - 37.96) < 0.001)
        #expect(abs(extraLarge.paragraphSpacing - 28.6) < 0.001)
        #expect(extraLarge.lineSpacing > standard.lineSpacing)
    }

    @Test("English narration progress accumulates across visible paragraphs")
    func englishNarrationHighlightProgress() throws {
        let paragraphs = [
            "The great bird rises. Then it turns toward the southern sea.",
            "A second paragraph begins here.",
        ]
        let layouts = ZhuangziNarrationProgress.lineLayouts(paragraphs)

        #expect(layouts.count == paragraphs.count)
        #expect(layouts[0].segments.count == 2)
        #expect(layouts[1].segmentStart == 2)

        let currentSegment = try #require(layouts[0].segments.last)
        let currentRange = try #require(paragraphs[0].range(of: currentSegment))
        let heardCharacters = currentSegment.count / 2
        let expectedEnd = paragraphs[0].index(
            currentRange.lowerBound,
            offsetBy: heardCharacters
        )
        let expectedCount = paragraphs[0].distance(
            from: paragraphs[0].startIndex,
            to: expectedEnd
        )

        #expect(ZhuangziNarrationProgress.highlightedCharacterCount(
            in: paragraphs[0],
            layout: layouts[0],
            spokenCount: 1,
            currentSegmentProgress: 0.5
        ) == expectedCount)
        #expect(ZhuangziNarrationProgress.highlightedCharacterCount(
            in: paragraphs[0],
            layout: layouts[0],
            spokenCount: 2,
            currentSegmentProgress: 0
        ) == paragraphs[0].count)
        #expect(ZhuangziNarrationProgress.highlightedCharacterCount(
            in: paragraphs[1],
            layout: layouts[1],
            spokenCount: 2,
            currentSegmentProgress: 0
        ) == 0)
    }
}
