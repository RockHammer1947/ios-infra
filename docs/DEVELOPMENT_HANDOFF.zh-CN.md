# 经典书籍 App 研发交接

更新日期：2026-12-11（北京时间）

代码基线：`main` / `3c9c7a9`

远程仓库：<https://github.com/RockHammer1947/ios-infra>

## 1. 先读结论

1. 这是同时包含 **iOS 和 Android** 的单仓库；道德经与庄子在两端都有独立 App 入口，不是只有 iOS。
2. 新电脑只需克隆 `ios-infra` 的 `main`。另外两个本地目录是同仓库的 Git worktree，不是另外两个必须下载的项目。
3. 代码已合并并推送；语音模型、部分原生库、生成书稿、音频、QA 资料和签名凭证不在 Git 中。克隆代码不等于完整接管语音生产或正式发布环境。
4. 最近主线是**道德经法语 iOS 先发**：保留现有英文，先完成法国法语；德语、西语、意语、巴西葡语和葡萄牙葡语暂不混入这次发布。Android 在 iPhone 体验验收后对齐。
5. 法语并非“只等 TTS 跑完”：当前文稿、音色/口音确认，完整 162 轨正式制作、高亮验收、R2 交付、TestFlight 和商店更新仍有工作。
6. 本文区分源码状态、历史渠道证据和当日验证。**本轮没有登录商店控制台重新核验线上状态，也没有重新生产语音或发布版本。**

## 2. 仓库、目录与工作树

| 目录 | 作用 | 新电脑是否需要另行克隆 |
| --- | --- | --- |
| `ios-infra` | 主工作目录，现在位于 `main`，包含三条开发线合并成果 | 只克隆这一仓库即可 |
| `ios-infra-changdao-multilingual` | 原道德经多语言工作树，分支 `codex/changdao-multilingual` | 不需要；其 `.local/` 制作资料需另行盘点 |
| `ios-infra-release-1.0.1` | 原道德经热修复工作树，分支 `codex/changdao-1.0.1-hotfix` | 不需要 |

后两个工作树不会自动跟随 main 更新。不要直接删除：先迁出未入 Git 的资源、确认无未提交变更，再按 Git worktree 流程清理。本次未删除任何工作树。

### 代码入口

| 产品 / 层 | iOS | Android / 共享内容 |
| --- | --- | --- |
| 道德经 Chang Dao | `apps/DaodejingReader`；UI 在 `Modules/ReaderFeature` | `android/app`，Gradle `:app` |
| 庄子 Zhuangzi | `apps/Zhuangzi`；UI 在 `Modules/ZhuangziExperience` | `android/apps/zhuangzi`，Gradle `:apps:zhuangzi` |
| 道德经书稿 | `Modules/DaodejingContent` 装配资源 | `SharedContent/`；两端引用同一份已入库稿件 |
| 庄子产品与书稿 | `Products/Zhuangzi/`、`Modules/ZhuangziExperience/Resources/` | Android 从这些位置按白名单生成 assets，不维护另一套正文 |
| 语音 / 资源下载 | `Modules/Audio`、`Modules/ModelDelivery` | `android/core/platform`、`android/core/modeldelivery` |
| 商业 / 产品契约 | `Modules/Purchases`、`Modules/ProductContracts`、`Modules/ClassicContentCore` | `android/core/purchases`、`android/core/contracts`、`android/core/content` |
| 语音生产与验收 | `scripts/narration/` | 离线制作工具，不是手机内置的 Qwen 服务 |
| 商店发布工具 | `scripts/store/`、`fastlane/` | `scripts/zhuangzi_android_release.py` 等 |

Swift 与 Kotlin 分别实现 UI 和平台服务；共享的是产品约定、内容及部分校验资料，不是跨平台共用一份 UI。中文庄子审阅稿不等于道德经商店版已开放中文。

## 3. 产品身份与商业约定

