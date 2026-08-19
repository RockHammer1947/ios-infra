import Foundation
import Testing
@testable import Zhuangzi

@Suite("Zhuangzi app assembly")
struct ZhuangziTests {
    @Test("The app target is independently addressable")
    func productIdentity() {
        #expect(Bundle.main.bundleIdentifier == "com.rockhammerlabs.zhuangzi")
    }
}
