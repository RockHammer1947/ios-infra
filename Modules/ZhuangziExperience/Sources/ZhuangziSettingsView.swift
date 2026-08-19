import SwiftUI

enum ZhuangziReadingTextSize: String, CaseIterable, Identifiable {
    case standard = "标准"
    case large = "较大"
    case extraLarge = "特大"

    var id: String { rawValue }

    var pointSize: CGFloat {
        switch self {
        case .standard: 19
        case .large: 22
        case .extraLarge: 26
        }
    }
}

struct ZhuangziSettingsView: View {
    @Bindable var saved: ZhuangziSavedStore
    @AppStorage("zhuangzi.review.textSize") private var textSize = ZhuangziReadingTextSize.standard.rawValue
    @AppStorage("zhuangzi.productAnalyticsEnabled") private var analyticsEnabled = true
    @State private var showClearConfirmation = false

    var body: some View {
        Form {
            Section("中文母稿审阅版") {
                LabeledContent("内容", value: "完整 33 篇")
                    .accessibilityIdentifier("zhuangzi.review.contentStatus")
                LabeledContent("语言", value: "简体中文")
                    .accessibilityIdentifier("zhuangzi.review.languageStatus")
                LabeledContent("版本", value: "内部审阅稿 1")
                Text("本 TestFlight 用于审阅公版古文、篇章导读和中文解读。正式英文版会在中文母稿通过后按欧美读者的语境重新写作。")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }

            Section("阅读") {
                Picker("正文字号", selection: $textSize) {
                    ForEach(ZhuangziReadingTextSize.allCases) { size in
                        Text(size.rawValue).tag(size.rawValue)
                    }
                }
                Button("清除全部书签", role: .destructive) {
                    showClearConfirmation = true
                }
                .disabled(saved.savedIDs.isEmpty)
            }

            Section("朗读") {
                LabeledContent("中文朗读", value: "尚未接入")
                    .accessibilityIdentifier("zhuangzi.review.narrationStatus")
                Text("为避免误下载英文声音模型，中文母稿审阅版暂时关闭朗读。中文内容定稿后再接入对应的离线声音资源。")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }

            Section("隐私") {
                Toggle("匿名产品分析", isOn: $analyticsEnabled)
                Text("不收集原文、书签内容、精确位置或账号标识。")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }

            Section("内容来源") {
                Link(
                    "维基文库 · 公版《庄子》",
                    destination: URL(string: "https://zh.wikisource.org/wiki/莊子") ?? URL.temporaryDirectory
                )
                Text("古文原作属于公有领域。导读与解读由项目独立编写，不复制现代中文译本。")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }

            Section("关于") {
                Link(
                    "联系支持",
                    destination: URL(string: "https://rockhammerlabs.com/") ?? URL.temporaryDirectory
                )
            }
        }
        .scrollContentBackground(.hidden)
        .background(ZhuangziTheme.background)
        .navigationTitle("设置")
        .confirmationDialog("清除全部书签？", isPresented: $showClearConfirmation) {
            Button("清除", role: .destructive, action: saved.removeAll)
            Button("取消", role: .cancel) {}
        }
    }
}