| 项目 | 道德经 | 庄子 |
| --- | --- | --- |
| 名称 | Tao Te Ching: Chang Dao | Zhuangzi: Taoist Stories |
| iOS bundle | `com.rockhammerlabs.daodejing` | `com.rockhammerlabs.zhuangzi` |
| App Store ID | `6801332005` | `6803124457` |
| iOS 一次性内购 | `com.rockhammerlabs.daodejing.fullaccess` | `com.rockhammerlabs.zhuangzi.fullaccess` |
| Android applicationId | `com.rockhammerlabs.changdao` | `com.rockhammerlabs.zhuangzi` |
| Play 商品 | `full_access` | `zhuangzi_full_access` |
| 当前试读契约 | iOS 多语言线：任选五个稳定章节 ID，各语言共用名额 | 任意三篇，各语言/正文/故事共用所选篇章名额 |
| 定价 | 目标美国价 $5.99；法语草稿规定在多语言公开发布后再改价；本轮未核验实时价格 | 现有规格和历史商店证据为美国价 $5.99 |
| 发行 | 全球，暂不含中国大陆 | 全球，暂不含中国大陆；Apple Family Sharing 关闭 |

注意：道德经旧 Android 清单仍记录“第 1–5 章免费”，不能直接宣称它已与 iOS 的“任选五章”一致。Android 对齐时要检查实际权益逻辑与迁移，不只改文案。一次解锁跨同一 App 的语言版本，但没有证据支持 Apple 与 Google 之间跨平台恢复，不作此承诺。

正式售价只展示商店返回的当地价格；不要用 StoreKit fixture、源码占位价或用户目标价证明生产商品已可购买。国家数量随平台口径不同，不把 174/175 与 177 机械统一。

## 4. 实现、验证和渠道状态

### 4.1 本轮主线验证（2026-12-11）

- 道德经、庄子均通过 generic iOS 无签名 Debug 编译。
- 275 项 Swift 单元测试通过：Audio 175、ReaderFeature 27、ZhuangziExperience 30、ProductContracts 14、ModelDelivery 7、DaodejingContent 10、Library 3、Purchases 9。
- Python 506 项：504 通过、2 跳过；Ruby 发布通道测试 8 项通过。产品 Schema、产品契约、共享内容、模型未内置检查和商店文案长度检查通过。
- 合并差异的 Gitleaks 扫描未发现泄漏。以上不是签名发行包、完整 UI 回归、真机或商店交易验收。
- 严格 SwiftLint 仍有 250 条诊断；不能写 CI 全绿。Android 本轮离线任务缺 AGP/Kotlin 缓存，在配置阶段停止，**未执行新主线 Android 测试**。
- macOS Audio 测试有仅 iOS 类型的编译限制。两款 App 当前按 iPhone 产品开发，不以 README 旧版的 My Mac 指引作验收入口。

详见 [合并记录](integration-2026-12-11.md)。本轮未再次运行旧真机测试。

### 4.2 最后可追溯的渠道记录，不是 12 月 11 日实时控制台状态

| 产品 / 平台 | 最后记录 | 接手后要核对 |
| --- | --- | --- |
| 道德经 iOS | 用户曾确认首发公开上架；法语工作记录仍以商店英文 `1.0.1 (6)` 为基线 | 当前公开版本、内购价格、地区；不要拿 main 的可编辑英文稿替换商店基线 |
| 道德经 Android | 有 Google Play 实际付费用户的历史反馈；仓库发布清单最后详细记录 `1.0.0 (3)` 正式送审 | Play 当前正式版本、可用市场、价格；旧清单不代表仍未上架 |
| 庄子 iOS | 2026-11-08：`1.0.0 (11)` 与首次内购已同单送审，最后读回等待审核，选择审核通过自动发布 | App Store Connect 当前结果及公开页；不能继续把历史等待审核写成当前事实，也不能假设已通过 |
| 庄子 Android | 2026-11-07 仓库记录 AAB5 送审；后续 11 月 8 日会话读回曾确认 `1.0.0 (5)` 已在生产生效并公开 | 重新读回 Play 生产轨道和公开安装；把确认结果补回仍停留在送审阶段的仓库记录 |

庄子 iOS 历史审核单：`bd19e93c-c636-4501-9c99-042b9548703c`。AAB5 历史 SHA-256 为 `ecc91be32369f8ab1571cc7acdcb143c83030a0359d3ab12a737050d6cc8f9f1`；iOS Build 11 本地导出 IPA 为 `5d44a458bcf44273f3311379d06079b64cd55f067cb67422c622f05a124f93e1`。本地导出的摘要不等于 Xcode 重新导出的上传字节摘要。

