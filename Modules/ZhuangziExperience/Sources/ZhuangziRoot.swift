import ModelDelivery
import Purchases
import SwiftUI

public struct ZhuangziRoot: View {
    @State private var store = StoreModel(
        productIDs: ["com.rockhammerlabs.zhuangzi.fullaccess"]
    )
    @State private var narration = NarrationPreparationModel()
    @State private var saved = ZhuangziSavedStore()

    public init() {}

    public var body: some View {
        TabView {
            NavigationStack { WanderView(narration: narration, saved: saved) }
                .tabItem { Label("Wander", systemImage: "sparkles") }
            NavigationStack { StoriesView(narration: narration, saved: saved) }
                .tabItem { Label("Stories", systemImage: "point.3.connected.trianglepath.dotted") }
            NavigationStack { SavedView(narration: narration, saved: saved) }
                .tabItem { Label("Saved", systemImage: "bookmark") }
            NavigationStack { ZhuangziSettingsView(store: store, narration: narration) }
                .tabItem { Label("Settings", systemImage: "slider.horizontal.3") }
        }
        .tint(ZhuangziTheme.jade)
        .preferredColorScheme(.dark)
        .sheet(item: $narration.prompt) { prompt in
            NarrationPreparationDisclosure(
                prompt: prompt,
                downloadSizeText: narration.downloadSizeText,
                useWiFiOnly: narration.approveWiFiOnly,
                useCellular: narration.approveCellular,
                deferPreparation: narration.deferPreparation
            )
        }
        .task {
            await store.refresh()
            if store.products.isEmpty {
                await store.loadProducts()
            }
        }
    }
}

private struct WanderView: View {
    @Bindable var narration: NarrationPreparationModel
    @Bindable var saved: ZhuangziSavedStore
    private let featured = ZhuangziDevelopmentCatalog.featured[0]

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 28) {
                VStack(alignment: .leading, spacing: 7) {
                    Text("ZHUANGZI")
                        .font(.caption.weight(.semibold))
                        .tracking(4)
                        .foregroundStyle(ZhuangziTheme.jade)
                    Text("Wander beyond\nthe familiar.")
                        .font(.system(size: 39, weight: .medium, design: .serif))
                        .foregroundStyle(ZhuangziTheme.parchment)
                }

                NavigationLink(value: featured) {
                    FeaturedParableCard(parable: featured)
                }
                .buttonStyle(.plain)

                VStack(alignment: .leading, spacing: 15) {
                    Text("Paths to wander")
                        .font(.title3.weight(.semibold))
                        .foregroundStyle(ZhuangziTheme.parchment)
                    LazyVGrid(columns: [.init(.flexible()), .init(.flexible())], spacing: 12) {
                        ForEach(["Freedom", "Transformation", "Usefulness", "Perspective"], id: \.self) { theme in
                            HStack {
                                Circle().fill(ZhuangziTheme.ember).frame(width: 7, height: 7)
                                Text(theme).font(.subheadline.weight(.medium))
                                Spacer()
                            }
                            .foregroundStyle(ZhuangziTheme.parchment)
                            .padding(16)
                            .background(ZhuangziTheme.raisedInk, in: RoundedRectangle(cornerRadius: 16))
                        }
                    }
                }

                Text(
                    "The complete 33-chapter English edition will appear here only after "
                        + "the Chinese master and editorial adaptation pass review."
                )
                .font(.footnote)
                .foregroundStyle(ZhuangziTheme.muted)
                .padding(.bottom, 16)
            }
            .padding(22)
        }
        .background(ZhuangziTheme.background.ignoresSafeArea())
        .navigationDestination(for: ParableSummary.self) { parable in
            ParableDevelopmentView(parable: parable, narration: narration, saved: saved)
        }
    }
}

private struct FeaturedParableCard: View {
    let parable: ParableSummary

