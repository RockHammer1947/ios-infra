import Audio
import Purchases
import SwiftUI

enum ZhuangziReadingTextSize: String, CaseIterable, Identifiable {
    case standard = "标准"
    case large = "较大"
    case extraLarge = "特大"

    var id: String { rawValue }

    var pointSize: CGFloat {
        switch self {
        case .standard: 19
        case .large: 22
        case .extraLarge: 26
        }
    }

    func title(for language: ZhuangziAppLanguage) -> String {
        switch self {
        case .standard: language.pick(zh: "标准", en: "Standard")
        case .large: language.pick(zh: "较大", en: "Large")
        case .extraLarge: language.pick(zh: "特大", en: "Extra Large")
        }
    }
}

struct ZhuangziSettingsView: View {
    @Environment(StoreModel.self) private var store
    @Environment(ZhuangziChapterAccess.self) private var chapterAccess
    @State private var storeMessage: String?
    @Bindable var saved: ZhuangziSavedStore
    @Environment(SpeechPlayer.self) private var speech
    @Environment(VoiceAudition.self) private var audition
    @Environment(NarrationPreparationModel.self) private var narrationPreparation
    @AppStorage("contentLanguage") private var languageRaw = ZhuangziAppLanguage.english.rawValue
    @AppStorage("zhuangzi.review.textSize") private var textSize = ZhuangziReadingTextSize.standard.rawValue
    @AppStorage("zhuangzi.reader.glossaryHighlightsEnabled") private var glossaryHighlightsEnabled = true
    @AppStorage("speechRate") private var speechRate = 1.0
    @AppStorage("ttsVoice.en") private var englishVoiceID = TTSVoice.english[0].id
    @State private var showClearConfirmation = false

    private var language: ZhuangziAppLanguage {
        ZhuangziAppLanguage(rawValue: languageRaw) ?? .chinese
    }

