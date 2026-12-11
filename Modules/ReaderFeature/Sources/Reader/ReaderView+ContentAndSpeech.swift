import Audio
import DaodejingContent
import DesignSystem
import SwiftUI

struct ReaderResumePrompt {
    let mode: ReadingMode
    let lines: [String]
    let spoken: Int
    let total: Int
}

private struct SpeechLineLayout {
    let segments: [String]
    let segmentStart: Int
}

private struct SpokenMatch {
    let range: Range<String.Index>
    let hiddenLeadingCharacters: Int
}

#if DEBUG
struct ListeningQAAnchor: Hashable {
    let line: Int
}
#endif

@MainActor
private extension View {
    @ViewBuilder func listeningQAAnchor(_ line: Int) -> some View {
        #if DEBUG
        if SpeechPlayer.isPrivateListeningQA { self.id(ListeningQAAnchor(line: line)) }
        else { self }
        #else
        self
        #endif
    }
}

extension ReaderView {
    #if DEBUG
    var listeningQAActiveAnchor: ListeningQAAnchor? {
        guard !needsGate, speech.isActive(chapter: currentNumber, mode: readingMode), let chapter else { return nil }
        let lines = mode == .original ? chapter.original : chapter.interpretationSpeechLines(quotePrefix: quoteSpeechPrefix)
        guard let index = speechLineLayouts(lines).firstIndex(where: { line in
            speech.spokenCount >= line.segmentStart && speech.spokenCount < line.segmentStart + line.segments.count
        }) else { return nil }
        return ListeningQAAnchor(line: index)
    }
    #endif

    @ViewBuilder
    func content(_ chapter: Chapter) -> some View {
        Text(lang.pick(
            chapter.book.title + " · 第\(chapter.chineseNumeral)章",
            "Tao Te Ching · " + lang.ui("Chapter %d", chapter.number)
        ))
        .font(DSFont.sans(11, weight: .medium)).tracking(4)
        .foregroundStyle(DSColor.accent)
        Text(chapter.title)
            .font(DSFont.serif(27, weight: .semibold))
            .foregroundStyle(DSColor.textPrimary)
            .padding(.top, 12)
            .padding(.bottom, 8)

        if needsGate {
            gateBody(chapter)
        } else {
            switch mode {
            case .original: originalBody(chapter)
            case .interpretation: interpretationBody(chapter)
            }
        }
    }

    /// Free teaser (first 白话 paragraph) above the trial gate / paywall.
    private func gateBody(_ chapter: Chapter) -> some View {
        VStack(alignment: .leading, spacing: 20) {
            if let teaser = chapter.vernacular.first {
                Text(teaser)
                    .font(DSFont.sans(bodySize)).lineSpacing(9)
                    .foregroundStyle(DSColor.textBody)
                    .mask(
                        LinearGradient(
                            colors: [.black, .black, .clear],
                            startPoint: .top,
                            endPoint: .bottom
                        )
                    )
            }
            if trial.remaining > 0 {
                TrialGateCard(remaining: trial.remaining) { spendFreeRead() }
                    .padding(.top, 4)
            } else {
                PaywallCard()
                    .padding(.top, 4)
            }
        }
    }

    /// Spend one of the reader's free reads on this chapter, revealing it.
    private func spendFreeRead() {
        _ = withAnimation(.easeInOut(duration: 0.3)) { trial.unlock(currentNumber) }
        library.recordProgress(chapterNumber: currentNumber, fraction: 0.25)
        prepareVisibleSpeech()
    }

    private func originalBody(_ chapter: Chapter) -> some View {
        let speechLines = speechLineLayouts(chapter.original)
        return VStack(alignment: .leading, spacing: 16) {
            ForEach(chapter.original.indices, id: \.self) { index in
                let line = chapter.original[index]
                VStack(alignment: .leading, spacing: 12) {
                    spokenText(line, speechLine: speechLines[index], baseColor: DSColor.textPrimary)
                        .font(DSFont.serif(bodySize + 1))
                        .lineSpacing(9)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .contentShape(Rectangle())
                        .onTapGesture { toggleReveal(index) }
                    if revealed.contains(index), index < chapter.vernacular.count {
                        HStack(alignment: .top, spacing: 12) {
                            Capsule().fill(DSColor.accent.opacity(0.6)).frame(width: 2.5)
                            Text(chapter.vernacular[index])
                                .font(DSFont.sans(bodySize - 1.5))
                                .lineSpacing(7)
                                .foregroundStyle(DSColor.textBody)
                        }
                        .transition(.opacity.combined(with: .move(edge: .top)))
                    }
                }
                .listeningQAAnchor(index)
            }
            Text(lang.pick("点按原文 · 白话就地渗开", "Tap a line to reveal its plain meaning"))
                .font(DSFont.sans(12)).foregroundStyle(DSColor.textFaint)
                .frame(maxWidth: .infinity)
                .padding(.top, 8)
        }
    }

