import ProjectDescription

/// A verified stage is opt-in and stays outside tracked release resources.
public enum ChangDaoReleaseResources {
    public static let stage = Environment.changdaoReleaseStage.getString(default: "")
    public static let listeningQA = Environment.changdaoListeningQaStage.getString(default: "")
    private static let listeningFullBook = Environment.changdaoListeningQaFullBook.getString(default: "") == "1"
    private static let listeningOfflineGerman = Environment.changdaoListeningQaOfflineGerman.getString(default: "") == "1"
    private static let listeningFrenchPilot = Environment.changdaoListeningQaFrenchPilot.getString(default: "") == "1"
    private static let locales = ["de-DE", "es-ES", "fr-FR", "it-IT", "pt-BR", "pt-PT"]
    private static var listeningLocales: [String] { listeningFrenchPilot ? ["fr-FR"] : locales }
    private static var releaseLocales: [String] {
        switch Environment.changdaoReleaseScope.getString(default: "all-regions") {
        case "all-regions": locales
        case "french-first": ["fr-FR"]
        default: preconditionFailure("Unknown Chang Dao release scope")
        }
    }

    public static var content: ResourceFileElements {
        if !listeningQA.isEmpty {
            precondition(stage.isEmpty, "Listening QA and release staging are mutually exclusive")
            let english: ResourceFileElement = listeningFrenchPilot
                ? qa("content/chapters-en.json") : "Resources/chapters-en.json"
            return .resources(["Resources/chapters.json", english, qa("content/content-manifest.json")]
                + listeningLocales.map { qa("content/chapters-\($0).json") })
        }
        guard !stage.isEmpty else { return ["Resources/**"] }
        return .resources([
            "Resources/chapters.json", resource("content/chapters-en.json"),
            resource("content/content-manifest.json"),
        ] + releaseLocales.map { resource("content/chapters-\($0).json") })
    }

    public static var app: [ResourceFileElement] {
        precondition(!(listeningOfflineGerman || listeningFrenchPilot) || !listeningQA.isEmpty,
                     "Offline samples require a private listening stage")
        precondition(!(listeningOfflineGerman && listeningFrenchPilot), "Choose one offline pilot")
        if !listeningQA.isEmpty {
            precondition(stage.isEmpty, "Listening QA and release staging are mutually exclusive")
            let offline = listeningFrenchPilot ? "fr" : listeningOfflineGerman ? "de" : nil
            return listeningLocales.map { qa("app/narration-qa-\($0).json") }
                + (listeningFrenchPilot ? [qa("app/narration-qa-french-pilot.json")] : [])
                + (listeningFullBook ? [qa("app/narration-qa-book-review.json")] : [])
                + (offline.map { language in
                    ["original", "interpretation"].flatMap { mode in
                        ["m4a", "json"].map { qa("app/narration-qa-offline-\(language)-ch01-\(mode).\($0)") }
                    }
                } ?? [])
        }
        guard !stage.isEmpty else { return [] }
        return releaseLocales.map { resource("app/narration-catalog-\($0).json") }
    }

    private static func resource(_ file: String) -> ResourceFileElement {
        .glob(pattern: .relativeToRoot(".local/\(stage)/\(file)"))
    }

    private static func qa(_ file: String) -> ResourceFileElement {
        .glob(pattern: .relativeToRoot(".local/\(listeningQA)/\(file)"))
    }
}
