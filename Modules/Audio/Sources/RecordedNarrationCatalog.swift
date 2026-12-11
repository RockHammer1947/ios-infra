import Foundation

/// Only a complete, release-approved catalog may reach the production player.
/// Diagnostic samples and unreviewed drafts remain outside the app bundle.
public enum RecordedNarrationCatalog {
    private struct Envelope: Decodable {
        let publicationStatus: String
        let manifest: RecordedNarrationManifest
    }

    public static func approvedManifest(from data: Data) throws -> RecordedNarrationManifest {
        let envelope = try JSONDecoder().decode(Envelope.self, from: data)
        guard envelope.publicationStatus == "approved-for-release" else {
            throw NarrationAssetError.invalidManifest
        }
        try envelope.manifest.validate()
        guard envelope.manifest.hasCompleteBook else { throw NarrationAssetError.missingReading }
        return envelope.manifest
    }

    public static func load(bundle: Bundle = .main) throws -> [RecordedNarrationManifest] {
        #if DEBUG
        if bundle.bundleIdentifier == "com.rockhammerlabs.daodejing.listeningqa" {
            let frenchPilot = bundle.url(forResource: "narration-qa-french-pilot", withExtension: "json") != nil
            let locales = RecordedNarrationManifest.supportedLocales.sorted()
            if frenchPilot, locales.contains(where: { $0 != "fr-FR" &&
                bundle.url(forResource: "narration-qa-\($0)", withExtension: "json") != nil }) {
                throw NarrationAssetError.invalidManifest
            }
            return try (frenchPilot ? ["fr-FR"] : locales).map { locale in
                guard let url = bundle.url(forResource: "narration-qa-\(locale)", withExtension: "json") else {
                    throw NarrationAssetError.missingReading
                }
                let envelope = try JSONDecoder().decode(Envelope.self, from: Data(contentsOf: url))
                let manifest = envelope.manifest
                guard envelope.publicationStatus == "private-listening-qa-only", manifest.locale == locale,
                      manifest.baseURL.host == "changdao-narration-qa.blurjin.workers.dev" else {
                    throw NarrationAssetError.invalidManifest
                }
                try manifest.validate()
                return manifest
            }
        }
        #endif
        return try RecordedNarrationManifest.supportedLocales.sorted().compactMap { locale in
            guard let url = bundle.url(forResource: "narration-catalog-\(locale)", withExtension: "json") else {
                return nil
            }
            let manifest = try approvedManifest(from: Data(contentsOf: url))
            guard manifest.locale == locale else { throw NarrationAssetError.invalidManifest }
            return manifest
        }
    }

    static func bundledQAAssets(catalog: [RecordedNarrationManifest], bundle: Bundle = .main) -> [String: URL] {
        #if DEBUG
        guard bundle.bundleIdentifier == "com.rockhammerlabs.daodejing.listeningqa" else { return [:] }
        let frenchPilot = bundle.url(forResource: "narration-qa-french-pilot", withExtension: "json") != nil
        let (locale, prefix) = frenchPilot ? ("fr-FR", "fr") : ("de-DE", "de")
        guard let edition = catalog.first(where: { $0.locale == locale }) else { return [:] }
        var result: [String: URL] = [:]
        for reading in edition.assets where reading.chapter == 1 {
            let stem = "narration-qa-offline-\(prefix)-ch01-\(reading.mode.rawValue)"
            guard let audio = bundle.url(forResource: stem, withExtension: "m4a"),
                  let cues = bundle.url(forResource: stem, withExtension: "json") else { continue }
            result[reading.audio.sha256] = audio
            result[reading.timeline.sha256] = cues
        }
        return result
        #else
        return [:]
        #endif
    }
}

@MainActor
public enum RecordedNarrationServices {
    public static let downloads: RecordedNarrationDownloads? = {
        guard let catalog = try? RecordedNarrationCatalog.load(), !catalog.isEmpty,
              let support = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first
        else { return nil }
        return try? RecordedNarrationDownloads(catalog: catalog,
            root: support.appendingPathComponent("NarrationAssets", isDirectory: true),
            bundledAssets: RecordedNarrationCatalog.bundledQAAssets(catalog: catalog))
    }()

    /// Reattach only downloads whose consent was durably recorded. This does
    /// not create a playback intent or start downloading a new language.
    public static func restoreDownloads() async { await downloads?.restore() }
}
