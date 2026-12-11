import DaodejingContent
import DesignSystem
import SwiftUI

/// Download permission is separate from the permanent purchase entitlement.
/// Both trial chapters and the full edition disclose size and network choice.
struct NarrationPreparationSheet: View {
    @Environment(\.appLanguage) private var lang
    @Environment(\.dynamicTypeSize) private var dynamicTypeSize
    @ScaledMetric(relativeTo: .title2) private var titleSize: CGFloat = 25
    @ScaledMetric(relativeTo: .body) private var bodySize: CGFloat = 15
    @ScaledMetric(relativeTo: .footnote) private var detailSize: CGFloat = 13
    let bytes: Int64
    let detail: String
    let confirm: (Bool) -> Void
    let cancel: () -> Void
    private var formattedSize: String {
        bytes.formatted(.byteCount(style: .file).locale(Locale(identifier: lang.localeIdentifier)))
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                Image(systemName: "waveform")
                    .font(.system(size: 30)).foregroundStyle(DSColor.accent)
                    .accessibilityHidden(true)
                Text(lang.ui("Prepare narration"))
                    .font(DSFont.serif(titleSize, weight: .semibold)).foregroundStyle(DSColor.textPrimary)
                    .accessibilityAddTraits(.isHeader)
                Text(detail).font(DSFont.sans(bodySize)).foregroundStyle(DSColor.textBody)
                Text(lang.ui("Download size: %@", formattedSize))
                    .font(DSFont.sans(detailSize)).foregroundStyle(DSColor.textBody)
                Text(lang.ui("Reading stays available while narration is being prepared. You can pause the download and continue later."))
                    .font(DSFont.sans(detailSize)).foregroundStyle(DSColor.textBody)
                Button { confirm(false) } label: {
                    Text(lang.ui("Use Wi-Fi only"))
                        .frame(maxWidth: .infinity, minHeight: 44).contentShape(Rectangle())
                }
                    .buttonStyle(.borderedProminent).tint(DSColor.readableAccent)
                    .foregroundStyle(DSColor.background)
                    .accessibilityIdentifier("narration-wifi-only")
                Button { confirm(true) } label: {
                    Text(lang.ui("Allow mobile data"))
                        .frame(maxWidth: .infinity, minHeight: 44).contentShape(Rectangle())
                }
                    .foregroundStyle(DSColor.readableAccent)
                    .accessibilityIdentifier("narration-allow-cellular")
                Button(role: .cancel, action: cancel) {
                    Text(lang.ui("Not now"))
                        .frame(maxWidth: .infinity, minHeight: 44).contentShape(Rectangle())
                }
                    .foregroundStyle(DSColor.textBody)
                    .accessibilityIdentifier("narration-not-now")
            }
            .fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(28)
        }
        .presentationDetents(dynamicTypeSize.isAccessibilitySize ? [.large] : [.medium, .large])
        .presentationDragIndicator(.visible)
        .presentationBackground(DSColor.background)
    }
}