    private func interpretationBody(_ chapter: Chapter) -> some View {
        let lines = chapter.interpretationSpeechLines(quotePrefix: quoteSpeechPrefix)
        let speechLines = speechLineLayouts(lines)
        let sectionOffsets = interpretationLineOffsets(chapter)
        return VStack(alignment: .leading, spacing: 26) {
            ForEach(chapter.interpretation) { section in
                let lineOffset = sectionOffsets[section.index] ?? 0
                let hasQuote = !(section.quote?.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty ?? true)
                VStack(alignment: .leading, spacing: 12) {
                    spokenText(
                        section.heading,
                        speechLine: speechLines[lineOffset],
                        baseColor: DSColor.textPrimary
                    )
                    .font(DSFont.serif(bodySize + 2.5, weight: .semibold))
                    .listeningQAAnchor(lineOffset)
                    if let quote = section.quote?.trimmingCharacters(in: .whitespacesAndNewlines),
                       !quote.isEmpty {
                        HStack(alignment: .top, spacing: 12) {
                            Capsule().fill(DSColor.accent.opacity(0.55)).frame(width: 2.5)
                            spokenText(
                                quote,
                                speechLine: speechLines[lineOffset + 1],
                                baseColor: DSColor.accentSoft
                            )
                            .font(DSFont.serif(bodySize)).lineSpacing(6)
                        }
                        .listeningQAAnchor(lineOffset + 1)
                    }
                    ForEach(section.paragraphs.indices, id: \.self) { paragraphIndex in
                        let paragraphOffset = lineOffset + 1 + (hasQuote ? 1 : 0) + paragraphIndex
                        spokenText(
                            section.paragraphs[paragraphIndex],
                            speechLine: speechLines[paragraphOffset],
                            baseColor: DSColor.textBody
                        )
                        .font(DSFont.sans(bodySize - 1)).lineSpacing(8)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .listeningQAAnchor(paragraphOffset)
                    }
                }
            }
        }
    }

    private func toggleReveal(_ index: Int) {
        withAnimation(.easeOut(duration: 0.3)) {
            if revealed.contains(index) { revealed.remove(index) } else { revealed.insert(index) }
        }
    }
}

extension ReaderView {
    /// The reading mode for speech follows the visible tab: 原文 reads the
    /// classical text, 解读 reads the interpretation.
    var readingMode: ReadingMode { mode == .interpretation ? .interpretation : .original }

    var activeVoiceID: String { lang == .en ? voiceEnId : voiceZhId }

    private var quoteSpeechPrefix: String {
        repository.speechQuotePrefix
    }

    /// Color everything already heard plus the fraction currently under the
    /// playhead. Typography is untouched: the motion comes from the gold edge
    /// advancing through the text, while earlier text remains gold.
    private func spokenText(
        _ text: String,
        speechLine: SpeechLineLayout,
        baseColor: Color
    ) -> Text {
        guard speech.isActive(chapter: currentNumber, mode: readingMode) else {
            return Text(text).foregroundColor(baseColor)
        }

        let localCompleted = min(
            speechLine.segments.count,
            max(0, speech.spokenCount - speechLine.segmentStart)
        )
        var highlightEnd = text.startIndex

        if localCompleted >= speechLine.segments.count,
           speech.spokenCount >= speechLine.segmentStart + speechLine.segments.count {
            highlightEnd = text.endIndex
        } else {
            for segment in speechLine.segments.prefix(localCompleted) {
                if let match = spokenMatch(in: text, spoken: segment),
                   match.range.upperBound > highlightEnd {
                    highlightEnd = match.range.upperBound
                }
            }

            let currentIndex = speech.spokenCount - speechLine.segmentStart
            if speechLine.segments.indices.contains(currentIndex),
               let match = spokenMatch(in: text, spoken: speechLine.segments[currentIndex]) {
                let segment = speechLine.segments[currentIndex]
                let heardCharacters = speech.highlightCharacterCount(for: segment)
                let visibleCharacters = min(
                    text[match.range].count,
                    max(0, heardCharacters - match.hiddenLeadingCharacters)
                )
                let partialEnd = text.index(
                    match.range.lowerBound,
                    offsetBy: visibleCharacters
                )
                if partialEnd > highlightEnd { highlightEnd = partialEnd }
            }
        }

        guard highlightEnd > text.startIndex else {
            return Text(text).foregroundColor(baseColor)
        }
        return Text(String(text[..<highlightEnd])).foregroundColor(DSColor.accentBright)
            + Text(String(text[highlightEnd...])).foregroundColor(baseColor)
    }