历史文档按时间而非文件名判断：同一文件常保留较早“未创建/未验收”段落；不要照抄旧 Todo 重复建 App、商品、审核单或上传同版构建。

## 5. 接手后优先做什么

### P0：先让新机器可重复开发，校准发布事实

- [ ] 确认 GitHub 访问，克隆 main；记录本机 Xcode/JDK/SDK 与源码 SHA，先用新开发分支工作。
- [ ] 接入模型、原生库和必要 QA 资料；先校验文件摘要，不用空目录或跳过校验让生成/编译“通过”。
- [ ] 完成两款 iOS App 编译和核心回归；补齐依赖后分别运行两个 Android 模块的单测和 Debug 构建。
- [ ] 只读核对四个产品/平台组合的商店版本、当前价格、地区及审核结果，保存时间和证据；不重复送审。
- [ ] 拆清两款 iOS 的独立版本配置。**本轮 `xcodebuild -showBuildSettings` 实读庄子是 `1.0.1 (11)`**：共享 `Settings+Base.swift` 的道德经 `1.0.1` 被继承，庄子只独立覆盖 build 11。它不是历史送审的 `1.0.0 (11)`，不得直接当同一产物重发。先确定各产品下一版，再显式配置、递增构建并核对最终 IPA。
- [ ] 分批处理严格 lint；核对 CI 使用的 Xcode/模拟器与本地差异。不要靠放宽发布门禁或禁用规则冒充通过。
- [ ] 保存独立安全备份：Apple 分发身份/API 凭证、两款 Android 上传身份、R2 最小权限凭证；核对所有者和用途，不把密钥写进交接材料。

### P1：道德经法语 iOS 发布闭环——当前产品主线

按顺序推进，完成一项再更新它的证据，不把候选音频计为正式交付。

| 顺序 | 工作 | 验收 / 退出条件 |
| --- | --- | --- |
| 1 | 固定法语文稿与音色 | 对同一书稿摘要完成语义、自然表达、选声和法国法语口音确认；Aiden 目前是候选，不因文件存在自动定稿 |
| 2 | 接回群晖与独立队列 | 读回现有任务、完成回执和运行时指纹，不重复入队；沿用最近明确授权的 24 GiB 保护，不沿用更早临时放宽设置 |
| 3 | 制作 81 章 × Text/Reflection = 162 轨 | 每轨绑定确切稿件、模型闭包、运行时、参数、WAV 摘要及生产回执；只重跑确认误读的段落 |
| 4 | 独立检查音频与高亮 | 本地盲 ASR 用于筛查，双识别器分歧不直接判误读；另验词序、时间轴、重复词与段落归属，实机人工检查高亮是否抢跑/漂移 |
| 5 | 压缩并核对交付时钟 | 沿用已验证打包流程；AAC 必须匹配生成 cues 的同一 WAV，拒绝同长错轨；原始 WAV 留群晖 |
| 6 | R2 Standard 正式交付 | 只发布验收通过的压缩音频/时间轴，保留不可变对象和完整清单；读回摘要、Range、缓存/TLS与存储类型，不能用上传成功替代下载验收 |
| 7 | iPhone QA 与 TestFlight | 先独立 QA bundle，不覆盖商店版；再使用同一个正式候选验收真实下载、离线续播、锁屏、音频中断、权限与交易 |
| 8 | 商店和官网 | 审核英/法 ASO、正式候选截图、隐私与支持页、下载日志实际用途；保留已有英文资料，避免宣传 Android 尚无的法语功能 |
| 9 | 版本发布与定价 | 确认候选已验收再送审；公开可下载后按批准的时机执行 $5.99 计划，核对实际商店价格、恢复老用户权益；本交接不执行改价或提交 |

最后完整法语报告记录：六条诊断轨、其余 156 条缺对应候选、零条正式生产验收回执；第 1/8/38 章已有多轮诊断。**这是 11 月的记录，不是本轮从未挂载的 NAS 重新统计的结果**。恢复后先对账再决定跑什么。

