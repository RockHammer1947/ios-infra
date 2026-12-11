import Audio
import DaodejingContent
import DesignSystem
import Purchases
import SwiftUI

struct NarrationStorageCard: View {
    @Environment(SpeechPlayer.self) private var speech
    @Environment(StoreModel.self) private var store
    @Environment(TrialAccess.self) private var trial
    @Environment(\.appLanguage) private var lang
    @ScaledMetric(relativeTo: .caption) private var headingSize: CGFloat = 11.5
    @ScaledMetric(relativeTo: .body) private var narratorSize: CGFloat = 14
    @ScaledMetric(relativeTo: .caption) private var detailSize: CGFloat = 12
    @ScaledMetric(relativeTo: .caption2) private var noteSize: CGFloat = 10.5
    @ScaledMetric(relativeTo: .footnote) private var actionSize: CGFloat = 13
    @State private var preparation = RecordedNarrationPreparationState()
    @State private var issue: String?
    @State private var deleting = false
    @State private var working = false

    private var chapters: Set<Int> { store.isUnlocked ? Set(1...81) : trial.unlocked.intersection(Set(1...81)) }
    private var selection: NarrationPreparationSelection {
        NarrationPreparationSelection(locale: lang.localeIdentifier, chapters: chapters)
    }
    private var plan: NarrationDownloadPlan? { preparation.plan(for: selection) }
    private var downloads: RecordedNarrationDownloads? { speech.narrationDownloads }
    private var status: NarrationDownloadStatus? { downloads?.status(locale: lang.localeIdentifier) }
    private var consentBinding: Binding<NarrationStorageConsent?> {
        Binding(get: { preparation.consent(for: selection) },
                set: { _ in preparation.dismissConsent() })
    }
    private func editionName(for locale: String) -> String {
        Locale(identifier: locale).localizedString(forIdentifier: locale) ?? locale
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(lang.ui("NARRATION · %@", lang.displayName))
                .font(DSFont.sans(headingSize, weight: .medium)).tracking(1.5).foregroundStyle(DSColor.textBody)
                .accessibilityAddTraits(.isHeader)
            if let downloads {
                Text(downloads.narratorName(locale: lang.localeIdentifier) ?? lang.ui("Narrator"))
                    .font(DSFont.sans(narratorSize)).foregroundStyle(DSColor.textBody)
                Text(lang.ui(store.isUnlocked
                    ? "Prepare all 81 chapters in this language for offline listening. Your purchase covers every language."
                    : "Prepare only the chapters you have chosen to try. Free chapter access is shared across languages."))
                    .font(DSFont.sans(detailSize)).foregroundStyle(DSColor.textBody)
                if let status, status.totalBytes > 0 {
                    Text(lang.ui("%@ of %@ prepared", size(status.downloadedBytes), size(status.totalBytes)))
                        .font(DSFont.sans(detailSize)).foregroundStyle(DSColor.textBody)
                    if status.pendingFiles > 0 {
                        ProgressView(value: status.progress ?? 0).tint(DSColor.accent)
                            .accessibilityLabel(lang.ui("Narration preparation progress"))
                            .accessibilityValue(NarrationAccessibility.progressValue(status.progress ?? 0, locale: lang.localeIdentifier))
                        ViewThatFits(in: .horizontal) {
                            HStack(alignment: .firstTextBaseline) {
                                preparationState(status).fixedSize()
                                Spacer(minLength: 12)
                                transferToggle(status, downloads: downloads).fixedSize()
                            }
                            VStack(alignment: .leading, spacing: 0) {
                                preparationState(status)
                                transferToggle(status, downloads: downloads)
                            }
                        }
                        Text(lang.ui("Pause and resume apply to all narration downloads."))
                            .font(DSFont.sans(noteSize)).foregroundStyle(DSColor.textBody)
                    }
                }
                if let issue, preparation.currentSelection == selection {
                    Text(lang.ui(issue)).font(DSFont.sans(detailSize)).foregroundStyle(DSColor.textBody)
                } else if status?.phase == .failed, let failure = downloads.failure {
                    Text(lang.ui(RecordedNarrationIssue.download(failure).userMessage))
                        .font(DSFont.sans(detailSize)).foregroundStyle(DSColor.textBody)
                }
                if let plan, plan.additionalBytes > 0,
                   (status?.pendingFiles ?? 0) == 0 || (status?.totalBytes ?? 0) < plan.totalBytes {
                    Button {
                        preparation.presentConsent(for: selection)
                    } label: {
                        Text(lang.ui("Prepare narration · %@", size(plan.additionalBytes)))
                            .frame(minHeight: 44, alignment: .leading).contentShape(Rectangle())
                    }
                    .font(DSFont.sans(actionSize, weight: .medium)).foregroundStyle(DSColor.readableAccent)
                    .disabled(working || chapters.isEmpty)
                    .accessibilityIdentifier("settings-prepare-narration")
                } else if chapters.isEmpty {
                    Text(lang.ui("Choose a free chapter to start listening."))
                        .font(DSFont.sans(detailSize)).foregroundStyle(DSColor.textBody)
                } else if status?.pendingFiles == 0, plan != nil {
                    Label(lang.ui("Ready for offline listening"), systemImage: "checkmark.circle")
                        .font(DSFont.sans(detailSize)).foregroundStyle(DSColor.readableAccent)
                }
                if (status?.totalBytes ?? 0) > 0 {
                    Button(role: .destructive) { deleting = true } label: {
                        Text(lang.ui("Remove downloaded narration"))
                            .frame(minHeight: 44, alignment: .leading).contentShape(Rectangle())
                    }
                        .font(DSFont.sans(detailSize)).foregroundStyle(DSColor.textBody).disabled(working)
                        .accessibilityIdentifier("settings-remove-narration")
                }
            } else {
                Text(lang.ui("Narration is not available for this edition yet."))
                    .font(DSFont.sans(detailSize)).foregroundStyle(DSColor.textBody)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading).padding(16)
        .background(RoundedRectangle(cornerRadius: DSMetrics.radiusCard).fill(DSColor.card))
        .overlay(RoundedRectangle(cornerRadius: DSMetrics.radiusCard).strokeBorder(DSColor.border, lineWidth: 1))
        .task(id: selection) { await refreshPlan(selecting: true) }
        .onChange(of: selection) { _, _ in
            issue = nil
            deleting = false
            preparation.dismissConsent()
        }
        .onDisappear { preparation.invalidate() }
        .onChange(of: downloads?.completedAssetRevision) { _, _ in Task { await refreshPlan() } }
        .sheet(item: consentBinding) { consent in
            let consentLanguage = ContentLanguage(rawValue: consent.selection.locale) ?? lang
            NarrationPreparationSheet(bytes: consent.additionalBytes,
                detail: consentLanguage.ui(consent.selection.chapters.count == 1
                    ? "Prepare %d chapter in %@ for offline listening. No other language is downloaded."
                    : "Prepare %d chapters in %@ for offline listening. No other language is downloaded.",
                    consent.selection.chapters.count, editionName(for: consent.selection.locale))) { cellular in
                guard let accepted = preparation.acceptConsent(consent.id, currentSelection: selection) else { return }
                Task { await prepare(accepted, cellular: cellular) }
            } cancel: { preparation.dismissConsent() }
            .environment(\.appLanguage, consentLanguage)
        }
        .confirmationDialog(lang.ui("Remove narration in %@?", editionName(for: lang.localeIdentifier)), isPresented: $deleting, titleVisibility: .visible) {
            Button(lang.ui("Remove narration"), role: .destructive) {
                speech.stop()
                Task { await remove() }
            }
        } message: {
            Text(lang.ui("Text, bookmarks and your purchase remain. You can prepare narration again later."))
        }
    }

