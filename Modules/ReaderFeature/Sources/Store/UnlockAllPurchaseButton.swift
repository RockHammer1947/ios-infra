import DaodejingContent
import DesignSystem
import Purchases
import SwiftUI

/// Pure presentation policy for the unlock action. The free-read counter is an
/// explicit input so tests guard the product rule: spending all five previews
/// must never remove or disable the purchase path.
struct UnlockPurchasePresentation: Equatable {
    enum Feedback: Equatable {
        case cancelled
        case pending
        case productUnavailable
        case productRequestFailed
        case purchaseFailed
        case verificationFailed
        case restoreFailed

        var isError: Bool {
            self != .cancelled && self != .pending
        }
    }

    private(set) var feedback: Feedback?

    func canTriggerPurchase(
        remainingFreeReads _: Int,
        storeCanPurchase: Bool,
        requestInFlight: Bool
    ) -> Bool {
        storeCanPurchase && !requestInFlight
    }

    func canTriggerRestore(
        remainingFreeReads _: Int,
        storeIsPurchasing: Bool,
        storeIsRestoring: Bool,
        requestInFlight: Bool
    ) -> Bool {
        !storeIsPurchasing && !storeIsRestoring && !requestInFlight
    }

    mutating func clearFeedback() {
        feedback = nil
    }

    mutating func record(outcome: PurchaseOutcome, issue: StoreIssue?) {
        switch outcome {
        case .purchased:
            feedback = nil
        case .cancelled:
            feedback = .cancelled
        case .pending:
            feedback = .pending
        case .productUnavailable:
            feedback = issue == .productRequestFailed ? .productRequestFailed : .productUnavailable
        case .verificationFailed:
            feedback = .verificationFailed
        case .failed:
            feedback = Self.feedback(for: issue) ?? .purchaseFailed
        }
    }

    static func feedback(for issue: StoreIssue?) -> Feedback? {
        switch issue {
        case .productUnavailable:
            .productUnavailable
        case .productRequestFailed:
            .productRequestFailed
        case .purchaseFailed:
            .purchaseFailed
        case .verificationFailed:
            .verificationFailed
        case .restoreFailed:
            .restoreFailed
        case nil:
            nil
        }
    }
}

enum UnlockAllPurchaseButtonStyle {
    case prominent
    case compact
}

/// Shared purchase CTA used both before and after the five free reads are spent.
/// A missing StoreKit product remains tappable: `purchasePrimary()` retries the
/// catalog request and reports why it could not continue.
struct UnlockAllPurchaseButton: View {
    let style: UnlockAllPurchaseButtonStyle
    let remainingFreeReads: Int

    @Environment(StoreModel.self) private var store
    @Environment(\.appLanguage) private var lang
    @State private var presentation = UnlockPurchasePresentation()
    @State private var requestInFlight = false

    var body: some View {
        VStack(spacing: 8) {
            Button {
                Task { await buy() }
            } label: {
                buttonLabel
            }
            .buttonStyle(.plain)
            .disabled(!canTriggerPurchase)
            .accessibilityIdentifier("unlock-all")

            if !isBusy, let feedback = visibleFeedback {
                Text(feedbackMessage(feedback))
                    .font(DSFont.sans(11.5))
                    .multilineTextAlignment(.center)
                    .foregroundStyle(feedback.isError ? Color.red : DSColor.textTertiary)
                    .accessibilityIdentifier("unlock-purchase-feedback")
            }
        }
    }

    @ViewBuilder
    private var buttonLabel: some View {
        let content = HStack(spacing: style == .prominent ? 8 : 6) {
            if isBusy {
                ProgressView()
                    .controlSize(.small)
                    .tint(style == .prominent ? DSColor.background : DSColor.accentSoft)
            }
            Text(buttonTitle)
                .font(DSFont.sans(style == .prominent ? 14.5 : 12.5, weight: .medium))
        }

        switch style {
        case .prominent:
            content
                .foregroundStyle(DSColor.background)
                .frame(maxWidth: .infinity)
                .padding(.vertical, 13)
                .background(Capsule().fill(DSColor.accent))
        case .compact:
            content
                .foregroundStyle(DSColor.accentSoft)
        }
    }

    private var canTriggerPurchase: Bool {
        presentation.canTriggerPurchase(
            remainingFreeReads: remainingFreeReads,
            storeCanPurchase: store.canPurchase && !store.isRestoring,
            requestInFlight: requestInFlight
        )
    }

    private var isBusy: Bool {
        requestInFlight || store.isLoading || store.isPurchasing
    }

    private var visibleFeedback: UnlockPurchasePresentation.Feedback? {
        UnlockPurchasePresentation.feedback(for: store.lastIssue) ?? presentation.feedback
    }

