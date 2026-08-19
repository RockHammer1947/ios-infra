import DaodejingContent
import DesignSystem
import SwiftUI

/// The paywall shown when a gated chapter is opened: unlock all 81 chapters.
struct PaywallCard: View {
    @Environment(\.appLanguage) private var lang

    var body: some View {
        VStack(spacing: 16) {
            Image(systemName: "lock")
                .font(.system(size: 26))
                .foregroundStyle(DSColor.accent)

            VStack(spacing: 6) {
                Text(lang.pick("解锁全本", "Unlock the full text"))
                    .font(DSFont.serif(22, weight: .semibold))
                    .foregroundStyle(DSColor.textPrimary)
                Text(lang.pick(
                    "免费试读已用完 · 购买后畅读全部 81 章，永久离线",
                    "Free preview used up · read all 81 chapters, forever, offline"
                ))
                .font(DSFont.sans(12.5))
                .multilineTextAlignment(.center)
                .foregroundStyle(DSColor.textTertiary)
            }

            UnlockAllPurchaseButton(style: .prominent, remainingFreeReads: 0)
            RestorePurchasesButton(remainingFreeReads: 0)
        }
        .padding(22)
        .background(RoundedRectangle(cornerRadius: DSMetrics.radiusCard).fill(DSColor.card))
        .overlay(RoundedRectangle(cornerRadius: DSMetrics.radiusCard).strokeBorder(DSColor.border, lineWidth: 1))
    }
}