    var body: some View {
        VStack(alignment: .leading, spacing: 22) {
            HStack {
                Text("FEATURED PARABLE")
                    .font(.caption2.weight(.bold))
                    .tracking(1.7)
                    .foregroundStyle(ZhuangziTheme.ember)
                Spacer()
                Image(systemName: "arrow.up.right")
                    .foregroundStyle(ZhuangziTheme.jade)
            }
            Spacer(minLength: 26)
            Image(systemName: "butterfly")
                .font(.system(size: 38, weight: .light))
                .foregroundStyle(ZhuangziTheme.jade)
            Text(parable.title)
                .font(.system(size: 30, weight: .semibold, design: .serif))
                .foregroundStyle(ZhuangziTheme.parchment)
            HStack {
                Text(parable.chapterTitle)
                Spacer()
                Text("\(parable.estimatedMinutes) min")
            }
            .font(.caption)
            .foregroundStyle(ZhuangziTheme.muted)
        }
        .padding(22)
        .frame(maxWidth: .infinity, minHeight: 290, alignment: .leading)
        .background(
            LinearGradient(
                colors: [ZhuangziTheme.raisedInk, ZhuangziTheme.jade.opacity(0.12)],
                startPoint: .topLeading,
                endPoint: .bottomTrailing
            ),
            in: RoundedRectangle(cornerRadius: 28, style: .continuous)
        )
        .overlay(
            RoundedRectangle(cornerRadius: 28, style: .continuous)
                .stroke(ZhuangziTheme.jade.opacity(0.22), lineWidth: 1)
        )
    }
}

private struct StoriesView: View {
    @Bindable var narration: NarrationPreparationModel
    @Bindable var saved: ZhuangziSavedStore
    @State private var searchText = ""
    @State private var selectedTheme: String?

    private var results: [ParableSummary] {
        ParableAtlas.filter(
            ZhuangziDevelopmentCatalog.featured,
            using: ParableAtlasQuery(text: searchText, theme: selectedTheme)
        )
    }

    var body: some View {
        ZStack {
            ZhuangziTheme.background.ignoresSafeArea()
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    Text("Parable Atlas")
                        .font(.system(size: 34, weight: .medium, design: .serif))
                        .foregroundStyle(ZhuangziTheme.parchment)
                    Text("Enter through a story, a voice, or a question.")
                        .foregroundStyle(ZhuangziTheme.muted)

                    ScrollView(.horizontal, showsIndicators: false) {
                        HStack {
                            FilterChip(title: "All", selected: selectedTheme == nil) { selectedTheme = nil }
                            ForEach(["Freedom", "Transformation", "Usefulness", "Perspective"], id: \.self) { theme in
                                FilterChip(title: theme, selected: selectedTheme == theme) {
                                    selectedTheme = theme
                                }
                            }
                        }
                    }

                    LazyVStack(spacing: 11) {
                        ForEach(results) { parable in
                            NavigationLink(value: parable) {
                                ParableRow(parable: parable)
                            }
                            .buttonStyle(.plain)
                        }
                    }
                }
                .padding(22)
            }
        }
        .searchable(text: $searchText, prompt: "Story, person, or alias")
        .navigationDestination(for: ParableSummary.self) { parable in
            ParableDevelopmentView(parable: parable, narration: narration, saved: saved)
        }
    }
}

private struct FilterChip: View {
    let title: String
    let selected: Bool
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Text(title)
                .font(.footnote.weight(.semibold))
                .foregroundStyle(selected ? ZhuangziTheme.ink : ZhuangziTheme.parchment)
                .padding(.horizontal, 14)
                .padding(.vertical, 9)
                .background(selected ? ZhuangziTheme.jade : ZhuangziTheme.raisedInk, in: Capsule())
        }
    }
}

private struct ParableRow: View {
    let parable: ParableSummary

    var body: some View {
        HStack(spacing: 14) {
            Circle()
                .fill(parable.isFree ? ZhuangziTheme.jade : ZhuangziTheme.raisedInk)
                .frame(width: 42, height: 42)
                .overlay(Image(systemName: parable.isFree ? "book.pages" : "lock").foregroundStyle(ZhuangziTheme.ink))
            VStack(alignment: .leading, spacing: 4) {
                Text(parable.title).font(.headline).foregroundStyle(ZhuangziTheme.parchment)
                Text("\(parable.division.title) · \(parable.estimatedMinutes) min")
                    .font(.caption)
                    .foregroundStyle(ZhuangziTheme.muted)
            }
            Spacer()
            Image(systemName: "chevron.right").foregroundStyle(ZhuangziTheme.muted)
        }
        .padding(15)
        .background(ZhuangziTheme.raisedInk, in: RoundedRectangle(cornerRadius: 17))
    }
}

