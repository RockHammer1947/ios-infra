# 经典独立 App 矩阵架构方案

状态：Proposal / 已完成首轮问题修订，待产品与技术批准
版本：0.4
日期：2026-08-19
适用产品：Chang Dao、Zhuangzi，以及后续单作品经典 App

## 1. 架构决策

采用一个 monorepo、多个独立原生 App 的产品线架构：

> 共享基础设施 + 通用阅读内核 + 每部作品独立体验层 + 每个产品独立发布 Target

这不是一个聚合型“中华经典阅读器”。Chang Dao 与 Zhuangzi 分别拥有独立的：

- iOS Bundle ID、Android Application ID、商店记录和内购商品；
- 内容、品牌、首页、信息架构和核心用户旅程；
- 阅读组织方式、朗读脚本策略和作品专属功能；
- 商店素材、审核说明、版本节奏和产品指标。

以下能力可以共享：模型下载、离线 TTS、播放、支付、权益、书签、进度、基础排版、设置、异常与性能采集。

不采用“复制一个仓库再改书名”的方式。未来可以提供生成命令，但它只在当前 monorepo 中生成产品骨架，不复制 Core。

## 2. 目标与非目标

### 2.1 目标

- 两个 App 可以独立构建、测试、定价、发布和回滚。
- 底层修复一次即可被多个产品采用。
- 共享代码不限制每本经典设计自己的内容结构和交互。
- iOS 与 Android 使用同一份产品契约和内容数据。
- 重构过程中保留 Chang Dao 已有用户的书签、进度、免费额度和购买权益。
- 从工程流程上阻止“只换名称、正文、Icon 和主题色”的版本进入发布阶段。

### 2.2 非目标

- 不在一个 App 中聚合多部经典。
- 不通过混淆、远程开关或构建差异规避商店审核。
- 不把所有产品页面做成由 JSON 动态拼装的同一个模板。
- 不允许运行时下载可执行 Feature；远程只交付内容、模型和静态资源。
- 本文不授权立即重构；实施需在 PRD 审核后另行排期。

## 3. 当前架构问题

现有模块已经分离出 Audio、Purchases、Library 和 DesignSystem，但 Reader 仍直接知道《道德经》：

| 当前耦合 | 风险 |
|---|---|
| `ReaderFeature` 直接依赖 `DaodejingContent` | 无法在不复制 Reader 的情况下装配 Zhuangzi |
| `ReaderRoot` 直接创建仓库、商品与固定页面 | App Target 不是 composition root |
| `RootTabView` 固定 Today / Text / Bookmarks / Me | 不支持 Zhuangzi 的故事探索导航 |
| `Book.swift` 写死道经 1–37、德经 38–81 | 作品 taxonomy 泄漏到通用层 |
| 书签、进度、TTS 缓存以 `Int chapterNumber` 为身份 | 无法表达篇、故事、段落和跨作品数据 |
| 商品 ID、免费 5 章等规则分散在 Feature 中 | 增加产品时容易误用另一个 App 的权益 |
| Android 只有单一 `:app` 且 UI 固定为 Chang Dao | 无法形成独立产品装配边界 |
| iOS 内容 Target 使用宽泛资源匹配 | 有误打包其他语言或产品资源的风险 |

当前的 Tuist App 工厂可以保留，它适合作为多 App Target 的基础。

## 4. 目标目录

```text
Products/
├── ChangDao/
│   ├── product.json
│   ├── Content/
│   ├── Brand/
│   ├── Store/
│   └── Differentiation/
└── Zhuangzi/
    ├── product.json
    ├── Content/
    ├── Brand/
    ├── Store/
    └── Differentiation/

Modules/
├── ProductContracts/
├── ClassicContentCore/
├── ReaderEngine/
├── AppShell/
├── DesignPrimitives/
├── Audio/
├── ModelDelivery/
├── Purchases/
├── Library/
├── Observability/
├── CommonFeatures/
│   ├── Bookmarks/
│   ├── Settings/
│   └── Paywall/
└── ProductExperiences/
    ├── TaoExperience/
    └── ZhuangziExperience/

apps/
├── ChangDao/
└── Zhuangzi/

android/
├── core/
├── feature/common/
├── feature/tao/
├── feature/zhuangzi/
└── app/
    ├── changdao/
    └── zhuangzi/
```

