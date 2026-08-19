import Foundation
import Testing
@testable import ZhuangziExperience

@MainActor
@Suite("Saved parables")
struct ZhuangziSavedStoreTests {
    @Test("Saved parables persist by stable product-scoped identifiers")
    func persistence() throws {
        let suite = "ZhuangziSavedStoreTests.\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let parable = ZhuangziDevelopmentCatalog.featured[0]
        let first = ZhuangziSavedStore(defaults: defaults)

        first.toggle(parable)
        let restored = ZhuangziSavedStore(defaults: defaults)

        #expect(restored.contains(parable))
        #expect(restored.savedParables(in: ZhuangziDevelopmentCatalog.featured) == [parable])
    }

    @Test("Toggling a saved parable removes it")
    func toggleRemoves() {
        let parable = ZhuangziDevelopmentCatalog.featured[0]
        let store = ZhuangziSavedStore(
            defaults: UserDefaults.standard,
            storageKey: "ZhuangziSavedStoreTests.\(UUID().uuidString)"
        )

        store.toggle(parable)
        store.toggle(parable)

        #expect(!store.contains(parable))
    }
}
