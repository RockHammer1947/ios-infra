import SwiftUI

enum ZhuangziTheme {
    static let ink = Color(red: 0.035, green: 0.047, blue: 0.075)
    static let raisedInk = Color(red: 0.075, green: 0.09, blue: 0.13)
    static let parchment = Color(red: 0.91, green: 0.88, blue: 0.78)
    static let muted = Color(red: 0.62, green: 0.64, blue: 0.67)
    static let jade = Color(red: 0.36, green: 0.72, blue: 0.65)
    static let ember = Color(red: 0.88, green: 0.55, blue: 0.31)

    static let background = LinearGradient(
        colors: [ink, Color(red: 0.07, green: 0.055, blue: 0.10)],
        startPoint: .topLeading,
        endPoint: .bottomTrailing
    )
}
