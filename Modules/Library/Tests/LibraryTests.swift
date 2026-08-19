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
}
