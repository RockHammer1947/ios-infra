import Foundation
import Testing
@testable import ProductContracts

@Suite("Privacy-safe product analytics")
struct ProductAnalyticsTests {
    @Test("Reading analytics uses coarse duration and completion buckets")
    func readingBuckets() throws {
        let event = try ProductAnalyticsEvent.readingSession(
            unitID: UnitID(validating: "zhuangzi.chapter.02"),
            mode: .story,
            activeSeconds: 187,
            completionFraction: 0.62
        )

        #expect(event.duration == .twoToTenMinutes)
        #expect(event.completion == .half)
    }

    @Test("Encoded events have no arbitrary text or account fields")
    func closedVocabulary() throws {
        let event = try ProductAnalyticsEvent.narrationSession(
            unitID: UnitID(validating: "zhuangzi.chapter.02"),
            activeSeconds: 45,
            completionFraction: 1
        )
        let json = try String(decoding: JSONEncoder().encode(event), as: UTF8.self)

        #expect(!json.contains("passage"))
        #expect(!json.contains("email"))
        #expect(!json.contains("device"))
        #expect(!json.contains("45"))
    }
}
