import Foundation

/// The small, app-signed contract describing one immutable remote TTS model.
/// Model bytes are untrusted until every entry passes `validated()` and its
/// on-disk SHA-256 is verified by the installer.
public struct RemoteModelManifest: Codable, Equatable, Sendable {
    public struct Chunk: Codable, Equatable, Sendable {
        public let offset: Int64
        public let size: Int64
        public let sha256: String

        public init(offset: Int64, size: Int64, sha256: String) {
            self.offset = offset
            self.size = size
            self.sha256 = sha256
        }
    }

    public struct File: Codable, Equatable, Sendable {
        public let name: String
        public let object: String
        public let size: Int64
        public let sha256: String
        public let chunks: [Chunk]

        public init(name: String, object: String, size: Int64, sha256: String, chunks: [Chunk]) {
            self.name = name
            self.object = object
            self.size = size
            self.sha256 = sha256
            self.chunks = chunks
        }
    }

    public enum ValidationError: Error, Equatable, Sendable {
        case unsupportedSchema(Int)
        case missingMetadata
        case insecureBaseURL
        case emptyFiles
        case unsafePath(String)
        case duplicateName(String)
        case duplicateObject(String)
        case invalidSize(String)
        case invalidSHA256(String)
        case invalidChunks(String)
        case installedSizeMismatch(expected: Int64, actual: Int64)
    }

    private struct ValidationState {
        var names = Set<String>()
        var objects = Set<String>()
        var total: Int64 = 0
    }

    public let schemaVersion: Int
    public let release: String
    public let engine: String
    public let locale: String
    public let baseURL: URL
    public let files: [File]
    public let installedSize: Int64

    public init(
        schemaVersion: Int,
        release: String,
        engine: String,
        locale: String,
        baseURL: URL,
        files: [File],
        installedSize: Int64
    ) {
        self.schemaVersion = schemaVersion
        self.release = release
        self.engine = engine
        self.locale = locale
        self.baseURL = baseURL
        self.files = files
        self.installedSize = installedSize
    }

    public static func decode(_ data: Data) throws -> Self {
        try JSONDecoder().decode(Self.self, from: data)
    }

    @discardableResult
    public func validated() throws -> Self {
        try validateMetadata()

        var state = ValidationState()
        for file in files {
            try Self.validate(file, state: &state)
        }
        guard installedSize == state.total else {
            throw ValidationError.installedSizeMismatch(expected: installedSize, actual: state.total)
        }
        return self
    }

    private func validateMetadata() throws {
        guard schemaVersion == 1 else { throw ValidationError.unsupportedSchema(schemaVersion) }
        guard !release.isEmpty, !engine.isEmpty, !locale.isEmpty else {
            throw ValidationError.missingMetadata
        }
        guard baseURL.scheme?.lowercased() == "https", baseURL.host != nil,
              baseURL.query == nil, baseURL.fragment == nil
        else { throw ValidationError.insecureBaseURL }
        guard !files.isEmpty else { throw ValidationError.emptyFiles }
    }

    private static func validate(_ file: File, state: inout ValidationState) throws {
        guard isSafeRelativePath(file.name), isSafeRelativePath(file.object) else {
            throw ValidationError.unsafePath(file.name)
        }
        guard state.names.insert(file.name).inserted else {
            throw ValidationError.duplicateName(file.name)
        }
        guard state.objects.insert(file.object).inserted else {
            throw ValidationError.duplicateObject(file.object)
        }
        guard file.size > 0 else { throw ValidationError.invalidSize(file.name) }
        guard isSHA256(file.sha256) else { throw ValidationError.invalidSHA256(file.name) }

        try validateChunks(of: file)
        let (next, overflow) = state.total.addingReportingOverflow(file.size)
        guard !overflow else { throw ValidationError.invalidSize(file.name) }
        state.total = next
    }

    private static func validateChunks(of file: File) throws {
        guard !file.chunks.isEmpty else { throw ValidationError.invalidChunks(file.name) }

        var chunkCursor: Int64 = 0
        for chunk in file.chunks {
            guard chunk.offset == chunkCursor, chunk.size > 0, isSHA256(chunk.sha256) else {
                throw ValidationError.invalidChunks(file.name)
            }
            let (next, overflow) = chunkCursor.addingReportingOverflow(chunk.size)
            guard !overflow else { throw ValidationError.invalidChunks(file.name) }
            chunkCursor = next
        }
        guard chunkCursor == file.size else { throw ValidationError.invalidChunks(file.name) }
    }

    public func remoteURL(for file: File) throws -> URL {
        _ = try validated()
        return baseURL.appendingPathComponent(file.object, isDirectory: false)
    }

    private static func isSafeRelativePath(_ path: String) -> Bool {
        guard !path.isEmpty, !path.hasPrefix("/"), !path.hasPrefix("~"),
              !path.contains("\\"), URL(string: path)?.scheme == nil
        else { return false }
        return path.split(separator: "/", omittingEmptySubsequences: false).allSatisfy {
            !$0.isEmpty && $0 != "." && $0 != ".."
        }
    }

    private static func isSHA256(_ value: String) -> Bool {
        value.count == 64 && value.utf8.allSatisfy { byte in
            (48 ... 57).contains(byte) || (97 ... 102).contains(byte)
        }
    }
}