目录是目标边界，不要求一次性重命名全部现有路径。迁移应按阶段完成。

## 5. 依赖规则

```mermaid
flowchart TD
    App["Independent App Target"] --> Assembly["Product Assembly"]
    Assembly --> Experience["Product Experience"]
    Assembly --> ProductAssets["Product Content / Brand / Store Config"]
    Experience --> Shell["AppShell + Common Features"]
    Experience --> Reader["ReaderEngine"]
    Experience --> Narration["Product Narration Strategy"]
    Shell --> Contracts["ProductContracts"]
    Reader --> Contracts
    Narration --> Audio["Audio + ModelDelivery"]
    Shell --> Library["Library"]
    Shell --> Purchases["Purchases"]
```

强制规则：

1. Core 不得 import `TaoExperience`、`ZhuangziExperience` 或具体产品资源。
2. ReaderEngine 不知道“道经、德经、81 章、内篇、外篇”等概念。
3. Audio 负责下载、合成、缓存、播放和中断；“读什么、按什么顺序读、由谁读”属于产品的 NarrationStrategy。
4. DesignPrimitives 只提供排版、间距、按钮、卡片和基础动效原语；产品 Theme 决定视觉语言。
5. ProductSpec 声明身份和配置，原生 Feature module 实现产品行为。不能仅用配置开关伪造独立体验。
6. App Target 只做装配、生命周期和平台声明，不承载业务逻辑。

## 6. 跨平台 ProductSpec

`Products/<Product>/product.json` 是仓库内产品静态配置的 desired-state contract。它不是 App Store Connect、Google Play Console、CDN 或本地化价格的权威来源；发布前必须将仓库期望值与外部系统返回值对账。选择 JSON 而不是运行时 YAML，便于 Swift、Kotlin 和现有 Python 校验工具直接使用。

示例：

```json
{
  "schemaVersion": 1,
  "productId": "zhuangzi",
  "identity": {
    "displayName": "Zhuangzi",
    "iosBundleId": "com.rockhammerlabs.zhuangzi",
    "androidApplicationId": "com.rockhammerlabs.zhuangzi"
  },
  "storeSpec": "Store/store.json",
  "work": {
    "workId": "zhuangzi",
    "defaultLocale": "en-US",
    "contentManifest": "Content/manifest.json"
  },
  "experience": {
    "primaryJourney": "fable-exploration",
    "featureIds": ["story-path", "parable-atlas", "voices-in-debate"]
  },
  "narration": {
    "strategyId": "dialogue-aware",
    "resourcePacks": [
      {
        "id": "base-narration",
        "manifest": "RemoteModels/melo-en-fp32-v1.json",
        "required": true,
        "maxInstalledBytes": 200000000
      },
      {
        "id": "story-voices",
        "manifest": "RemoteModels/zhuangzi-story-voices-v1.json",
        "required": false,
        "maxInstalledBytes": 50000000
      }
    ],
    "deliveryPolicy": {
      "initialDisclosureRequired": true,
      "activation": "after-user-consent",
      "wifiPolicy": "continue-in-background",
      "cellularPolicy": "prompt-on-first-listen-intent",
      "minimumFreeDiskHeadroomBytes": 500000000,
      "maxInstalledBytes": 250000000,
      "softSynthesisCacheBytes": 80000000,
      "maxSynthesisCacheBytes": 100000000
    }
  },
  "commerce": {
    "entitlementId": "zhuangzi-full-access",
    "iosProductId": "com.rockhammerlabs.zhuangzi.fullaccess",
    "androidProductId": "zhuangzi_full_access",
    "freeAccessGrantIds": [
      "zhuangzi.free.butterfly-dream",
      "zhuangzi.free.cook-ding",
      "zhuangzi.free.useless-tree",
      "zhuangzi.free.happy-fish",
      "zhuangzi.free.frog-in-the-well"
    ]
  }
}
```

构建期必须完成：

