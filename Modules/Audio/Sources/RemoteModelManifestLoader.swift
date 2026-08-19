import Foundation

public enum RemoteModelManifestLoader {
    public static let resourceName = "melo-en-fp32-v1"

    public enum LoaderError: Error, Equatable, Sendable {
        case missingResource(String)
    }

    public static func load(bundle: Bundle = .main) throws -> RemoteModelManifest {
        guard let url = bundle.url(forResource: resourceName, withExtension: "json") else {
            throw LoaderError.missingResource("\(resourceName).json")
        }
        return try RemoteModelManifest.decode(Data(contentsOf: url)).validated()
    }
}