    private var buttonTitle: String {
        if store.isLoading {
            return lang.pick("正在载入购买项目…", "Loading purchase…")
        }
        if store.isPurchasing {
            return lang.pick("正在购买…", "Purchasing…")
        }
        if requestInFlight {
            return lang.pick("正在连接 App Store…", "Connecting to App Store…")
        }

        let base = lang.pick("解锁全本", "Unlock all")
        if let price = store.primaryDisplayPrice { return "\(base) · \(price)" }
        return base
    }

    private func feedbackMessage(_ feedback: UnlockPurchasePresentation.Feedback) -> String {
        switch feedback {
        case .cancelled:
            lang.pick("购买已取消，您可以随时重试。", "Purchase cancelled. You can try again anytime.")
        case .pending:
            lang.pick(
                "购买正在等待批准，通过后将自动解锁。",
                "Purchase is pending approval. Access will unlock once Apple approves it."
            )
        case .productUnavailable:
            lang.pick(
                "当前暂时无法购买此解锁项目，请稍后重试。",
                "This purchase is currently unavailable. Please try again later."
            )
        case .productRequestFailed:
            lang.pick(
                "无法连接 App Store，请检查网络后重试。",
                "Couldn't reach the App Store. Check your connection and try again."
            )
        case .purchaseFailed:
            lang.pick("购买未完成，请重试。", "The purchase couldn't be completed. Please try again.")
        case .verificationFailed:
            lang.pick(
                "无法验证购买，请尝试恢复购买或联系支持。",
                "We couldn't verify the purchase. Try Restore Purchase or contact support."
            )
        case .restoreFailed:
            lang.pick(
                "恢复购买失败，请检查网络后重试。",
                "Restore Purchase failed. Check your connection and try again."
            )
        }
    }

    @MainActor
    private func buy() async {
        guard canTriggerPurchase else { return }
        requestInFlight = true
        presentation.clearFeedback()
        let outcome = await store.purchasePrimary()
        presentation.record(outcome: outcome, issue: store.lastIssue)
        requestInFlight = false
    }
}

/// Recovery is offered alongside every purchase entry point, including while
/// free previews remain. Restoring an existing entitlement never consumes a
/// free read and does not depend on the product catalog being loaded.
struct RestorePurchasesButton: View {
    let remainingFreeReads: Int
    var showsOutcome = false

    @Environment(StoreModel.self) private var store
    @Environment(\.appLanguage) private var lang
    @State private var requestInFlight = false
    @State private var feedback: RestorePurchaseFeedback?

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            restoreButton
            if showsOutcome, !isBusy, let feedback {
                Text(lang.ui(feedback.key))
                    .font(DSFont.sans(12))
                    .foregroundStyle(DSColor.textBody)
                    .accessibilityIdentifier("restore-purchases-feedback")
            }
        }
    }

    private var restoreButton: some View {
        Button {
            Task { await restore() }
        } label: {
            HStack(spacing: 6) {
                if isBusy {
                    ProgressView()
                        .controlSize(.small)
                }
                Text(buttonTitle)
            }
            .frame(minHeight: 44)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .font(DSFont.sans(12))
        .foregroundStyle(showsOutcome ? DSColor.readableAccent : DSColor.textTertiary)
        .disabled(!canTriggerRestore)
        .accessibilityIdentifier("restore-purchases")
        .accessibilityLabel(Text(buttonTitle))
        .accessibilityHint(Text(lang.pick(
            "检查当前 Apple 账户是否有可恢复的购买。",
            "Checks this Apple Account for a previous purchase."
        )))
    }

    private var isBusy: Bool {
        requestInFlight || store.isRestoring
    }

    private var canTriggerRestore: Bool {
        UnlockPurchasePresentation().canTriggerRestore(
            remainingFreeReads: remainingFreeReads,
            storeIsPurchasing: store.isPurchasing,
            storeIsRestoring: store.isRestoring,
            requestInFlight: requestInFlight
        )
    }

    private var buttonTitle: String {
        isBusy
            ? lang.pick("正在恢复购买…", "Restoring Purchases…")
            : lang.pick("恢复购买", "Restore Purchases")
    }

    @MainActor
    private func restore() async {
        guard canTriggerRestore else { return }
        requestInFlight = true
        defer { requestInFlight = false }
        feedback = nil
        let restored = await store.restore()
        feedback = RestorePurchaseFeedback(restored: restored, issue: store.lastIssue)
    }
}

enum RestorePurchaseFeedback: Equatable {
    case available, notFound, failed

    init(restored: Bool, issue: StoreIssue?) {
        if issue == .restoreFailed {
            self = .failed
        } else {
            self = restored ? .available : .notFound
        }
    }

    var key: String {
        switch self {
        case .available: "Full Access is available."
        case .notFound: "No previous purchase found for this Apple Account."
        case .failed: "Restore Purchase failed. Check your connection and try again."
        }
    }
}
