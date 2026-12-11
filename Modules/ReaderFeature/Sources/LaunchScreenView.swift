#if canImport(UIKit)
    import AVFoundation
    import DaodejingContent
    import DesignSystem
    import SwiftUI
    import UIKit

    enum LaunchOverlayLayout {
        static let sourceVideoSize = CGSize(width: 1080, height: 1920)
        /// Conservative bounds around the lower-right watermark in the source
        /// video. The visible core is x: 864...936, y: 1704...1776.
        static let sourceWatermarkFrame = CGRect(x: 850, y: 1690, width: 100, height: 100)
        static let watermarkMargin: CGFloat = 8
        static let minimumButtonSize = CGSize(width: 120, height: 60)

        static func videoFrame(in containerSize: CGSize) -> CGRect {
            guard containerSize.width > 0, containerSize.height > 0 else { return .zero }

            let scale = min(
                containerSize.width / sourceVideoSize.width,
                containerSize.height / sourceVideoSize.height
            )
            let renderedSize = CGSize(
                width: sourceVideoSize.width * scale,
                height: sourceVideoSize.height * scale
            )
            return CGRect(
                x: (containerSize.width - renderedSize.width) / 2,
                y: (containerSize.height - renderedSize.height) / 2,
                width: renderedSize.width,
                height: renderedSize.height
            )
        }

        static func watermarkFrame(in containerSize: CGSize) -> CGRect {
            let videoFrame = videoFrame(in: containerSize)
            guard videoFrame.width > 0 else { return .zero }

            let scale = videoFrame.width / sourceVideoSize.width
            return CGRect(
                x: videoFrame.minX + sourceWatermarkFrame.minX * scale,
                y: videoFrame.minY + sourceWatermarkFrame.minY * scale,
                width: sourceWatermarkFrame.width * scale,
                height: sourceWatermarkFrame.height * scale
            )
        }

        static func buttonFrame(in containerSize: CGSize) -> CGRect {
            let watermarkFrame = watermarkFrame(in: containerSize)
            let buttonSize = CGSize(
                width: max(minimumButtonSize.width, watermarkFrame.width + watermarkMargin * 2),
                height: max(minimumButtonSize.height, watermarkFrame.height + watermarkMargin * 2)
            )
            return CGRect(
                x: watermarkFrame.midX - buttonSize.width / 2,
                y: watermarkFrame.midY - buttonSize.height / 2,
                width: buttonSize.width,
                height: buttonSize.height
            )
        }
    }

    /// Full-screen launch splash: plays the bundled `LaunchAnimation.mp4` as a
    /// seamless, *infinite* loop with sound. It never auto-dismisses — the reader
    /// taps the "Begin" button to enter the app.
    ///
    /// The video is hardware-decoded through an `AVPlayerLayer`; an
    /// `AVPlayerLooper` gives a gap-free loop. A backdrop color identical to the
    /// system launch screen fills the width-fit letterbox so there is no flash.
    struct LaunchScreenView: View {
        @Environment(\.appLanguage) private var lang
        /// Invoked when the reader taps the enter button.
        let onFinish: () -> Void

        /// Matches `LaunchBackground` (the video's first-frame color, #2C2820).
        private static let backdrop = Color(red: 44 / 255, green: 40 / 255, blue: 32 / 255)
        /// Luminous gold matched to the 太极 icon / calligraphy in the animation.
        private static let gold = Color(red: 0xE0 / 255, green: 0xC5 / 255, blue: 0x7C / 255)

        private let url = Bundle.main.url(forResource: "LaunchAnimation", withExtension: "mp4")

        var body: some View {
            GeometryReader { geometry in
                ZStack {
                    Self.backdrop
                    if let url {
                        LoopingVideoPlayer(url: url)
                    }
                }
                .overlay {
                    enterButton(frame: LaunchOverlayLayout.buttonFrame(in: geometry.size))
                }
            }
            .ignoresSafeArea()
            .onDisappear {
                // Let the user's paused audio (if any) resume when we leave.
                try? AVAudioSession.sharedInstance()
                    .setActive(false, options: .notifyOthersOnDeactivation)
            }
        }

        private func enterButton(frame: CGRect) -> some View {
            Button(action: onFinish) {
                Text(lang.ui("Begin"))
                    .font(DSFont.serif(16.5, weight: .medium))
                    .tracking(3)
                    .foregroundStyle(Self.gold)
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
            }
            .buttonStyle(.plain)
            .frame(width: frame.width, height: frame.height)
            .background(Capsule().fill(Self.backdrop))
            .overlay(Capsule().strokeBorder(Self.gold.opacity(0.6), lineWidth: 1))
            .position(x: frame.midX, y: frame.midY)
            .accessibilityIdentifier("launch-enter")
        }
    }

    /// UIKit-backed `AVPlayerLayer` host with gap-free looping and sound.
    private struct LoopingVideoPlayer: UIViewRepresentable {
        let url: URL

        func makeUIView(context _: Context) -> PlayerUIView { PlayerUIView(url: url) }
        func updateUIView(_: PlayerUIView, context _: Context) {}
    }

    private final class PlayerUIView: UIView {
        override static var layerClass: AnyClass { AVPlayerLayer.self }
        private var playerLayer: AVPlayerLayer {
            guard let playerLayer = layer as? AVPlayerLayer else {
                fatalError("PlayerUIView.layer must be an AVPlayerLayer")
            }
            return playerLayer
        }

        private let player = AVQueuePlayer()
        private var looper: AVPlayerLooper? // retained — drives the seamless loop

        init(url: URL) {
            super.init(frame: .zero)
            // Route audio so the launch sound plays even with the silent switch on.
            // Deactivated in LaunchScreenView.onDisappear so background audio resumes.
            let session = AVAudioSession.sharedInstance()
            try? session.setCategory(.playback, mode: .moviePlayback)
            try? session.setActive(true)

            backgroundColor = UIColor(red: 44 / 255, green: 40 / 255, blue: 32 / 255, alpha: 1)
            player.isMuted = false
            looper = AVPlayerLooper(player: player, templateItem: AVPlayerItem(url: url))
            playerLayer.player = player
            // Width-fit: full video width, never crop the sides; the shorter-than-
            // screen height leaves top/bottom bands filled by the backdrop color.
            playerLayer.videoGravity = .resizeAspect
            player.play()
        }

        @available(*, unavailable)
        required init?(coder _: NSCoder) { fatalError("init(coder:) is not used") }
    }
#endif