    private func spokenMatch(in text: String, spoken: String) -> SpokenMatch? {
        if let direct = text.range(of: spoken) {
            return SpokenMatch(range: direct, hiddenLeadingCharacters: 0)
        }
        guard spoken.hasPrefix(quoteSpeechPrefix) else { return nil }
        let quoteText = spoken.dropFirst(quoteSpeechPrefix.count)
            .trimmingCharacters(in: .whitespacesAndNewlines)
        guard !quoteText.isEmpty, let range = text.range(of: quoteText) else { return nil }
        return SpokenMatch(
            range: range,
            hiddenLeadingCharacters: max(0, spoken.count - quoteText.count)
        )
    }

    private func speechLineLayouts(_ lines: [String]) -> [SpeechLineLayout] {
        var segmentStart = 0
        return lines.map { line in
            let segments = SpeechScript.segments(from: [line])
            defer { segmentStart += segments.count }
            return SpeechLineLayout(segments: segments, segmentStart: segmentStart)
        }
    }

    private func interpretationLineOffsets(_ chapter: Chapter) -> [Int: Int] {
        var result: [Int: Int] = [:]
        var offset = 0
        for section in chapter.interpretation {
            result[section.index] = offset
            offset += 1
            if !(section.quote?.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty ?? true) {
                offset += 1
            }
            offset += section.paragraphs.count
        }
        return result
    }

    /// Lines to read aloud for the current tab.
    private func listenLines(_ chapter: Chapter) -> [String] {
        switch readingMode {
        case .interpretation:
            chapter.interpretationSpeechLines(
                quotePrefix: quoteSpeechPrefix
            )
        default:
            chapter.original
        }
    }

    /// Use the time the user naturally spends looking at a chapter to prepare
    /// a small audio runway. `SpeechPlayer` and the scheduler enforce the
    /// thermal/low-power and bounded-work limits.
    func prepareVisibleSpeech() {
        guard Features.audio, !needsGate, hasListeningAudio, let chapter else { return }
        speech.prepare(
            chapter: currentNumber,
            mode: readingMode,
            lines: listenLines(chapter)
        )
    }

    /// Start (or pause/resume) reading the current tab's text aloud. A saved
    /// part-way point asks 继续播放 or 从头开始 first.
    func listen() {
        guard hasListeningAudio, let chapter else { return }
        speech.rateScale = speechRate
        // Already loaded in this mode → plain pause/resume.
        if speech.isActive(chapter: currentNumber, mode: readingMode) {
            withAnimation(.easeOut(duration: 0.25)) {
                speech.toggle(chapter: currentNumber, mode: readingMode, lines: listenLines(chapter))
            }
            return
        }
        let lines = listenLines(chapter)
        if let saved = speech.savedProgress(chapter: currentNumber, mode: readingMode) {
            resumePrompt = ReaderResumePrompt(
                mode: readingMode,
                lines: lines,
                spoken: saved.spoken,
                total: saved.total
            )
            showResumePrompt = true
            return
        }
        startListening(mode: readingMode, lines: lines, from: 0)
    }

    func startListening(mode: ReadingMode, lines: [String], from index: Int) {
        withAnimation(.easeOut(duration: 0.25)) {
            speech.start(chapter: currentNumber, mode: mode, lines: lines, startIndex: index)
        }
    }
}