- JSON Schema 校验；
- Bundle/Application/Product ID 唯一性校验；
- Feature ID 能在 iOS、Android registry 中解析；
- 内容 manifest、品牌资源和商店资源存在性校验；
- narration pack 的 manifest release 为运行时 `modelRelease`；ProductSpec 不重复声明版本，避免两个字段漂移；
- 免费授权引用、区间边界和锁区泄漏校验；
- 生成两端可解码的规范化 fixture；
- Release 构建只白名单打包当前产品、当前语言所需资源。

未知 Feature ID、商品 ID 冲突或跨产品资源泄漏必须直接令构建失败。

## 7. 通用内容契约

```text
Work
└── Division
    └── ReadingUnit
        └── Section
            └── ContentBlock
```

Core 类型使用 `ReadingUnit` / `Section`；Zhuangzi 的产品文案和内容 schema 将它们分别显示为 `Chapter` / `Passage`，Chang Dao 可显示为 `Chapter` / `Section`。这些是显式 alias，不另建一套平行实体。

建议通用 Block 类型：

- `translation`
- `original`
- `insight`（编辑型 commentary）
- `dialogue`
- `quotation`
- `context`
- `glossary`
- `reflectionPrompt`
- `illustration`

Core 只认识这些结构，不认识具体作品名称。产品体验决定哪些 Block 可见、如何排版和如何组成朗读脚本。

### 7.1 发现实体与访问授权

`Parable` 是发现和导航实体，不是付费授权单位。一个寓言可以引用一个或多个 `AccessRange`；实际访问控制以 Section 或 Section 内连续 Block range 为最小授权原子。

```text
Parable
├── id
├── title / aliases / people / themes
└── ranges[] -> AccessRange

AccessRange
├── unitId
├── sectionId
├── startBlockId?          // inclusive；省略 start/end 表示整个 Section
└── endBlockId?            // inclusive；按 manifest block ordinal 排序

AccessGrant
├── id
├── productId
├── ranges[]
├── allowedBlockKinds[]
└── allowedModes[]       // Story / Full Text / Insight / Narration
```

规则：

- ProductSpec 只引用 `freeAccessGrantIds`，不得把 parable ID、chapter ID 当成授权 ID；
- 每个免费 AccessGrant 必须明确 Translation、Insight、Narration 等可访问范围；
- 从免费寓言进入完整篇章时可以显示篇名、位置和锁定提纲，但不得渲染、搜索、缓存或朗读相邻付费正文；
- validator 必须确认授权区间非空、引用存在、start/end 属于同一 Section、ordinal 顺序合法、只属于当前产品、没有越界或意外重叠，并与 PRD 要求的免费样本数量一致；
- 购买完整权益后由 entitlement 覆盖范围判断，不逐条改写 AccessGrant。

权限不能只由 UI 判断。`AccessContext` 必须包含 `productId`、当前 entitlement 和已激活 grant IDs，并作为列出带授权状态的阅读单元、读取正文、全文搜索、编译朗读计划和写入合成缓存的必传参数；缺失、跨产品或状态未知时默认拒绝。Parable 的 title、alias、theme、人物和锁定提纲可被发现和搜索，但未授权正文不得进入全文索引、snippet、NarrationPlan 或 cache key。

目录 API 只能返回经过授权裁剪的 `AuthorizedReadingUnitSummary`。它可以包含稳定 ID、ordinal、标题、分部、预计时长、锁定提纲和当前 access state，但不得包含 `Section`、`ContentBlock`、正文 snippet、朗读文本或可直接写入合成缓存的 payload。完整内容只能通过带 `AccessContext` 的 `unit(id:access:)` 取得；contract test 必须证明目录 API 不能成为锁区正文旁路。

### 7.2 稳定 ID

所有永久身份改用带命名空间的字符串：

```text
tao.unit.001
tao.unit.081
zhuangzi.chapter.01
zhuangzi.parable.butterfly-dream
zhuangzi.chapter.02.section.cook-ding.01
zhuangzi.chapter.02.section.cook-ding.01.block.translation
```

规则：

