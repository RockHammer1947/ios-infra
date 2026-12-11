import Foundation
import SwiftData
import Testing
@testable import Library

@MainActor
@Suite("Library")
struct LibraryTests {
    private func freshStore() -> (LibraryStore, ModelContext) {
        let context = ModelContext(LibraryContainer.inMemory())
        return (LibraryStore(context), context)
    }

    @Test("Bookmark toggles on and off and is queryable")
    func bookmarkToggle() {
        let (store, _) = freshStore()
        #expect(store.isBookmarked(8) == false)
        #expect(store.toggleBookmark(8) == true)
        #expect(store.isBookmarked(8) == true)
        #expect(store.toggleBookmark(8) == false)
        #expect(store.isBookmarked(8) == false)
    }

    @Test("Progress upserts by chapter, only moves forward, and counts reads")
    func progress() {
        let (store, _) = freshStore()
        store.recordProgress(chapterNumber: 1, fraction: 0.4)
        store.recordProgress(chapterNumber: 1, fraction: 1.0)
        // A later, smaller fraction must not regress a finished chapter.
        store.recordProgress(chapterNumber: 1, fraction: 0.2)
        store.recordProgress(chapterNumber: 2, fraction: 0.5)
        #expect(store.readCount() == 1)
    }

    @Test("Bookmark and completed progress survive reopening before autosave")
    func changesAreDurableWithoutAutosave() throws {
        let directory = FileManager.default.temporaryDirectory
            .appending(path: "changdao-library-\(UUID().uuidString)")
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        let url = directory.appending(path: "test.store")
        let writer = try diskContext(at: url)
        let library = LibraryStore(writer)
        #expect(library.toggleBookmark(8))
        library.recordProgress(chapterNumber: 8, fraction: 0.25)
        library.recordProgress(chapterNumber: 8, fraction: 1)
        library.recordProgress(chapterNumber: 8, fraction: 0.25)

        let reader = LibraryStore(try diskContext(at: url))
        #expect(reader.isBookmarked(8))
        #expect(reader.readCount() == 1)

        reader.removeBookmark(8)
        let afterListRemoval = LibraryStore(try diskContext(at: url))
        #expect(!afterListRemoval.isBookmarked(8))
        #expect(afterListRemoval.readCount() == 1)

        #expect(afterListRemoval.toggleBookmark(8))
        #expect(!afterListRemoval.toggleBookmark(8))
        #expect(!LibraryStore(try diskContext(at: url)).isBookmarked(8))
    }

    private func diskContext(at url: URL) throws -> ModelContext {
        let container = try ModelContainer(for: LibraryContainer.schema, configurations: ModelConfiguration(url: url))
        let context = ModelContext(container)
        context.autosaveEnabled = false
        return context
    }
}
