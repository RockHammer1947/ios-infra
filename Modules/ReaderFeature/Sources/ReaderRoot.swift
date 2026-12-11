import Audio
import DaodejingContent
import DesignSystem
import Library
import Purchases
import SwiftUI

/// Top-level entry point the app embeds. Owns the content repository, the
/// in-app-purchase store, and the persisted appearance, and hosts the tab shell.
public struct ReaderRoot: View {
    @AppStorage("theme") private var themeRaw = DSTheme.dark.rawValue
    @AppStorage("contentLanguage") private var langRaw = ContentLanguage.en.rawValue
    @Environment(\.scenePhase) private var scenePhase
    @State private var store = StoreModel(productIDs: ReaderProducts.all)
    @State private var speech = SpeechPlayer(modelManager: EnglishNarrationServices.preparation)
    @State private var voicePreparation = EnglishNarrationServices.preparation
    @State private var trial = TrialAccess(isPrivateBookReview: TrialAccess.activatesPrivateBookReview(
        bundleID: Bundle.main.bundleIdentifier,
        hasMarker: Bundle.main.url(forResource: "narration-qa-book-review", withExtension: "json") != nil
    ))
    @State private var narrationPrompt: ReaderNarrationPrompt?
    // Skipped under UI tests (they can't tap the animated entry gate on the
    // now-infinite splash loop) via the `skip-launch-animation` launch arg.
    @State private var showLaunch = !ProcessInfo.processInfo.arguments.contains("skip-launch-animation")

    @State private var repository: any ContentRepository

    #if DEBUG
    private var backgroundProbeID: String? {
        let args = ProcessInfo.processInfo.arguments
        guard SpeechPlayer.isPrivateListeningQA,
              let index = args.firstIndex(of: "-listening-qa-background-probe"),
              args.indices.contains(index + 1),
              UUID(uuidString: args[index + 1]) != nil else { return nil }
        return args[index + 1]
    }
    private var backgroundProbeObserved: Bool {
        guard let id = backgroundProbeID else { return false }
        return UserDefaults.standard.string(forKey: "listeningQA.lastObservedBackgroundProbe") == id
    }
    #endif

    public init(repository: (any ContentRepository)? = nil) {
        _repository = State(initialValue: repository ?? BundledContentRepository(language: .en))
    }

    private var theme: DSTheme { DSTheme(rawValue: themeRaw) ?? .dark }
    private var lang: ContentLanguage {
        let selected = ContentLanguage(rawValue: langRaw) ?? .en
        return ContentLanguage.readerEditions.contains(selected) ? selected : .en
    }
    private var accessibleChapters: Set<Int> {
        trial.accessibleChapters(purchased: store.isUnlocked, language: lang)
    }

    private func configureNarration() {
        speech.configureContent(localeIdentifier: lang.localeIdentifier, accessibleChapters: accessibleChapters)
        speech.setApplicationActive(scenePhase == .active)
    }