- ID 不包含本地化标题；
- 显示顺序单独存于 `ordinal`，调整顺序不改变 ID；
- 书签、进度、免费授权、分析事件和 TTS 缓存均使用稳定 ID；
- 内容发布后禁止复用已经删除的 ID；
- 所有持久化 Key 必须包含 `productId`，避免多个产品概念混淆。

### 7.3 ReadingPosition

阅读、Story / Full Text / Insight 切换和朗读使用同一个语义位置模型：

```text
ReadingPosition
├── productId
├── unitId
├── sectionId
├── blockId?                 // 当前呈现块
├── semanticAnchorId         // 跨模式共同锚点
├── tokenOrCharacterOffset?  // 同一锚点内的回退偏移
├── quoteHash?               // 内容升级后的二级恢复线索
└── contentRevision
```

产品内容必须为实际存在的 Translation、Original、Insight 和 Narration segment 建立 `semanticAnchorId` 映射；未发行 Original 时不生成空映射。内容更新后的恢复顺序是：同 anchor → 同 section 内 quote hash → 最近合法 section 起点；不能仅依赖滚动像素或字符下标。

`ReadingPosition` 表示当前恢复点，`ReadingProgress` 另行保存每个 Unit 的累计历史：

```text
ReadingProgress
├── productId + unitId
├── lastPosition
├── highestFraction
├── completedSectionIds[]
├── readCount
├── listenSeconds
└── contentRevision
```

内容 revision 改变时完成历史按稳定 Section ID 保留，fraction 重新按当前可见 Section 计算；不能用一个全局 ReadingPosition 覆盖每章最高进度与 readCount。

### 7.4 核心接口

```swift
protocol ClassicContentRepository: Sendable {
    var work: WorkDescriptor { get }
    func divisions() -> [Division]
    func unitSummaries(
        in divisionID: DivisionID?,
        access: AccessContext
    ) -> [AuthorizedReadingUnitSummary]
    func unit(id: UnitID, access: AccessContext) -> AuthorizedReadingUnit?
    func search(_ query: SearchQuery, access: AccessContext) -> [ContentSearchResult]
}

protocol NarrationStrategy: Sendable {
    func compile(
        unit: ReadingUnit,
        from position: ReadingPosition,
        mode: ReadingModeID,
        access: AccessContext
    ) throws -> AuthorizedNarrationPlan
}

protocol ProductExperience {
    var spec: ProductSpec { get }
    var navigation: NavigationGraph { get }
    var home: any HomeExperience { get }
    var reader: any ReadingExperience { get }
    var narration: any NarrationStrategy { get }
    var theme: any ProductThemeProvider { get }
    var features: [any ProductFeature] { get }
}
```

Kotlin 保持同样语义，初期使用手工 composition root，不引入重型 DI 框架。

## 8. 共享与独立边界

| 领域 | 共享 Core | 产品独立层 |
|---|---|---|
| 内容 | 解析、校验、搜索接口、稳定 ID | taxonomy、译文、解读、关系数据 |
| 阅读 | 滚动、定位、进度、高亮、基础 Block renderer | 阅读模式、页面结构、作品专属 renderer |
| 音频 | 模型交付、TTS、队列、缓存、播放、中断 | 朗读脚本、角色映射、停顿与转场策略 |
| 商业 | StoreKit / Play Billing、恢复、状态机 | 商品 ID、免费样本、Paywall 文案与布局 |
| Library | 本地数据库、书签与进度 API | Saved 页组织方式、作品关系入口 |
| 设计 | Token 与基础控件 | 品牌、字体组合、插画、动效、页面 composition |
| 分析 | SDK adapter、隐私过滤、公共属性 | 产品事件、漏斗和作品维度 |

## 9. App 装配

iOS：

```swift
ClassicApp(assembly: ChangDaoAssembly())
ClassicApp(assembly: ZhuangziAssembly())
```

Android：

```text
:app:changdao  -> ChangDaoAssembly
:app:zhuangzi  -> ZhuangziAssembly
```

Android 不使用只替换资源的 product flavor 来发布两个产品。独立 app module 能让 Manifest、依赖、资源、包名、测试和发布任务有清楚边界。

## 10. 数据迁移与兼容

### 10.1 Chang Dao 内容 ID