文档记录的法语候选稿摘要为 `33e561d7faf5705cafa2666f22c36697a2bec0e25599770b9c1e550ed3752f07`；接手要重算核对，不自动继承旧批准。ASR 约 80% 的可理解性标准不等于翻译定稿，更不等于逐词高亮合格。

法国读者邀请在历史工作中已发出；后续先核对回复，别重复发同一邀请。X 征集贴只有草稿证据，未证实已发布。外发、发布或付费评估需按当次授权执行；正式 TTS 继续用本地模型，不沿用短样本评估预算批量调用付费接口。

详细入口：[法语先发](changdao-french-first-release.md)、[多语言进度](changdao-multilingual-progress.md)、[审核与隐私交接](changdao-multilingual-review-handoff.md)、[语音许可证据](changdao-narration-licenses.md)。

### P2：iOS 法语稳定后，Android 对齐；庄子继续独立迭代

- [ ] Android 道德经接入批准的法语稿、预制包与 cues：下载同意、当前篇优先、续传、离线、存储清理、失败重试、高亮和英文不回退；先评估 Kotlin 现状，不假定 iOS 实现自动共享。
- [ ] 对齐两端试读与老用户迁移；覆盖任选五章/三篇、切换语言不重复扣名额、未用完试读时购买/恢复也可用。
- [ ] 庄子先补回当前商店状态；如需新版，按已有 33 篇/79 则中英稿基线做变更与真机验收，不重新生成全书。
- [ ] 庄子生僻词机械审计已覆盖 33 篇、456 个“篇章-高风险字符”候选；这是词表覆盖，不证明每个读音/解释和所有普通读者难点都审过。继续按 [审计](content/zhuangzi-glossary-audit.md) 做抽查及完整词组释义，不把 100% 写成人工准确率。
- [ ] 庄子阅读体验回归：高亮开关、气泡完整显示/点外关闭、原文/白话/解读切回保留位置、逐故事已读、正文与故事朗读切换停止旧请求。先核对代码与既有测试，避免重复实现。
- [ ] 统计决策另行落地：庄子产品规格当前是 `enabledByDefault=false`、`transport=disabled`；不能宣称已启用 app-scoped 产品分析。若继续执行原有分析方向，先定事件、同意、删除/关闭及隐私更新，不采集原始书稿或个人标识。
- [ ] 待 iOS/Android 各自验收后再扩其他语言；不在一轮混入多个语言、调价、引擎替换和全书重写。

## 6. 新电脑安装与最小验证

### iOS（需要 Mac）

本轮验证环境为 Xcode 27.2；Tuist 4.40.0、SwiftLint 0.55.1、SwiftFormat 0.54.0 在 `.mise.toml`。先安装 Xcode 及命令行工具、CMake、可用的 Ruby/Bundler。以下只初始化/测试，不发布：

```bash
git clone https://github.com/RockHammer1947/ios-infra.git
cd ios-infra
git switch -c codex/new-machine-setup
bash scripts/bootstrap.sh
python3 scripts/validate_shared_content.py
python3 scripts/validate_product_specs.py
open iOSInfra.xcworkspace
```

真机在 Xcode 登录开发者账号；本机配置正确 Team 后重新生成。不在 Git 提交 Team 私有凭证。模拟器选 `DaodejingReader` 或 `Zhuangzi` scheme，真机先确认 bundle，不能把 QA 误装为正式商店包。

```bash
export DEVELOPMENT_TEAM=YOUR_TEAM_ID
mise exec -- tuist generate --no-open
xcrun simctl list devices available
# 设置为新机器实际存在的模拟器 UUID，不照抄旧机器 UUID。
export SIMULATOR_ID=YOUR_SIMULATOR_UUID
xcodebuild test -workspace iOSInfra.xcworkspace -scheme Audio \
  -destination "platform=iOS Simulator,id=$SIMULATOR_ID"
```

其余核心 scheme：ReaderFeature、ZhuangziExperience、ProductContracts、ModelDelivery、DaodejingContent、Library、Purchases。Schema 校验需在独立 Python 环境安装 `jsonschema>=4.20,<5`。不要把本机已有虚拟环境路径写成新机器前提。