    public var body: some View {
        ZStack {
            RootTabView(repository: repository)
                .environment(store)
                .environment(speech)
                .environment(trial)
                .environment(\.appLanguage, lang)
                .modelContainer(LibraryContainer.shared)
                .tint(DSColor.accent)
                .task {
                    // Under unit tests (app as TEST_HOST), stay off StoreKit:
                    // a test's SKTestSession must be the process's first
                    // StoreKit contact or it never takes effect. UI-test
                    // launches run in a separate process and are unaffected.
                    guard ProcessInfo.processInfo.environment["XCTestConfigurationFilePath"] == nil
                    else { return }
                    await store.loadProducts()
                }
                .task(id: langRaw) {
                    configureNarration()
                    if (repository as? BundledContentRepository)?.language != lang {
                        repository = BundledContentRepository(language: lang)
                    }
                }

            #if canImport(UIKit)
                // Video splash sits on top; the real UI is already live underneath,
                // so the fade-out reveals a ready app with no second load.
                if showLaunch {
                    LaunchScreenView {
                        withAnimation(.easeOut(duration: 0.45)) { showLaunch = false }
                    }
                    .transition(.opacity)
                    .zIndex(1)
                }
            #endif
        }
        .dsTheme(theme)
        #if DEBUG
        .safeAreaInset(edge: .top, spacing: 0) {
            if SpeechPlayer.isPrivateListeningQA {
                Text(trial.allowsFullReview(for: lang) ? "PRIVATE QA · FULL TEXT · SELECTED AUDIO"
                    : "PRIVATE QA · PROVISIONAL HIGHLIGHTS")
                    .font(.caption2.weight(.semibold))
                    .padding(5)
                    .frame(maxWidth: .infinity)
                    .foregroundStyle(.black)
                    .background(.yellow)
                    .accessibilityIdentifier("listening-qa-banner")
                    .accessibilityValue(backgroundProbeObserved ? "background-observed" : "")
            }
        }
        #endif
        .environment(\.locale, Locale(identifier: lang.localeIdentifier))
        .environment(\.appLanguage, lang)
        .onChange(of: langRaw) { _, _ in
            speech.stop()
            ReminderScheduler.updateLanguage(lang.localeIdentifier)
        }
        .onChange(of: trial.unlocked) { _, _ in configureNarration() }
        .onChange(of: store.isUnlocked) { _, _ in configureNarration() }
        .onChange(of: scenePhase) { _, phase in
            speech.setApplicationActive(phase == .active)
            #if DEBUG
            if phase == .background, let id = backgroundProbeID {
                UserDefaults.standard.set(id, forKey: "listeningQA.lastObservedBackgroundProbe")
            }
            #endif
        }
        .onChange(of: speech.narrationConsent) { _, consent in
            if let consent { narrationPrompt = .recorded(consent) }
            else if case .recorded = narrationPrompt { narrationPrompt = nil }
        }
        .onChange(of: voicePreparation.consent) { _, consent in
            if let consent, consent.purpose == .reading { narrationPrompt = .english(consent) }
            else if case .english = narrationPrompt { narrationPrompt = nil }
        }
        .sheet(item: $narrationPrompt) { prompt in
            Group {
                switch prompt {
                case .recorded(let consent):
                    NarrationPreparationSheet(bytes: consent.additionalBytes,
                        detail: lang.ui("Prepare this chapter for offline listening.")) { cellular in
                        guard speech.narrationConsent?.id == consent.id else { return }
                        speech.confirmNarrationPreparation(allowsCellularAccess: cellular)
                        narrationPrompt = nil
                    } cancel: {
                        guard speech.narrationConsent?.id == consent.id else { return }
                        speech.stop()
                        narrationPrompt = nil
                    }
                case .english(let consent):
                    NarrationPreparationSheet(bytes: consent.additionalBytes,
                        detail: lang.ui("Prepare narration for offline listening. You can keep reading while it downloads.")) { cellular in
                        if voicePreparation.confirmPreparation(id: consent.id, allowsCellularAccess: cellular) {
                            narrationPrompt = nil
                        }
                    } cancel: {
                        guard voicePreparation.consent?.id == consent.id else { return }
                        voicePreparation.deferPreparation(id: consent.id)
                        narrationPrompt = nil
                    }
                }
            }
            // The sheet is attached outside the reader's locale modifiers.
            // Pass the selected edition explicitly instead of falling back to English.
            .environment(\.appLanguage, lang)
            .environment(\.locale, Locale(identifier: lang.localeIdentifier))
            .onDisappear {
                // Bind dismissal to the sheet that actually disappeared. Its
                // late callback must not decline a newer chapter or preview.
                switch prompt {
                case .recorded(let consent):
                    if speech.narrationConsent?.id == consent.id { speech.stop() }
                case .english(let consent):
                    voicePreparation.deferPreparation(id: consent.id)
                }
            }
        }
    }
}

private enum ReaderNarrationPrompt: Identifiable {
    case recorded(NarrationPreparationConsent)
    case english(ModelPreparationConsent)
    var id: UUID {
        switch self {
        case .recorded(let consent): consent.id
        case .english(let consent): consent.id
        }
    }
}

#Preview {
    ReaderRoot()
}