    private func preparationState(_ status: NarrationDownloadStatus) -> some View {
        Text(lang.ui(status.phase == .paused ? "Preparation paused"
            : status.phase == .waitingForNetwork ? "Waiting for a connection" : "Preparing narration"))
            .font(DSFont.sans(detailSize)).foregroundStyle(DSColor.textBody)
            .fixedSize(horizontal: false, vertical: true)
    }

    private func transferToggle(_ status: NarrationDownloadStatus, downloads: RecordedNarrationDownloads) -> some View {
        Button {
            do {
                if status.phase == .paused || status.phase == .failed { try downloads.retry() }
                else { try downloads.pause() }
            } catch { issue = "Could not update the download. Please try again." }
        } label: {
            Text(lang.ui(status.phase == .paused || status.phase == .failed ? "Resume downloads" : "Pause downloads"))
                .frame(minWidth: 44, minHeight: 44, alignment: .leading).contentShape(Rectangle())
        }
        .font(DSFont.sans(detailSize, weight: .medium)).foregroundStyle(DSColor.readableAccent)
        .accessibilityIdentifier("settings-narration-download-toggle")
    }

    private func size(_ bytes: Int64) -> String {
        bytes.formatted(.byteCount(style: .file).locale(Locale(identifier: lang.localeIdentifier)))
    }
    private func refreshPlan(selecting: Bool = false) async {
        guard !Task.isCancelled, let downloads else { return }
        let selected = selection
        guard selecting || preparation.currentSelection == selected else { return }
        let request = preparation.begin(selected)
        do {
            let result = try await downloads.plan(locale: request.selection.locale,
                chapters: request.selection.chapters, accessible: request.selection.chapters)
            guard !Task.isCancelled, preparation.complete(request, plan: result) else { return }
            issue = nil
        } catch {
            guard !Task.isCancelled, preparation.isCurrent(request) else { return }
            issue = "Narration could not be checked. Please try again."
        }
    }
    private func prepare(_ accepted: NarrationStorageConsent, cellular: Bool) async {
        guard let downloads, !working, accepted.selection == selection else { return }
        working = true
        defer { working = false }
        do {
            try await downloads.request(locale: accepted.selection.locale, chapters: accepted.selection.chapters,
                accessible: chapters, allowsCellularAccess: cellular, maximumAdditionalBytes: accepted.additionalBytes)
            guard accepted.selection == selection else { return }
            await refreshPlan()
        } catch let failure as NarrationDownloadFailure {
            guard accepted.selection == selection else { return }
            await refreshPlan()
            issue = RecordedNarrationIssue.download(failure).userMessage
        } catch {
            guard accepted.selection == selection else { return }
            issue = "Narration could not be prepared. Please try again."
        }
    }
    private func remove() async {
        guard let downloads, !working else { return }
        working = true
        defer { working = false }
        do {
            try await downloads.remove(locale: lang.localeIdentifier)
            await refreshPlan()
        } catch { issue = "Narration could not be removed. Please try again." }
    }
}