重构不得创建新的 Chang Dao 商店身份。Phase 0 先生成不可变 `ProductionIdentity` fixture，固定当前 iOS Bundle ID/App Store numeric ID/data container/Keychain access groups、Android Application ID/Play package/data store names，以及两端商品 ID。后续 App Target 必须逐项匹配该 fixture，确保升级包仍能访问原用户数据和权益。

提供固定映射：

```text
1  -> tao.unit.001
...
81 -> tao.unit.081
```

映射一经发布不得修改。

### 10.2 书签、进度和免费额度

双读双写只能用于兼容窗口，不能代替数据库 schema migration。

iOS：

- 使用 SwiftData `VersionedSchema` 和 `SchemaMigrationPlan`；过渡字段先设为 optional；
- 按固定映射做确定性 backfill，再切换新字段为主读；迁移必须幂等；
- 用正式版磁盘 store 的脱敏 fixture 验证逐版本升级、重复启动和 forward-recovery 路径；
- 打开或迁移生产 store 失败时保留原文件，记录不含用户内容的错误并显示可恢复状态；不得静默退回内存数据库，让用户误以为书签消失；
- 至少一个正式版本验证完成后，才能在后续 schema 中移除旧字段。

Android：

- DataStore 的 `Int chapterNumber` 到稳定字符串 ID 使用独立、带版本号的幂等迁移；
- 迁移前后 fixture 验证书签、ReadingPosition、免费额度与设置；
- 任一条无法映射时保留旧值并上报错误类型，不能清空整个 store。

现有 `trial.unlockedChapters: [Int]` 逐项映射为 `tao.unit.NNN` 的 `TrialLedger.unlockedUnitIds`；limit 固定保留为 5，remaining 由 `max(0, 5 - unlockedUnitIds.count)` 计算。未知 chapter number 保存在 quarantine 字段并触发非内容型诊断，不得因此多送免费额度或锁回已解锁章节。Android 对应旧 trial/进度字段采用同一映射 fixture。

现有每章 `highestFraction`、`readCount` 和完成状态迁移到 `ReadingProgress`，最近一次阅读点迁移到 `ReadingPosition`；两类数据不得互相覆盖。

SwiftData schema 升级后不假设旧二进制可直接打开新 store。“回滚”定义为：迁移前保留可恢复副本、兼容窗口内双读，以及发布故障时用 forward-fix 恢复；禁止通过安装旧 binary 对已经迁移的生产 store 做破坏性降级。

### 10.3 购买权益

- 已上线的 StoreKit 商品 ID 永不重命名；
- 新 ProductSpec 只接管配置来源，不改变 Chang Dao entitlement 语义；
- 必须用生产格式 fixture 验证购买恢复和离线 entitlement。

### 10.4 TTS 缓存

缓存可以按 segment 或整份 plan 保存，但身份必须覆盖内容、模型、引擎、角色映射和编排：

```text
productId / workId / unitId / sectionId / mode / speed /
contentRevision / modelRelease / engineVersion /
narrationPlanHash / voiceMapHash / segmentId?
```

`narrationPlanHash` 由 ordered segments、规范化文本 hash、speaker ID、pause、mode 和 semantic-anchor mapping 计算；`voiceMapHash` 由 speaker → voice/model-role 映射计算。上述任一项变化都必须命中新 Key，不能复用旧音频。

旧缓存是可再生数据，可以安全失效；不做高风险的音频文件迁移。

## 11. 资源与远程模型

- App 包只携带签名 manifest、许可证和运行库，不携带 TTS 模型 payload。
- 两个 App 可以引用 R2 上同一份不可变模型对象，但各自保存下载状态。
- manifest 必须包含版本、大小、哈希、分片信息和最低引擎版本。
- 内容与模型使用不可变 URL；发布新版本时生成新路径，不原地覆盖。
- Release Gate 解包 IPA/AAB，确认没有模型 payload、其他产品内容或未启用语言。
- iOS/Android 都必须支持断点续传、校验失败重试、磁盘不足和杀进程恢复。

