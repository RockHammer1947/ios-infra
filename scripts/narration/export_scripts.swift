import CryptoKit
import Foundation

/// Compile with Modules/Audio/Sources/SpeechScript.swift. This deliberately uses
/// the app's real segmenter instead of maintaining a Python imitation of it.
@main
struct ExportNarrationScripts {
    struct Section: Decodable {
        let heading: String
        let quote: String?
        let paragraphs: [String]
    }
    struct Chapter: Decodable {
        let number: Int
        let original: [String]
        let interpretation: [Section]
    }
    struct Book: Decodable { let chapters: [Chapter] }
    struct Script: Encodable {
        let schemaVersion = 1
        let locale: String
        let chapter: Int
        let mode: String
        let sourceSHA256: String
        let scriptSHA256: String
        let lines: [String]
        let segments: [String]
    }
    enum Failure: Error { case arguments, unmountedStorage, outputExists, invalidChapter, scriptChanged }

    static func canonical(_ lines: [String]) -> String {
        lines.joined(separator: " ").split(whereSeparator: \.isWhitespace).joined(separator: " ")
    }
    static func hash(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }

    static func main() throws {
        let arguments = Array(CommandLine.arguments.dropFirst())
        guard arguments.count % 2 == 0 else { throw Failure.arguments }
        var options: [String: String] = [:]
        for index in stride(from: 0, to: arguments.count, by: 2) {
            guard options[arguments[index]] == nil else { throw Failure.arguments }
            options[arguments[index]] = arguments[index + 1]
        }
        guard let input = options["--input"], let output = options["--output"],
              let locale = options["--locale"], let prefix = options["--quote-prefix"],
              let mountPath = options["--storage-mount"],
              ["de-DE", "fr-FR", "es-ES", "it-IT", "pt-PT", "pt-BR"].contains(locale)
        else { throw Failure.arguments }
        let mount = URL(filePath: mountPath).resolvingSymlinksInPath().standardizedFileURL
        let root = URL(filePath: output).resolvingSymlinksInPath().standardizedFileURL
        let volumes = FileManager.default.mountedVolumeURLs(includingResourceValuesForKeys: nil, options: []) ?? []
        guard volumes.contains(where: { $0.resolvingSymlinksInPath().standardizedFileURL.path == mount.path }),
              root.path.hasPrefix(mount.path + "/") else { throw Failure.unmountedStorage }
        guard !FileManager.default.fileExists(atPath: root.path) else { throw Failure.outputExists }
        let data = try Data(contentsOf: URL(filePath: input))
        let decoder = JSONDecoder()
        let chapters: [Chapter]
        if let book = try? decoder.decode(Book.self, from: data) { chapters = book.chapters }
        else { chapters = [try decoder.decode(Chapter.self, from: data)] }
        guard !chapters.isEmpty, Set(chapters.map(\.number)).count == chapters.count,
              chapters.allSatisfy({ (1...81).contains($0.number) && !$0.original.isEmpty })
        else { throw Failure.invalidChapter }
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
        var count = 0
        for chapter in chapters {
            let reflection = chapter.interpretation.flatMap { section -> [String] in
                var lines = [section.heading]
                if let quote = section.quote?.trimmingCharacters(in: .whitespacesAndNewlines), !quote.isEmpty {
                    lines.append(prefix + quote)
                }
                return lines + section.paragraphs
            }
            for (mode, lines) in [("original", chapter.original), ("interpretation", reflection)] where !lines.isEmpty {
                let segments = SpeechScript.segments(from: lines)
                let text = canonical(lines)
                guard !text.isEmpty, canonical(segments) == text,
                      !text.unicodeScalars.contains(where: { (0x3400...0x9fff).contains($0.value) || (0x20000...0x3134f).contains($0.value) })
                else { throw Failure.scriptChanged }
                let script = Script(locale: locale, chapter: chapter.number, mode: mode,
                    sourceSHA256: hash(data), scriptSHA256: hash(Data(text.utf8)), lines: lines, segments: segments)
                let destination = root.appendingPathComponent(String(format: "chapter-%02d-%@.script.json", chapter.number, mode))
                try encoder.encode(script).write(to: destination, options: .atomic)
                count += 1
            }
        }
        print("Exported \(count) scripts using the app's SpeechScript source: \(root.path)")
    }
}
