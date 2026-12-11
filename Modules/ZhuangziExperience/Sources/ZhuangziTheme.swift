import SwiftUI

enum ZhuangziTheme {
    static let ink = Color(red: 0.035, green: 0.058, blue: 0.050)
    static let raisedInk = Color(red: 0.071, green: 0.108, blue: 0.094)
    static let featureInk = Color(red: 0.090, green: 0.153, blue: 0.120)
    static let parchment = Color(red: 0.949, green: 0.920, blue: 0.836)
    static let muted = Color(red: 0.689, green: 0.727, blue: 0.693)
    static let jade = Color(red: 0.545, green: 0.765, blue: 0.650)
    static let ember = Color(red: 0.895, green: 0.704, blue: 0.458)
    static let rule = parchment.opacity(0.15)
    static let selection = jade.opacity(0.12)
    static let pageInset: CGFloat = 22
    static let touchTarget: CGFloat = 44
    static let controlRadius: CGFloat = 12
    static let panelRadius: CGFloat = 20

    static let background = LinearGradient(
        colors: [ink, Color(red: 0.049, green: 0.077, blue: 0.063)],
        startPoint: .top,
        endPoint: .bottom
    )
}

enum ZhuangziMotion {
    static let press = Animation.easeOut(duration: 0.15)
    static let selection = Animation.easeInOut(duration: 0.19)
    static let reveal = Animation.easeOut(duration: 0.20)
}

struct ZhuangziPressFeedback: ButtonStyle {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .opacity(configuration.isPressed ? 0.82 : 1)
            .scaleEffect(configuration.isPressed && !reduceMotion ? 0.985 : 1)
            .animation(reduceMotion ? nil : ZhuangziMotion.press, value: configuration.isPressed)
    }
}

struct ZhuangziActionStyle: ButtonStyle {
    let primary: Bool
    @Environment(\.isEnabled) private var isEnabled
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    func makeBody(configuration: Configuration) -> some View {
        let prominent = primary && isEnabled
        configuration.label
            .font(.subheadline.weight(.semibold))
            .foregroundStyle(prominent ? ZhuangziTheme.ink : isEnabled ? ZhuangziTheme.parchment : ZhuangziTheme.muted)
            .multilineTextAlignment(.center)
            .padding(.horizontal, 16)
            .padding(.vertical, 12)
            .frame(maxWidth: .infinity, minHeight: 48)
            .background(prominent ? ZhuangziTheme.jade : ZhuangziTheme.raisedInk,
                        in: RoundedRectangle(cornerRadius: ZhuangziTheme.controlRadius))
            .overlay {
                RoundedRectangle(cornerRadius: ZhuangziTheme.controlRadius)
                    .strokeBorder(prominent ? .clear : ZhuangziTheme.rule, lineWidth: 1)
                    .allowsHitTesting(false)
            }
            .contentShape(RoundedRectangle(cornerRadius: ZhuangziTheme.controlRadius))
            .opacity(configuration.isPressed ? 0.83 : 1)
            .scaleEffect(configuration.isPressed && !reduceMotion ? 0.985 : 1)
            .animation(reduceMotion ? nil : ZhuangziMotion.press, value: configuration.isPressed)
    }
}
