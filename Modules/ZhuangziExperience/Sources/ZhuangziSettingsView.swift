import Foundation
import ModelDelivery
import Purchases
import SwiftUI

private enum NarrationStyle: String, CaseIterable, Identifiable {
    case storyVoices = "Story Voices"
    case singleNarrator = "Single Narrator"
    var id: String { rawValue }
}

struct ZhuangziSettingsView: View {
    @Bindable var store: StoreModel
    @Bindable var narration: NarrationPreparationModel
    @AppStorage("zhuangzi.narrationStyle") private var narrationStyle = NarrationStyle.singleNarrator.rawValue
    @AppStorage("zhuangzi.productAnalyticsEnabled") private var analyticsEnabled = true
    @State private var purchaseMessage: String?

    var body: some View {
        Form {
            Section("Narration") {
                Picker("Narration Style", selection: $narrationStyle) {
                    ForEach(NarrationStyle.allCases) { style in
                        Text(style.rawValue).tag(style.rawValue)
                    }
                }
                HStack {
                    VStack(alignment: .leading) {
                        Text("Narration Resources")
                        Text(narration.statusText)
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                    Spacer()
                    Button("Prepare") {
                        narration.requestPreparation(trigger: .settingsPrepare)
                    }
                }
                if let progress = narration.downloadState.progress, !narration.isReady {
                    ProgressView(value: progress)
                }
                if narration.downloadState.canRetry {
                    Button("Retry Narration Setup", action: narration.retry)
                }
            }
            Section("Reading") {
                Picker("Text Size", selection: .constant("Standard")) {
                    Text("Standard").tag("Standard")
                    Text("Large").tag("Large")
                }
            }
            Section("Purchases") {
                purchaseButton
                restoreButton
                purchaseStatus
            }
            Section("Privacy") {
                Toggle("Product Analytics", isOn: $analyticsEnabled)
                Button("Delete Product Analytics Data", role: .destructive) {}
                NavigationLink("Privacy Policy") { Text("Privacy policy is pending vendor review.") }
            }
            Section("About") {
                LabeledContent("Edition", value: "English · Editorial draft")
                Link(
                    "Support",
                    destination: URL(string: "https://rockhammerlabs.com/") ?? URL.temporaryDirectory
                )
            }
        }
        .scrollContentBackground(.hidden)
        .background(ZhuangziTheme.background)
        .navigationTitle("Settings")
    }

    private var purchaseButton: some View {
        Button(store.primaryDisplayPrice.map { "Unlock Full Zhuangzi · \($0)" } ?? "Unlock Full Zhuangzi") {
            Task {
                purchaseMessage = await Self.message(for: store.purchasePrimary())
            }
        }
        .disabled(!ZhuangziPurchasePolicy.canStartPurchase(
            isUnlocked: store.isUnlocked,
            isLoading: store.isLoading,
            isPurchasing: store.isPurchasing
        ))
    }

    private var restoreButton: some View {
        Button("Restore Purchases") {
            Task {
                purchaseMessage = await store.restore()
                    ? "Your purchase has been restored."
                    : "No previous purchase was found for this Apple Account."
            }
        }
        .disabled(store.isRestoring)
    }

    @ViewBuilder private var purchaseStatus: some View {
        if store.isUnlocked {
            Label("Full Zhuangzi unlocked", systemImage: "checkmark.seal.fill")
                .foregroundStyle(ZhuangziTheme.jade)
        }
        if let purchaseMessage {
            Text(purchaseMessage)
                .font(.footnote)
                .foregroundStyle(.secondary)
        }
    }

    private static func message(for outcome: PurchaseOutcome) -> String {
        switch outcome {
        case .purchased:
            "Full Zhuangzi is now unlocked."
        case .cancelled:
            "Purchase cancelled."
        case .pending:
            "Purchase pending approval. Access will unlock after confirmation."
        case .productUnavailable:
            "This purchase is not available in your current storefront."
        case .verificationFailed:
            "The purchase could not be verified. Please try Restore Purchases."
        case .failed:
            "The purchase could not be completed. Please try again."
        }
    }
}