    var body: some View {
        Form {
            Section(language.pick(zh: "全书解锁", en: "Full Book")) {
                if store.isUnlocked {
                    Label(language.pick(zh: "全书已解锁", en: "Full book unlocked"), systemImage: "checkmark.circle")
                } else {
                    Text(language.pick(zh: "已选免费篇章：\(chapterAccess.selected.count)/3", en: "Free chapters chosen: \(chapterAccess.selected.count)/3"))
                    Button(language.pick(zh: "一次解锁全书", en: "Unlock the full book") + (store.primaryDisplayPrice.map { " · " + $0 } ?? "")) {
                        Task {
                            let outcome = await store.purchasePrimary()
                            switch outcome {
                            case .purchased, .cancelled: storeMessage = nil
                            case .pending: storeMessage = language.pick(zh: "购买待确认。", en: "Your purchase is pending approval.")
                            default: storeMessage = language.pick(zh: "购买暂未完成，请检查网络后重试。", en: "Purchase could not be completed. Please try again.")
                            }
                        }
                    }
                    .disabled(!store.canPurchase)
                }
                Button(language.pick(zh: "恢复购买", en: "Restore Purchases")) {
                    Task {
                        let restored = await store.restore()
                        storeMessage = restored && store.isUnlocked ? nil : language.pick(zh: "尚未恢复到已完成的购买，请确认商店账号后重试。", en: "No purchase was restored. Check your App Store account and try again.")
                    }
                }
                .disabled(store.isRestoring)
                if let storeMessage { Text(storeMessage).font(.footnote) }
                Text(language.pick(zh: "一次购买，无订阅。", en: "One purchase. No subscription.")).font(.footnote)
            }
            Section(language.pick(zh: "语言", en: "Language")) {
                Picker(language.pick(zh: "内容语言", en: "Reading language"), selection: $languageRaw) {
                    Text("中文").tag(ZhuangziAppLanguage.chinese.rawValue)
                    Text("English").tag(ZhuangziAppLanguage.english.rawValue)
                }
                .pickerStyle(.segmented)
                .accessibilityIdentifier("zhuangzi.settings.language")

                Text(language.pick(
                    zh: "中文与英文均已开放完整 33 篇。英文版提供正文、解读与离线朗读。",
                    en: "All 33 chapters are available in English with reading text, reflection, and offline narration."
                ))
                .font(.footnote)
                .foregroundStyle(.secondary)
            }

            Section(language.pick(zh: "阅读", en: "Reading")) {
                Picker(language.pick(zh: "正文字号", en: "Text size"), selection: $textSize) {
                    ForEach(ZhuangziReadingTextSize.allCases) { size in
                        Text(size.title(for: language)).tag(size.rawValue)
                    }
                }
                if language == .chinese {
                    Toggle("生僻字词提示", isOn: $glossaryHighlightsEnabled)
                        .accessibilityIdentifier("zhuangzi.settings.glossary-highlights")
                    Text("开启后，原文中的生僻字词会浅色标记，点按可查看读音和语境释义。")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                }
                Button(language.pick(zh: "清除全部书签", en: "Clear All Bookmarks"), role: .destructive) {
                    showClearConfirmation = true
                }
                .disabled(saved.savedIDs.isEmpty)
            }

            if language == .english {
                narrationSection
            } else {
                Section("朗读") {
                    LabeledContent("中文朗读", value: "尚未接入")
                    Text("本轮先接入英文离线朗读。中文内容仍可完整阅读，后续再加入中文声音。")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                }
            }

            Section(language.pick(zh: "隐私", en: "Privacy")) {
                Link(
                    language.pick(zh: "隐私政策", en: "Privacy Policy"),
                    destination: URL(string: "https://rockhammerlabs.com/zhuangzi/privacy/")!
                )
                Text(language.pick(
                    zh: "本版本不上传使用统计。本机诊断报告仅保存在设备上，不由本应用上传。",
                    en: "This version does not send usage analytics. App diagnostic reports stay on your device and are not uploaded by the app."
                ))
                .font(.footnote)
                .foregroundStyle(.secondary)
            }

            Section(language.pick(zh: "内容来源", en: "Source")) {
                Link(
                    language.pick(zh: "维基文库 · 公版《庄子》", en: "Project Gutenberg · Zhuangzi"),
                    destination: language == .english
                        ? URL(string: "https://www.gutenberg.org/ebooks/59709") ?? URL.temporaryDirectory
                        : URL(string: "https://zh.wikisource.org/wiki/莊子") ?? URL.temporaryDirectory
                )
                Text(language.pick(
                    zh: "古文原作属于公有领域。白话与解读由项目独立编写。",
                    en: "The classical source and English translation scaffold are in the public domain. The reading text has been modernized, and the reflections are original editorial work."
                ))
                .font(.footnote)
                .foregroundStyle(.secondary)
            }

            Section(language.pick(zh: "关于", en: "About")) {
                Link(
                    language.pick(zh: "联系支持", en: "Contact Support"),
                    destination: URL(string: "https://rockhammerlabs.com/zhuangzi/support/")!
                )
                NavigationLink(language.pick(zh: "第三方许可", en: "Third-Party Notices")) {
                    List {
                        NavigationLink(language.pick(zh: "原生语音库与模型", en: "Native Libraries & Model")) {
                            noticeDocument(
                                title: language.pick(zh: "原生语音库与模型", en: "Native Libraries & Model"),
                                resource: "THIRD_PARTY_NOTICES"
                            )
                        }
                        NavigationLink("ONNX Runtime") {
                            noticeDocument(title: "ONNX Runtime", resource: "ONNXRUNTIME_THIRD_PARTY_NOTICES")
                        }
                    }
                    .navigationTitle(language.pick(zh: "第三方许可", en: "Third-Party Notices"))
                    .navigationBarTitleDisplayMode(.inline)
                }
            }
        }
        .scrollContentBackground(.hidden)
        .background(ZhuangziTheme.background)
        .navigationTitle(language.pick(zh: "设置", en: "Settings"))
        .onChange(of: languageRaw) { _, _ in
            speech.stop()
            audition.stop()
        }
        .onChange(of: speechRate) { _, value in
            speech.rateScale = value
        }
        .onDisappear { audition.stop() }
        .confirmationDialog(
            language.pick(zh: "清除全部书签？", en: "Clear all bookmarks?"),
            isPresented: $showClearConfirmation
        ) {
            Button(language.pick(zh: "清除", en: "Clear"), role: .destructive, action: saved.removeAll)
            Button(language.pick(zh: "取消", en: "Cancel"), role: .cancel) {}
        }
    }

