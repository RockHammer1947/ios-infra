import Foundation
import Testing
@testable import ProductContracts

@Suite("Stable identifiers")
struct StableIdentifierTests {
    @Test("Identifiers encode as a single JSON string")
    func stringCoding() throws {
        let id = try ProductID(validating: "zhuangzi")

        let data = try JSONEncoder().encode(id)
        #expect(String(decoding: data, as: UTF8.self) == "\"zhuangzi\"")
        #expect(try JSONDecoder().decode(ProductID.self, from: data) == id)
    }

    @Test("Blank or whitespace identifiers are rejected")
    func rejectsBlank() {
        #expect(throws: StableIdentifierError.empty) {
            _ = try UnitID(validating: "  \n")
        }
    }
}
