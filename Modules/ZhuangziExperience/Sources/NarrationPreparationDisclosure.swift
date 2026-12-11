import SwiftUI

struct NarrationPreparationDisclosure: View {
    let prompt: NarrationPreparationPrompt
    let downloadSizeText: String
    let useWiFiOnly: () -> Void
    let useCellular: () -> Void
    let deferPreparation: () -> Void

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                Image(systemName: "waveform.circle.fill")
                    .font(.system(size: 48))
                    .foregroundStyle(ZhuangziTheme.jade)
                Text(title)
                    .font(.system(.largeTitle, design: .serif).weight(.medium))
                    .accessibilityAddTraits(.isHeader)
                Text(message)
                    .foregroundStyle(ZhuangziTheme.muted)
                VStack(spacing: 8) {
                    if prompt == .initialWiFi {
                        primaryButton("Prepare on Wi-Fi", action: useWiFiOnly)
                    } else if prompt == .initialOffline {
                        primaryButton("Prepare when Wi-Fi is available", action: useWiFiOnly)
                    } else {
                        primaryButton("Use Cellular Data", action: useCellular)
                        Button("Wait for Wi-Fi", action: useWiFiOnly)
                            .buttonStyle(ZhuangziActionStyle(primary: false))
                    }
                    Button(role: .cancel, action: deferPreparation) {
                        Text("Not Now").frame(maxWidth: .infinity, minHeight: ZhuangziTheme.touchTarget)
                    }
                    .foregroundStyle(ZhuangziTheme.muted)
                }
                }
                .padding(24)
                .frame(maxWidth: 480)
                .frame(maxWidth: .infinity)
            }
            .accessibilityIdentifier("zhuangzi.narration.disclosure")
            .foregroundStyle(ZhuangziTheme.parchment)
            .background(ZhuangziTheme.background.ignoresSafeArea())
        }
        .presentationDetents(prompt == .initialCellular || prompt == .cellularUpgrade ? [.large] : [.medium, .large])
    }

    private var title: String {
        prompt == .cellularUpgrade ? "Continue preparing narration?" : "Prepare narration"
    }

    private var message: String {
        if prompt == .cellularUpgrade {
            return "Wi-Fi is no longer available. Continue the remaining download using cellular data?"
        }
        let size = downloadSizeText.isEmpty ? "" : " \(downloadSizeText)"
        return "Narration needs a one-time\(size) download. Once it’s ready, you can listen offline."
    }

    private func primaryButton(_ title: String, action: @escaping () -> Void) -> some View {
        Button(title, action: action)
            .buttonStyle(ZhuangziActionStyle(primary: true))
    }
}
