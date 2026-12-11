import Audio
import DaodejingContent
import SwiftUI

/// The active UI language, threaded through the environment so every view can
/// localize its chrome. Driven by `ReaderRoot` from the saved setting.
private struct AppLanguageKey: EnvironmentKey {
    static let defaultValue: ContentLanguage = .en
}

public extension EnvironmentValues {
    var appLanguage: ContentLanguage {
        get { self[AppLanguageKey.self] }
        set { self[AppLanguageKey.self] = newValue }
    }
}

public extension ContentLanguage {
    /// A published content file alone cannot enable an edition whose approved
    /// complete audio catalog is absent from this binary.
    @MainActor
    static var readerEditions: [Self] {
        availableEditions.filter {
            !$0.usesRecordedNarration
                || RecordedNarrationServices.downloads?.availableLocales.contains($0.localeIdentifier) == true
        }
    }

    /// Pick the string for this language: `lang.pick("原文", "Text")`.
    func pick(_ zh: String, _ en: String) -> String {
        self == .zh ? zh : ReaderCopy.text(en, locale: localeIdentifier)
    }

    func ui(_ key: String, _ arguments: CVarArg...) -> String {
        ReaderCopy.text(key, locale: localeIdentifier, arguments: arguments)
    }
}
