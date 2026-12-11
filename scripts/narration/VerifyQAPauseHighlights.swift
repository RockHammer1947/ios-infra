import CryptoKit
import Foundation

/// Compile with the same Audio sources as VerifyOnsetComparison.swift.
/// This reports app clock thresholds, not rendering latency or word onsets.
@main
enum VerifyQAPauseHighlights {
    struct Asset: Decodable { let path: String; let sha256: String }
    struct Identity: Codable, Hashable { let locale: String; let chapter: Int; let mode: String }
    struct Reading: Decodable {
        let locale: String
        let chapter: Int
        let mode: String
        let audio: Asset
        let timeline: Asset
        let scriptSHA256: String
        var identity: Identity { .init(locale: locale, chapter: chapter, mode: mode) }
    }
    struct Plan: Decodable { let readyForAppStore: Bool; let readings: [Reading] }
    struct Flag: Decodable {
        let segment: Int
        let word: String
        let cueSeconds: Double
        let quietEnds: Double
    }
    struct Scanned: Decodable {
        let locale: String
        let chapter: Int
        let mode: String
        let cueSHA256: String
        let audioSHA256: String
        let flags: [Flag]
        var identity: Identity { .init(locale: locale, chapter: chapter, mode: mode) }
    }
    struct Scan: Decodable {
        let planSHA256: String
        let receiptSHA256: String
        let releaseApproved: Bool
        let readings: [Scanned]
    }
    struct Finding: Encodable {
        let reading: Identity
        let segment: Int
        let word: String
        let segmentSwitchSeconds: Double
        let firstHighlightSeconds: Double
        let quietEndsSeconds: Double
        let charactersBeforeQuietEnds: Int
    }
    struct Report: Encodable {
        let schemaVersion = 1
        let releaseApproved = false
        let scanSHA256: String
        let findings: [Finding]
    }

    static func hash(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    static func check(_ condition: Bool, _ message: String) throws {
        if !condition {
            throw NSError(domain: "ChangDaoLocalCueQA", code: 1,
                          userInfo: [NSLocalizedDescriptionKey: message])
        }
    }

    static func firstHighlight(_ cue: NarrationSegmentCue) -> Double {
        var lo = cue.start
        var hi = cue.end
        while hi - lo > 0.0001 {
            let t = (lo + hi) / 2
            if cue.highlightedCharacterCount(at: t) > 0 { hi = t } else { lo = t }
        }
        return hi
    }

    static func main() throws {
        let args = Array(CommandLine.arguments.dropFirst())
        try check(args.count == 2, "Require private QA stage and silence scan")
        let stage = URL(filePath: args[0], directoryHint: .isDirectory).resolvingSymlinksInPath()
        let scanData = try Data(contentsOf: URL(filePath: args[1]))
        let planData = try Data(contentsOf: stage.appending(path: "preview-plan.json"))
        let receipt = try Data(contentsOf: stage.appending(path: "cloudflare-receipt.json"))
        let decoder = JSONDecoder()
        let plan = try decoder.decode(Plan.self, from: planData)
        let scan = try decoder.decode(Scan.self, from: scanData)
        let ids = Set(plan.readings.map(\.identity))
        try check(!plan.readyForAppStore && !scan.releaseApproved && hash(planData) == scan.planSHA256
                  && hash(receipt) == scan.receiptSHA256 && ids == Set(scan.readings.map(\.identity))
                  && ids.count == scan.readings.count && ids.count == plan.readings.count,
                  "Scan does not cover the exact private QA stage")
        var findings: [Finding] = []
        for row in scan.readings {
            guard let source = plan.readings.first(where: { $0.identity == row.identity }) else {
                throw NarrationAssetError.invalidManifest
            }
            func bytes(_ asset: Asset) throws -> Data {
                let path = stage.appending(path: asset.path).resolvingSymlinksInPath()
                try check(path.path.hasPrefix(stage.path + "/"), "Asset escapes the private QA stage")
                let data = try Data(contentsOf: path)
                try check(hash(data) == asset.sha256, "Asset differs from the private QA plan")
                return data
            }
            try check(source.audio.sha256 == row.audioSHA256 && source.timeline.sha256 == row.cueSHA256,
                      "Scan pins do not match the plan")
            _ = try bytes(source.audio)
            let cues = try decoder.decode(NarrationCueSheet.self, from: bytes(source.timeline))
            // Text equality to the signed-build script was checked during
            // QA staging; here validate only the shape and pinned identity.
            try cues.validate(scriptSHA256: source.scriptSHA256, spokenSegments: cues.segments.map(\.text))
            for flag in row.flags {
                let i = flag.segment - 1
                try check(cues.segments.indices.contains(i), "No corresponding paragraph")
                let cue = cues.segments[i]
                try check(cue.words.first?.start == flag.cueSeconds && flag.quietEnds > flag.cueSeconds,
                          "Scan times do not match the cue")
                let snapshot = cues.playbackSnapshot(at: flag.quietEnds.nextDown)
                let count = snapshot.segmentIndex == i ? snapshot.highlightedCharacters : 0
                findings.append(.init(reading: row.identity, segment: flag.segment, word: flag.word,
                                      segmentSwitchSeconds: cue.start, firstHighlightSeconds: firstHighlight(cue),
                                      quietEndsSeconds: flag.quietEnds, charactersBeforeQuietEnds: count))
            }
        }
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        let report = Report(scanSHA256: hash(scanData), findings: findings)
        print(String(decoding: try encoder.encode(report), as: UTF8.self))
    }
}