每个独立 App 都有自己的 sandbox，无法复用另一个 App 已下载的本地模型。当前一份模型的实测 installed size 为 `175,420,465` bytes；若不优化，2 个 App 约占 351 MB，10 个 App 约占 1.75 GB，还不含合成缓存。因此每个 ProductSpec 必须声明并由真机验证：

- 必需 narration resources installed size：Zhuangzi V1 目标不超过 250 MB；
- synthesized audio cache：软上限 80 MB、硬上限 100 MB，按 LRU 清理且不删除正在播放内容；
- 可选角色包按需下载，不得让未使用多角色朗读的用户承担全部空间；
- Settings 提供 `Remove Narration Resources`，清理后文本和购买权益不受影响；
- 矩阵官网和 App 内存储说明必须披露“每个 App 独立占用空间”，不能暗示跨 App 共享。

首次启动需要附加声音资源时，无论 Wi-Fi 或蜂窝网络，都先披露总大小和用途并取得用户明确确认；不能在确认前静默下载。确认后，Wi-Fi 可后台续传；蜂窝网络按 ProductSpec 再次提示或等待 Wi-Fi。consent 至少按 `productId + resourcePackId + modelRelease + installedSize` 隔离，Not Now/deferred 必须持久化；新 pack、新 release 或大小变化不能复用旧 consent。撤销 consent 会暂停在途传输，删除已安装资源必须是另一个明确操作。具体阈值和蜂窝行为是产品配置，不得隐藏大额下载。

### 11.1 Pending narration 生命周期

pending narration 只能来自一次明确的用户 Listen intent，并绑定 `productId + unitId + sectionId + mode + resourcePack + requestId`。规则：

- TTL 为 30 分钟；Stop、切换 mode/style、进入其他内容、权益失效、用户拒绝资源准备、force-stop、设备重启或 TTL 到期立即取消；
- 未开始播放前移除 Android task 也取消；系统回收进程时，仅在仍有用户可见的 preparation notification/media session 时允许恢复；
- 页面返回只恢复文本位置，不恢复已经取消或过期的播放请求；
- Ready 发生很久以后不得突然出声。无法合法后台启动时转为 `Ready, tap to listen` 通知/状态，由用户再次确认；
- 下载、合成和播放器使用同一 request generation，旧 generation 的 callback 不能启动音频。

### 11.2 iOS 后台边界

iOS 使用 background `URLSession` 完成已获同意的资源续传，并持久化 request。只有 App 在前台，或已经存在用户发起且仍活跃的 background audio session 时，Ready 才自动开始。用户确认准备资源后可选择 `Notify me when ready`，此时才请求通知权限。若 App 在首响前已被系统挂起/终止，完成回调更新 Ready；通知获批时发送可操作通知，未决定或被拒绝时只在下次前台显示 `Ready, tap to listen`。通知缺失不算下载/音频失败。不得承诺系统任意挂起状态下主动开声。

### 11.3 Android 后台播放前置能力

上述“后台播放、有效 pending 条件内锁屏准备完成后开始、系统媒体控件”是目标共享能力，不是当前 Android 实现已经具备的能力。现有实现会在应用进入后台时关闭 foreground playback，并取消 pending/loading 请求。

在 Zhuangzi Android 开发前，Shared Audio 必须先补齐并通过 Chang Dao 回归：

- AndroidX Media3 `MediaSession` 与 foreground playback service；
- 播放通知、锁屏/蓝牙/耳机媒体控制和 metadata；
- pending narration intent 的持久化，以及资源 Ready 后恢复；
- task removal、进程回收和重启策略；
- audio focus、duck/pause、route change 与 noisy intent；
- Android 13+ 通知权限被拒绝时，不承诺通知栏/锁屏控制或首响前的后台继续；保持文本可用并提示用户回到 App 开始，不能把降级状态标记为完整后台验收通过。

## 12. 商店增长契约

`Products/<Product>/Store/store.json` 是 Phase 1 审核通过后才创建的商店 desired state；当前 proposal 不假设该文件已经存在。schema 至少包含：

