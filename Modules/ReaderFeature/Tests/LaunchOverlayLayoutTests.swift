import CoreGraphics
import Testing
@testable import ReaderFeature

@Suite("Launch overlay layout")
struct LaunchOverlayLayoutTests {
    @Test("Begin button fully covers the source watermark on supported iPhone layouts")
    func buttonCoversWatermark() {
        let supportedLayouts = [
            CGSize(width: 375, height: 667),
            CGSize(width: 390, height: 844),
            CGSize(width: 430, height: 932),
            CGSize(width: 440, height: 956),
            CGSize(width: 667, height: 375),
            CGSize(width: 844, height: 390),
            CGSize(width: 932, height: 430),
            CGSize(width: 956, height: 440),
        ]

        for layout in supportedLayouts {
            let watermark = LaunchOverlayLayout.watermarkFrame(in: layout)
            let button = LaunchOverlayLayout.buttonFrame(in: layout)
            let guaranteedCover = button.insetBy(
                dx: LaunchOverlayLayout.watermarkMargin,
                dy: LaunchOverlayLayout.watermarkMargin
            )

            #expect(guaranteedCover.contains(watermark), "Failed to cover watermark at \(layout)")
        }
    }

    @Test("Video frame preserves the bundled animation aspect ratio")
    func videoAspectRatio() {
        let frame = LaunchOverlayLayout.videoFrame(in: CGSize(width: 440, height: 956))

        #expect(abs(frame.width / frame.height - 9 / 16) < 0.0001)
    }
}
