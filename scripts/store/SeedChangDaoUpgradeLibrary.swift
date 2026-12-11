import Foundation
import SwiftData

/// Compile as module Library with the released Library model/store sources.
/// This writes only the fresh, disposable upgrade simulator's existing DB.
@main
enum SeedChangDaoUpgradeLibrary {
    @MainActor
    static func main() throws {
        let args = Array(CommandLine.arguments.dropFirst())
        guard args.count == 2, let device = UUID(uuidString: args[0]) else {
            throw CocoaError(.fileWriteInvalidFileName)
        }
        let db = URL(filePath: args[1]).resolvingSymlinksInPath()
        let deviceRoot = FileManager.default.homeDirectoryForCurrentUser
            .appending(path: "Library/Developer/CoreSimulator/Devices/\(device.uuidString)")
            .resolvingSymlinksInPath()
        let simulatorRoot = deviceRoot.appending(path: "data/Containers/Data/Application")
        let dataContainer = db.deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
        guard db.path.hasPrefix(simulatorRoot.path + "/"),
              db.path.hasSuffix("/Library/Application Support/default.store"),
              FileManager.default.fileExists(atPath: db.path),
              try value("name", in: deviceRoot.appending(path: "device.plist")) == "Chang Dao 1.0.1 Upgrade QA",
              try value("MCMMetadataIdentifier", in: dataContainer.appending(
                  path: ".com.apple.mobile_container_manager.metadata.plist"
              )) == "com.rockhammerlabs.daodejing" else {
            throw CocoaError(.fileWriteNoPermission)
        }
        let schema = LibraryContainer.schema
        let container = try ModelContainer(for: schema, configurations: ModelConfiguration(url: db))
        let context = container.mainContext
        let library = LibraryStore(context)
        guard !library.isBookmarked(1), library.readCount() == 0 else {
            throw CocoaError(.fileWriteFileExists)
        }
        library.toggleBookmark(1)
        library.recordProgress(chapterNumber: 1, fraction: 1)
        try context.save()
        guard library.isBookmarked(1), library.readCount() == 1 else {
            throw CocoaError(.fileWriteUnknown)
        }
        print("Saved one bookmark and one completed chapter using the legacy SwiftData schema.")
    }

    private static func value(_ key: String, in plist: URL) throws -> String? {
        let raw = try PropertyListSerialization.propertyList(from: Data(contentsOf: plist), format: nil)
        return (raw as? [String: Any])?[key] as? String
    }
}