- 两端 app ID/package、primary locale、隐私/支持/营销 URL；
- App 名称、subtitle/short description、description、类别、metadata version 和本地化版本；
- 5–15 个搜索意图 cluster 及对应 landing-page 叙事，不做无关关键词堆砌；
- Apple keyword field、Custom Product Pages 与素材集合；validator 按 UTF-8 byte 计算 100-byte 上限；
- Google Play keyword-targeted Custom Store Listings 与素材集合；
- universal/app links、可选 campaign ID、截图/预览视频 asset ID 和 assets version；自然搜索 cluster 不强制 campaign ID；
- iOS `non-consumable` 与 Android one-time non-consumable 商品 ID、US base price `2.99` 候选值，以及各平台自己的目标状态枚举；
- `CHN` 排除集分别作用于 Apple App availability、Apple IAP availability、Google app countries 和 Google one-time product availability；
- manual/automatic release、Apple phased release、Google rollout percentage、pause/rollback policy 和 submission state。

商店返回的商品状态、销售地区和本地化价格始终权威。发布流水线在 API 可用时对账 App Store Connect / Google Play 的商品 ID、类型、平台原生状态、四类 territories、metadata 和 deep links；无法自动读取的字段使用带时间戳的导出或人工签字 snapshot。缺失商品、商品类型错误、任一可售范围包含中国大陆、deep link 失效或素材版本不一致时阻止发布。

增长漏斗统一为：store impression → product page → install → first story → paywall → purchase。商店侧 impression/product-page/install 使用平台报表；App 内阶段只有在批准 app-scoped pseudonymous product analytics 后才能计算。

## 13. 测试与 CI

### 13.1 PR / 每次提交（受影响矩阵）

- ProductSpec schema 与跨平台 contract test；
- 内容 ID 唯一性、引用完整性和版本 hash；
- ProductContracts、共享 Core、共享模块公共 API 或共享资源规则变更时，所有产品均视为受影响：PR 必须编译全部独立 iOS/Android 产品 App Targets，并运行受影响单测，不能推迟到 Nightly 才发现产品装配破坏；仅产品私有目录或产品专属 Feature 变化时，才只构建对应产品；
- lint、静态 package/resource 白名单和模型 payload 检查；
- 持久化迁移 fixture；
- 商品 ID、Bundle ID 和 Application ID 冲突检查；
- AccessGrant 边界、锁区正文不可全文搜索/不可朗读和批准数量的免费样本校验；
- ReadingPosition 跨模式、内容 revision 和回退恢复测试；
- NarrationPlan / voice map / model release 变化后的缓存失效测试；
- model、可选 voice pack 和 synthesis cache 的空间预算检查；
- StoreSpec schema、素材和 deep-link fixture 的离线校验；PR CI 不访问可变商店状态。

### 13.2 Nightly 全矩阵

- 所有独立 iOS/Android App 构建、单测与模拟器 E2E；
- 每个产品的内容、迁移和 package 解包检查；
- Core 兼容与跨平台 contract fixture。

### 13.3 Release Gate

- 指定真机的产品体验 E2E、后台音频、支付沙盒与性能门禁；
- App Store Connect / Google Play live reconciliation；
- 无 API 字段的带时间戳人工 snapshot、差异化签字和审核证据包。

### 13.4 产品体验 E2E

```text
Chang Dao:
Launch -> Continue Chapter -> Reflection -> Listen -> Bookmark

Zhuangzi:
Launch -> Parable Atlas -> Story Path -> Dialogue Narration -> Character Context
```

### 13.5 差异化发布门禁

这是内部质量控制，不是商店官方评分。

每个新 App 必须满足：

1. 一个作品专属的主用户旅程；
2. 至少两个用户可见、在其他作品中不自然成立的独占 Feature；
3. 独立信息架构或阅读交互；
4. 独立品牌、商店素材和审核说明；
5. `Differentiation/separation-rationale.md`、真实截图和审核演示路径；
6. Core 中没有该作品标题、章数和商品 ID 硬编码。

如果移除书名和正文后，两个 App 的首页、导航、主要截图和核心任务仍基本相同，Release Gate 必须阻止发布。

## 14. 迁移阶段

### Phase 0：冻结基线