`bootstrap.sh` 使用 Bash，不用 `sh scripts/bootstrap.sh`。它会取得/构建 noespeak iOS 语音框架；若网络或 FetchContent 下载失败，保留具体日志排查，不能替换为另一份未经许可核对的官方二进制。普通 App 开发不需要先运行 Qwen。

### Android（Mac / 其他受支持开发环境）

当前项目配置 JDK 17、compile/target SDK 37；SDK、NDK、AVD 和 Gradle 缓存不在 Git。`android/local.properties` 是新机器自己的路径，不能复制旧用户名路径作为通用设置。

```bash
# 在仓库根目录，取得道德经使用的上游依赖。
bash scripts/fetch-android-sherpa-onnx.sh

# 先按下一节准备庄子专用 AAR，再执行两个模块。
cd android
./gradlew :app:testDebugUnitTest :apps:zhuangzi:testDebugUnitTest
./gradlew :app:assembleDebug :apps:zhuangzi:assembleDebug
```

Android Studio 打开 `android/`，分别运行 `app` 与 `apps.zhuangzi`。新机器首次不要使用 `--offline`，除非已确认完整缓存。Play 沙盒支付必须从对应测试轨道安装；ADB 安装不等于 Play 验收。

## 7. 不随 Git 迁移的资源清单

| 资源 | 已知位置 / 获取方法 | 接手要求 |
| --- | --- | --- |
| iOS 推理框架 | `Modules/Audio/Vendor/sherpa-onnx/`；`scripts/fetch-sherpa-onnx.sh` 和 `scripts/sherpa-onnx-espeak-free/build.sh` | 校验 noespeak 来源和许可；可复制经过核验的产物或按脚本重建 |
| 庄子 Android 专用库 | `android/local-maven/com/rockhammerlabs/native/sherpa-onnx-zhuangzi/1.13.4-noespeak1/` 下 AAR、build-report；POM 已入 Git | 本轮 AAR SHA-256 实读 `c3dd8c99b56aa0e9d3e8606a46116fc690408e024668f79236518a6738d70589`。安全迁移并核验，或按 `scripts/sherpa-onnx-espeak-free/android-build.py` 与 [原生审计](content/zhuangzi-native-license-audit-2026-11-07.md) 重建；重建变化要重新审计，不能把它换成道德经 AAR 凑编译 |
| 手机英文模型 | 运行时清单 `RemoteModels/melo-en-fp32-v1.json`；`https://models.rockhammerlabs.com/tts/melo-en/fp32-v1/` | 清单约 175,420,465 bytes，手机按正常交付流程下载；本轮未重新探测生产域可达性；模型不内置发行包 |
| 多语言稿件 / WAV / cues / QA | `/Volumes/local/agents/changdao-multilingual-20261105/` | 挂载群晖后按清单、摘要和回执读取；12 月 11 日本轮 `/Volumes/local` 未挂载，未对资产完整性作新结论 |
| 本机多语言 QA / 资源 stage | 旧多语言 worktree 的 `.local/`；主目录 `.local/` 有本轮测试结果 | 盘点后迁移必要资产，重建新路径下的 stage；旧 QA 证书/测试域不要关闭 TLS 校验来凑通 |
| Qwen / ASR 模型与 Python 运行时 | 原机器独立模型/运行时目录；按制作回执及群晖归档索引确认 | 固定模型闭包和参数。MLX 路线依赖 Apple 平台能力；换硬件/实现要先复核样本，不宣称同 seed 必然逐字节一致 |
| 发行 IPA/AAB、截图与符号 | `artifacts/`、`outputs/`、旧 worktree `.local/`，均多为忽略目录 | 保存版本号、摘要、来源和符号配套；不要覆盖历史候选或把普通 Gradle 输出当发行产物 |
| Apple / Google / R2 凭证 | 钥匙串、受限签名目录、外部凭证存储 | 只迁移有权使用的既有身份；不在聊天/Git/命令参数中暴露密码，不重新生成已发布 Android 的上传密钥代替迁移 |
| Codex Skills / 图谱 | 本机 `.agents/`、`.codebase-memory/` 等被忽略 | 需要时在新机器配置对应插件和技能，重新索引仓库；不影响普通编译，但不能假定原 Agent 工具已随代码迁移 |

