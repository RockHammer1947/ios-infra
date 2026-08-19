import SwiftUI

struct NarrationPreparationDisclosure: View {
    let prompt: NarrationPreparationPrompt
    let downloadSizeText: String
    let useWiFiOnly: () -> Void
    let useCellular: () -> Void
    let deferPreparation: () -> Void

    var body: some View {
        NavigationStack {
            VStack(alignment: .leading, spacing: 22) {
                Image(systemName: "waveform.circle.fill")
                    .font(.system(size: 48))
                    .foregroundStyle(ZhuangziTheme.jade)
                Text(title)
                    .font(.system(size: 30, weight: .medium, design: .serif))
                Text(message)
                    .foregroundStyle(ZhuangziTheme.muted)
                VStack(spacing: 12) {
                    if prompt == .initialWiFi {
                        primaryButton("Prepare on Wi-Fi", action: useWiFiOnly)
                    } else if prompt == .initialOffline {
                        primaryButton("Prepare when Wi-Fi is available", action: useWiFiOnly)
                    } else {
                        primaryButton("Use Cellular Data", action: useCellular)
                        Button("Wait for Wi-Fi", action: useWiFiOnly)
                            .buttonStyle(.bordered)
                            .tint(ZhuangziTheme.jade)
                    }
                    Button("Not Now", role: .cancel, action: deferPreparation)
                        .foregroundStyle(ZhuangziTheme.muted)
                }
                Spacer()
            }
            .padding(26)
            .foregroundStyle(ZhuangziTheme.parchment)
            .background(ZhuangziTheme.background.ignoresSafeArea())
        }
        .presentationDetents([.medium])
    }

    private var title: String {
        prompt == .cellularUpgrade ? "Continue preparing narration?" : "Prepare narration"
    }

    private var message: String {
        if prompt == .cellularUpgrade {
            return "Wi-Fi is no longer available. Continue the remaining download using cellular data?"
        }
        return "Narration needs a one-time additional \(downloadSizeText) download. "
            + "It can continue in the background and is stored only on this device."
    }

    private func primaryButton(_ title: String, action: @escaping () -> Void) -> some View {
        Button(title, action: action)
            .buttonStyle(.borderedProminent)
            .tint(ZhuangziTheme.jade)
            .foregroundStyle(ZhuangziTheme.ink)
            .frame(maxWidth: .infinity)
    }
}