- 保存 Chang Dao 当前 UI snapshot、内容 hash、购买和迁移 fixture；
- 保存 iOS 正式版 SwiftData store 与 Android DataStore 的脱敏升级 fixture；
- 固定 ProductionIdentity fixture（商店记录、Bundle/Application ID、数据容器、Keychain group、商品 ID）；
- 修复或显式登记现有 lint / flaky test 债务；
- 建立当前正式版行为验收清单。

### Phase 1：契约层

- 新增 ProductContracts、ProductSpec / StoreSpec schema、AccessRange、AccessGrant、AccessContext、ReadingPosition/Progress 和校验工具；
- 现有 App UI 与行为不变。

### Phase 2：稳定 ID

- 引入 Work / Division / Unit / Section / ContentBlock 模型；
- 增加 LegacyTaoContentAdapter；
- 实施 SwiftData VersionedSchema/MigrationPlan 与 Android DataStore 版本迁移；
- 完成 Library、Trial、Navigation、Analytics、ReadingPosition 和 TTS Key 迁移测试；
- 删除生产 store 打开失败时静默回退内存的路径。

### Phase 3：拆分 ReaderFeature

- 提取 AppShell、ReaderEngine 和 CommonFeatures；
- 将 Tao 目录、首页和朗读策略移入 TaoExperience；
- 用新架构重新装配 Chang Dao，要求无用户可见回归。

### Phase 4：共享音频前置能力

- 完成 Android Media3 / MediaSession foreground service 与系统媒体控件；
- 落实 narration storage budget、voice pack、cache LRU 和资源移除；
- 两端按各自平台边界通过后台准备、pending TTL/取消、锁屏恢复、进程恢复和音频中断真机测试。

### Phase 5：Zhuangzi 产品层

- 新增 ZhuangziContent 与 ZhuangziExperience；
- 实现经批准的作品专属体验；
- 建立独立 iOS/Android App Target 和发布配置。

### Phase 6：矩阵 CI

- 两端 App 构建矩阵；
- ProductSpec / StoreSpec、免费授权、资源白名单、迁移、商店对账和差异化 Gate；
- 每个产品独立商店素材流水线。

### Phase 7：生成器

最后再提供：

```bash
npx create-rockhammer-classic <product-id>
```

它只生成 ProductSpec、内容目录、品牌目录、产品 Feature 空壳、iOS/Android App Target、测试和商店 metadata，不复制 Core，也不直接生成可上架的换皮 App。

## 15. 架构完成标准

- Chang Dao 的进度、书签、免费额度和购买恢复无回归；
- Chang Dao 与 Zhuangzi 可独立构建、测试和发布；
- 两端读取同一 ProductSpec 和内容契约；
- 所有永久数据使用 `productId + stable string ID`；
- 免费访问严格由 Section/BlockRange AccessGrant 控制，无相邻付费内容泄漏；
- ReadingPosition 在阅读模式、朗读和内容升级后可确定性恢复；
- ReadingProgress 保留每个 Unit 的最高进度、完成历史与 readCount；
- ReaderEngine、Audio、Library 和 Purchases 不含作品硬编码；
- Release 包只包含当前产品、当前语言所需资源；
- iOS/Android 生产数据迁移失败不会静默退回空内存 store；
- Android 后台/锁屏播放、pending narration 恢复和系统媒体控件通过真机验收；iOS 在系统不允许后台首响时按 Ready notification 路径降级；
- TTS 模型与缓存满足每个 App 的存储预算，并可由用户清理；
- 仓库 StoreSpec 与两个外部商店状态完成对账；
- Zhuangzi 至少有一个独立主旅程和两个作品专属 Feature；
- CI 的迁移、包体、体验和差异化门禁全部通过。

## 16. 本轮结论

本轮只确认目标架构和迁移顺序，不创建 Zhuangzi Target、不移动现有模块、不修改持久化格式。实施必须在《庄子》PRD和本方案共同通过评审后开始。

## 17. 政策参考

- [Apple App Review Guidelines 4.2–4.3](https://developer.apple.com/app-store/review/guidelines/#spam)
- [Google Play Repetitive Content and Minimum Functionality](https://support.google.com/googleplay/android-developer/answer/9899034)

内部差异化 Gate 只用于降低产品风险，不能替代商店审核，也不保证审核结果。