原始 WAV 留群晖，正式压缩音频和高亮时间轴走 R2 Standard。R2 不是唯一的制作归档，也不能从压缩交付包推定有完整原始生产证据。NAS 不可达先恢复挂载，先查归档索引，不重新下载模型或创建空替代目录。

## 8. 真机与发布验收清单

- [ ] 干净首装只阅读不触发未经授权的下载；准备声音可拒绝/重试，尺寸与 Wi-Fi/流量选择准确。
- [ ] 未完成时点 Listen 有清楚进度；下载中退出/锁屏/重启仍能恢复；就绪只对仍有效的播放请求发声。
- [ ] 当前篇下载优先，不要求整种语言全部下载后才开始；全书后台下载与单篇播放都需验证实际产物。
- [ ] Text / Reflection / 故事 / 章节 / 语言切换不会竞态或误播；暂停、续播、耳机拔出、来电中断与锁屏行为可预期。
- [ ] 实际压缩交付音频在开头、中段、结尾和暂停后与高亮同步；重复句不串段，离线续播点与当前文本版本一致。
- [ ] 任选五章/三篇、跨语言名额、购买/取消/pending、离线权益、恢复及退款撤权各自验收；不把自动恢复当成新购买。
- [ ] 从旧商店版原位升级，保存书签、试读选择、阅读位置和已有全书权益；重装恢复另测，不清真实用户数据凑测试。
- [ ] 正式 Archive/AAB 核对身份、版本、签名、资源白名单、隐私和许可；无 ONNX/Qwen 权重、私钥、StoreKit fixture 或 QA 绕过。
- [ ] TestFlight/Play 渠道安装与设备实际构建号一致，测试商品/账户具备资格；真实付费确认需要独立授权。
- [ ] 选择已验收的同一构建送审；通过、发布、公开下载分开记录。主线 push 只触发普通 CI，不创建 `v*` 或 `*-beta` 标签来试探发布。

## 9. 责任边界与交付记录

工程接手可先做：依赖恢复、摘要核对、版本配置修正、编译/测试、ASR 疑点整理、候选音频与时间轴打包、商店资料草稿。不能凭这份文档自动创建新订单、改价、发邮件/社交贴、提升凭证权限或提交新版本。

发行方需参与：批准确切文稿/选声；安排法语读者反馈；账号登录/验证码、协议、密钥安全交接；必要的真实交易；在候选验收后确认最终发布和定价动作。已有历史发布授权和回执需保留，但更换构建/范围后应重新核对当次授权。

每轮交接追加：源码 SHA、平台/产品、实际产物与 hash、安装来源、测试环境、通过项、未通过项、远程状态读回时间及下一动作。不要只写“已完成”“已上传”。

### 建议下一位接手者的第一轮任务

先只做 **P0 新机器闭环 + 法语资产对账**：不生产新语音、不改商店、不重建全书。产出两款 App 的双端构建结果、私有资产缺口清单、四端商店实况和 162 轨逐项状态；据此确定真正需要制作/重跑的任务，然后再启动法语制作与验收。

## 10. 关键资料索引

- [本次合并与测试](integration-2026-12-11.md)
- [独立经典 App 架构](architecture/classic-independent-app-matrix.md)、[庄子 PRD](product/zhuangzi-v1-prd.md)
- [庄子当前候选/门禁](content/zhuangzi-release-gates.md)、[iOS 送审记录](content/zhuangzi-app-store-production-2026-11-07.md)、[Build 11 验收](content/zhuangzi-ios-ui-polish-2026-11-08.md)
- [庄子 Play 首发记录](content/zhuangzi-google-play-production-2026-11-07.md)、[Android 构建/签名约定](content/zhuangzi-android-release-contract.md)、[原生库/许可](content/zhuangzi-native-license-audit-2026-11-07.md)
- [道德经 Android 历史发布检查](android-play-release.md)、[法语 iOS 主线](changdao-french-first-release.md)
- [远程模型交付 PRD](remote-tts-model-delivery-prd.md)、[R2 模型发布手册](r2-model-release-runbook.md)

本文为 2026-12-11 交接快照。商业目标和旧发布记录不能替代新机器、当前产物或实时商店证据。