private struct ParableDevelopmentView: View {
    let parable: ParableSummary
    @Bindable var narration: NarrationPreparationModel
    @Bindable var saved: ZhuangziSavedStore
    @State private var original = OriginalTextDisclosure()

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 22) {
                Text(parable.division.title.uppercased())
                    .font(.caption.weight(.semibold))
                    .tracking(2)
                    .foregroundStyle(ZhuangziTheme.jade)
                Text(parable.title)
                    .font(.system(size: 38, weight: .medium, design: .serif))
                    .foregroundStyle(ZhuangziTheme.parchment)
                Text(parable.chapterTitle)
                    .foregroundStyle(ZhuangziTheme.muted)

                Button {
                    narration.requestPreparation(trigger: .listenIntent)
                } label: {
                    Label(
                        narration.isReady ? "Narration Ready" : "Listen",
                        systemImage: narration.isReady ? "checkmark.circle.fill" : "headphones"
                    )
                    .frame(maxWidth: .infinity)
                }
                .buttonStyle(.borderedProminent)
                .tint(ZhuangziTheme.jade)
                .foregroundStyle(ZhuangziTheme.ink)

                if narration.isPreparationRequested, !narration.isReady {
                    VStack(alignment: .leading, spacing: 8) {
                        Text(narration.statusText)
                            .font(.footnote.weight(.semibold))
                        if let progress = narration.downloadState.progress {
                            ProgressView(value: progress).tint(ZhuangziTheme.jade)
                        }
                    }
                    .foregroundStyle(ZhuangziTheme.muted)
                }

                VStack(alignment: .leading, spacing: 12) {
                    Label("Editorial gate active", systemImage: "checkmark.seal")
                        .font(.headline)
                        .foregroundStyle(ZhuangziTheme.ember)
                    Text(
                        "Story text is intentionally absent from this development build until "
                            + "the Chinese master is approved and the English edition is rewritten "
                            + "for contemporary Western readers."
                    )
                    .foregroundStyle(ZhuangziTheme.parchment.opacity(0.82))
                }
                .padding(18)
                .background(ZhuangziTheme.raisedInk, in: RoundedRectangle(cornerRadius: 18))

                DisclosureGroup(isExpanded: Binding(
                    get: { original.isExpanded },
                    set: { value in original = OriginalTextDisclosure(isExpanded: value) }
                )) {
                    Text("Original Text will be available here as an optional reference layer after editorial approval.")
                        .font(.footnote)
                        .foregroundStyle(ZhuangziTheme.muted)
                        .padding(.top, 12)
                } label: {
                    Text("Original Text")
                        .font(.headline)
                        .foregroundStyle(ZhuangziTheme.parchment)
                }
                .tint(ZhuangziTheme.jade)
                .padding(18)
                .background(ZhuangziTheme.raisedInk, in: RoundedRectangle(cornerRadius: 18))
            }
            .padding(22)
        }
        .background(ZhuangziTheme.background.ignoresSafeArea())
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) {
                Button {
                    saved.toggle(parable)
                } label: {
                    Image(systemName: saved.contains(parable) ? "bookmark.fill" : "bookmark")
                }
                .accessibilityLabel(saved.contains(parable) ? "Remove Bookmark" : "Add Bookmark")
            }
        }
    }
}

private struct SavedView: View {
    @Bindable var narration: NarrationPreparationModel
    @Bindable var saved: ZhuangziSavedStore

    private var parables: [ParableSummary] {
        saved.savedParables(in: ZhuangziDevelopmentCatalog.featured)
    }

    var body: some View {
        ZStack {
            ZhuangziTheme.background.ignoresSafeArea()
            if parables.isEmpty {
                ContentUnavailableView(
                    "No Saved Stories",
                    systemImage: "bookmark",
                    description: Text("Save a passage or parable to return to it here.")
                )
                .foregroundStyle(ZhuangziTheme.parchment)
            } else {
                ScrollView {
                    LazyVStack(spacing: 11) {
                        ForEach(parables) { parable in
                            NavigationLink(value: parable) {
                                ParableRow(parable: parable)
                            }
                            .buttonStyle(.plain)
                        }
                    }
                    .padding(22)
                }
            }
        }
        .navigationTitle("Saved")
        .navigationDestination(for: ParableSummary.self) { parable in
            ParableDevelopmentView(parable: parable, narration: narration, saved: saved)
        }
    }
}
