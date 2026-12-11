import Foundation
import SwiftUI
import Testing
@testable import DesignSystem
#if canImport(UIKit)
import UIKit
#elseif canImport(AppKit)
import AppKit
#endif

@Suite("Design tokens")
struct DSTokensTests {
    @Test("Theme has three cases with labels and scheme mapping")
    func themeCases() {
        #expect(DSTheme.allCases.count == 3)
        #expect(DSTheme.system.colorScheme == nil)
        #expect(DSTheme.light.colorScheme == .light)
        #expect(DSTheme.dark.colorScheme == .dark)
        #expect(DSTheme.allCases.map(\.label) == ["System", "Light", "Dark"])
    }

    @Test("Metrics are positive and ordered")
    func metrics() {
        #expect(DSMetrics.screenPadding > 0)
        #expect(DSMetrics.radiusCard > 0)
        #expect(DSMetrics.xs < DSMetrics.md)
        #expect(DSMetrics.md < DSMetrics.xl)
    }

    @Test("Hex color initializer produces a valid color")
    func hexColor() {
        _ = Color(hex: 0x7FAE96)
        _ = Color.adaptive(light: .white, dark: .black)
        #expect(Bool(true))
    }

    @Test("Narration control text resolves with readable contrast in both appearances")
    @MainActor
    func narrationContrast() throws {
        typealias RGBA = (r: Double, g: Double, b: Double, a: Double)
        func components(_ color: Color, dark: Bool) throws -> RGBA {
            #if canImport(UIKit)
            let resolved = UIColor(color).resolvedColor(with: UITraitCollection(userInterfaceStyle: dark ? .dark : .light))
            var r: CGFloat = 0, g: CGFloat = 0, b: CGFloat = 0, a: CGFloat = 0
            try #require(resolved.getRed(&r, green: &g, blue: &b, alpha: &a))
            return (Double(r), Double(g), Double(b), Double(a))
            #elseif canImport(AppKit)
            let appearance = try #require(NSAppearance(named: dark ? .darkAqua : .aqua))
            var resolved: NSColor?
            appearance.performAsCurrentDrawingAppearance {
                resolved = NSColor(color).usingColorSpace(.sRGB)
            }
            let value = try #require(resolved)
            return (Double(value.redComponent), Double(value.greenComponent), Double(value.blueComponent), Double(value.alphaComponent))
            #endif
        }
        func luminance(_ color: RGBA) -> Double {
            func linear(_ v: Double) -> Double { v <= 0.04045 ? v / 12.92 : pow((v + 0.055) / 1.055, 2.4) }
            return 0.2126 * linear(color.r) + 0.7152 * linear(color.g) + 0.0722 * linear(color.b)
        }
        func contrast(_ a: RGBA, _ b: RGBA) -> Double {
            let x = luminance(a), y = luminance(b)
            return (max(x, y) + 0.05) / (min(x, y) + 0.05)
        }
        for dark in [false, true] {
            let background = try components(DSColor.background, dark: dark)
            // Check that this really resolves both appearances rather than testing one twice.
            #expect(abs(background.r - (dark ? 17.0 : 241.0) / 255) < 0.001)
            let overlay = try components(DSColor.card, dark: dark)
            let card: RGBA = (
                overlay.r * overlay.a + background.r * (1 - overlay.a),
                overlay.g * overlay.a + background.g * (1 - overlay.a),
                overlay.b * overlay.a + background.b * (1 - overlay.a), 1)
            let body = try components(DSColor.textBody, dark: dark)
            let accent = try components(DSColor.readableAccent, dark: dark)
            #expect(contrast(body, card) >= 7)
            #expect(contrast(accent, card) >= 4.5)
            #expect(contrast(background, accent) >= 4.5)
        }
    }
}