    private func noticeDocument(title: String, resource: String) -> some View {
        // Lay out paragraphs as needed instead of one 400 KB text view.
        let paragraphs = thirdPartyNotices(resource: resource).components(separatedBy: "\n\n")
        return ScrollView {
            LazyVStack(alignment: .leading, spacing: 12) {
                ForEach(paragraphs.indices, id: \.self) { index in
                    Text(paragraphs[index])
                        .font(.footnote.monospaced())
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .textSelection(.enabled)
                }
            }
            .padding()
        }
        .background(ZhuangziTheme.background)
        .navigationTitle(title)
        .navigationBarTitleDisplayMode(.inline)
    }

    private func thirdPartyNotices(resource: String) -> String {
        guard let url = Bundle.main.url(forResource: resource, withExtension: "txt"),
              let text = try? String(contentsOf: url, encoding: .utf8) else {
            return language.pick(
                zh: "暂时无法读取许可说明，请联系 hello@rockhammerlabs.com。",
                en: "Notices could not be loaded. Please contact hello@rockhammerlabs.com."
            )
        }
        return text
    }

    private var narrationSection: some View {
        Section("Narration") {
            LabeledContent("Offline voice", value: narrationPreparation.statusText)
                .accessibilityElement(children: .ignore)
                .accessibilityLabel("Offline voice")
                .accessibilityValue(narrationPreparation.statusText)
                .accessibilityIdentifier("zhuangzi.review.narrationStatus")
            if !narrationPreparation.isReady {
                let state = narrationPreparation.downloadState
                if state.phase == .downloading, let progress = state.progress {
                    ProgressView(value: progress).accessibilityLabel("Narration preparation progress")
                } else if !narrationPreparation.hasApproval || narrationPreparation.isWaitingForWiFi
                            || state.canRetry || state.phase == .notInstalled || state.phase == .waitingForNetwork {
                    Button(state.canRetry ? "Try Again" : narrationPreparation.isWaitingForWiFi ? "Download Options" : "Prepare Narration") {
                        narrationPreparation.requestPreparation(trigger: .settingsPrepare)
                    }
                }
            }

            VStack(alignment: .leading, spacing: 8) {
                Slider(value: $speechRate, in: 0.7 ... 1.3, step: 0.1)
                    .tint(ZhuangziTheme.jade)
                HStack {
                    Text("Slow")
                    Spacer()
                    Text(String(format: "%.1f×", speechRate))
                    Spacer()
                    Text("Fast")
                }
                .font(.caption)
                .foregroundStyle(.secondary)
            }

            ForEach(TTSVoice.english) { voice in
                Button {
                    speech.stop()
                    TTSVoice.select(voice, for: .en)
                    englishVoiceID = voice.id
                    guard narrationPreparation.isReady else {
                        narrationPreparation.requestPreparation(trigger: .settingsPrepare)
                        return
                    }
                    audition.toggle(
                        voice,
                        language: .en,
                        sampleText: "The great bird rises on the wind and travels beyond the horizon."
                    )
                } label: {
                    HStack {
                        VStack(alignment: .leading, spacing: 3) {
                            Text(voice.enName)
                                .foregroundStyle(.primary)
                            Text(voice.id == "en-us" ? "American English · Default" : "English accent")
                                .font(.caption)
                                .foregroundStyle(.secondary)
                        }
                        Spacer()
                        if audition.playingVoiceID == voice.id {
                            ProgressView()
                        } else {
                            Image(systemName: englishVoiceID == voice.id ? "checkmark.circle.fill" : "play.circle")
                                .foregroundStyle(ZhuangziTheme.jade)
                        }
                    }
                    .frame(minHeight: ZhuangziTheme.touchTarget)
                    .contentShape(Rectangle())
                }
                .buttonStyle(ZhuangziPressFeedback())
                .accessibilityAddTraits(englishVoiceID == voice.id ? .isSelected : [])
            }

            Text(narrationPreparation.isReady
                ? "Tap a voice to hear a short preview. Narration is available offline."
                : "Choose a voice now and preview it once narration is ready.")
                .font(.footnote)
                .foregroundStyle(.secondary)
        }
    }
}
