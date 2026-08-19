# 《庄子》独立 App PRD

状态：v0.4 / 核心产品决策已确认，仍不进入开发
首发语言：英文
首发平台：iOS、Android
发行地区：全球，暂不含中国大陆
工作名称：Zhuangzi
商业模式：免费下载 + 一次性完整解锁，无订阅、无广告、无登录

## 0. 产品决策记录

| 决策 | 推荐方案 | 备选 | 状态 |
|---|---|---|---|
| 商店名称 | `Zhuangzi: Taoist Stories` | `Zhuangzi: Stories of Freedom` | 已确认 |
| Subtitle | `Read & Listen to Chuang Tzu` | 后续 ASO 调研后定稿 | 待确认 |
| 首发内容 | 完整 33 篇，不发布残缺版 | 先发 7 篇内篇 | 已确认 |
| 内容制作 | 先完成中文内容母稿并由产品负责人审阅；通过后按欧美读者的语境、语感和阅读习惯重写英文成稿，不做逐句直译 | 直接翻译中文母稿 | 已确认 |
| 首发语言 | UI、English Edition、Insight 与 Narration 只发行英文；中文母稿仅用于内部编辑审核，其他语言继续 Hold | 同步制作多语言版本 | 已确认 |
| 英文 App 内古文原文 | 把古文 Original Text 作为默认收起的参考层，仅用户主动打开 | 首版完全不提供古文原文 | 待确认 |
| 免费范围 | 5 个精选寓言，而非前 5 篇 | 前 3 篇 | 已确认 |
| 美国价格 | 一次性 $2.99 | $3.99 / $4.99 | 已确认 |
| 多角色朗读 | 列为核心体验，但先通过声音模型 feasibility gate | 首版只做单旁白 | 已确认；实现仍受 gate 约束 |
| 声音资源策略 | 首次在 Wi-Fi/蜂窝都先披露用途、大小和设备占用并取得确认；确认后才允许后台断点续传，蜂窝需单独明确授权 | 仅在首次播放时提示并下载 | 已确认 |
| 产品分析 | 开启最小化的 app-scoped pseudonymous analytics；事件与隐私契约先固定，供应商与数据处理方案另审 | 不接入，仅保留商店及单独评审的崩溃数据 | 已确认 |
| Apple Family Sharing | V1 关闭，避免与 Android/跨平台预期混淆 | 开启并补充家庭成员验收 | 已确认 |

当前只剩 Subtitle 与“英文 App 内是否展示可展开的古文 Original Text”两个产品选择待确认。中文母稿不会进入发行包，不受后一个选择影响。任何已确认决策若改用备选方案，必须先提升 PRD 版本并重新生成对应验收、StoreSpec 和审核说明。在本 PRD 整体审核通过、内容样章和技术 gate 达标前，不创建 Store 商品，不制作英文正式成稿，不开始 Zhuangzi Feature 开发。

## 1. 产品定位

一句话定位：

> An audio-first, story-centered English edition of Zhuangzi that makes its parables, debates, and transformations easy to explore, read, and hear.

它不是 Chang Dao 换一本书后的复制版，而是围绕《庄子》的故事、寓言、人物对话和视角转换设计的独立产品。

### 1.1 用户价值

- 不必先理解 33 篇结构，就能从著名寓言进入；
- 可以按完整篇章阅读，也可以按故事、人物或主题探索；
- 长篇内容被拆成自然 passage，阅读和收听都能随时继续；
- 对话段落可以区分旁白与主要人物，而不是全程同一语气；
- 内容、进度、书签和准备完成后的朗读均可离线使用。

### 1.2 商业目标

- 覆盖 `Zhuangzi`、`Chuang Tzu`、`Taoist stories`、`Chinese philosophy` 等独立长尾需求；
- 验证“共享 Core + 独立 Product Experience”的产品线模式；
- 用真实产品差异满足 App Store 与 Google Play 对独立 App 的要求；
- 建立下一部经典可以复用的内容生产、构建和审核证据流程。

### 1.3 成功不是

- 下载量来自误导性关键词；
- 多个 App 只换名称、图标和正文；
- 为了差异化堆放用户不需要的功能；
- 把一本书简单包装成 PDF 或纯文本页面。

## 2. 目标用户与 JTBD

### 2.1 初次接触东方哲学的英语读者

当原作显得晦涩时，我希望从清楚的英文故事、背景和简短 Insight 进入《庄子》，不需要先阅读学术著作。

### 2.2 通勤与睡前听众

当我无法持续看屏幕时，我希望像听故事一样收听《庄子》，并能分辨旁白、庄子、惠子等主要角色。

### 2.3 已读过部分名篇的读者

当我想重新找到 Butterfly Dream、Cook Ding 或 Happy Fish 时，我希望按寓言名、人物和主题定位，不必记住它属于哪一篇。

### 2.4 哲学与人文学科学生

当我研究某个概念或人物时，我希望从一个寓言回到完整上下文，并继续探索相关故事。

### 2.5 非目标用户

- 需要校勘记、异文系统和完整学术注释的专业研究者；
- 以中文 UI 或中文朗读为主要需求的用户；
- 寻找占卜、算命或生成式哲学回答的用户；
- 希望在一个 App 中阅读大量经典的用户。

## 3. 产品原则

1. **Story first**：先让用户进入故事，再解释结构与概念。
2. **Context preserved**：寓言入口必须能回到完整篇章上下文。
3. **Audio is a first-class mode**：朗读不是页面上的附加按钮。
4. **Editorially authored**：中文母稿、英文重写、Insight、关系和朗读脚本都经过编辑，不用运行时 AI 生成。
5. **Private by default**：不登录，不上传正文、书签内容或可识别个人身份的信息。
6. **Offline after preparation**：完成资源准备后，核心阅读和朗读不依赖网络。
7. **Work-specific experience**：无法合理用于其他经典的功能，才算作品专属体验。

## 4. 内容范围

### 4.1 完整作品

首发包含完整 33 篇：

- Inner Chapters：7 篇；
- Outer Chapters：15 篇；
- Miscellaneous Chapters：11 篇。

内容层级：

```text
Work
└── Division
    └── Chapter
        └── Passage
            ├── English Edition
            ├── Original Text (optional presentation)
            ├── Insight
            ├── Characters
            ├── Themes
            └── Narration Script
```

每篇至少包含：

- 英文篇名、简介与完整英文重写版；
- 按故事、对话或论述自然拆分的 passages；
- 与具体 passage 对应的 Insight；
- 适合朗读的编辑版脚本；
- 人物、主题和寓言关系；
- 来源、版本、编辑者和授权记录。

### 4.2 中文母稿与英文重写流程

内容按以下顺序制作：

1. 先固定所据古文版本，再完成现代中文释义、故事背景、人物关系、Insight、speaker 标注和朗读节奏。完整中文母稿交由产品负责人审阅，此前不批量生成英文成稿。
2. 中文母稿通过后，为当代欧美读者重写叙事、句式、语气、必要背景和隐喻表达。这属于 editorial adaptation / transcreation，不做逐句对照翻译。
3. 英文可以调整表达顺序、补充最少的必要语境并使用自然英语习语，但不能改变核心论点、人物立场、故事因果和哲学张力，也不能把道家思想改成泛化的 self-help、宗教训诫或西方哲学类比。
4. 英文成稿另做母语级可读性、可朗读性和语气审核，并根据 semantic anchors 回查中文母稿。

首版内容要求：

- 英文 Edition、简介和 Insight 必须原创或有明确商业授权；
- 不直接使用或轻度改写仍受版权保护的现代英文译本；
- 专名、人物名和关键术语使用统一 glossary；需要保留拼音或传统概念时，以简短语境说明代替生硬音译堆叠；
- Insight 解释当前文本，不写成泛化的励志文案；
- 中文母稿是内部编辑资产，绝不进入发行包，也不触发其他语言批量输出；
- UI、English Edition、Insight 和 Narration 只提供英文；古文原文若最终决定保留，只作为用户主动打开的 Original Text 参考层；
- 每个 passage 和 parable 使用稳定字符串 ID，不以显示顺序作为永久身份。

### 4.3 内容量发布门槛

- 33 篇无缺章、占位文本或 TODO；
- 至少 30 个经过编辑确认的 Parable 条目；
- 至少 5 条主题路径；
- 若多角色朗读获批，至少 20 个真实对话场景完成 speaker 标注；
- 中文母稿、英文 Edition、Insight、朗读脚本的字数和预计音频时长可自动统计并纳入审核材料。

## 5. 信息架构

推荐底部导航：

```text
Wander | Stories | Saved | Settings
```

### 5.1 Wander

- Continue Reading / Continue Listening；
- Featured Parable；
- Freedom、Transformation、Usefulness、Perspective、Life and Death 等主题路径；
- 随机探索入口，但推荐关系必须来自编辑数据，不做无意义随机；
- Unlock Full Zhuangzi。

### 5.2 Stories

- Inner / Outer / Miscellaneous Chapters；
- Chapters 与 Parables 两种浏览视角；
- 搜索英文篇名、寓言名、人物名和常见别名；
- 主题、人物和分部筛选；
- 最近浏览。

### 5.3 Saved

- 已收藏 passages；
- 已收藏 parables；
- 按篇章、主题或收藏时间排序；
- 不提供笔记和自由文本输入。

### 5.4 Settings

- Narration Style；
- Single Narrator Voice（仅 Single Narrator 模式显示）；
- Story Cast readiness / storage（V1 的角色映射固定，不提供逐角色改音色）；
- Narration Speed；
- Text Size；
- Theme；
- Narration readiness / storage status；
- Restore Purchases；
- Privacy、Support、About。

### 5.5 Reader

```text
Division / Chapter / Passage
Story | Full Text | Insight
Text + cumulative narration highlight
Speaker indicator (when applicable)
Playback controls
Previous Story / Next Story
Bookmark
```

## 6. 共享功能

以下是目标共享能力，不作为 Zhuangzi 的差异化证明；它们并非都已在当前双平台基线中完成：

- 远程语音资源准备、断点续传、哈希校验和缓存；
- TTS 合成队列、预合成、播放、暂停、后台播放和系统中断；
- 阅读定位、轻量累计高亮和进度；
- 书签和本地持久化；
- StoreKit / Play Billing、权益、恢复购买；
- 字号、主题、语速和音色设置；
- 通用加载、错误、空状态和可访问性组件；
- 崩溃/性能 adapter 与 app-scoped pseudonymous product-event adapter；
- 内容 manifest 与 Release 包体校验。

这些功能可以与 Chang Dao 使用同一实现，但产品文案、布局和路径由 Zhuangzi Experience 决定。

进入 Zhuangzi 开发前的共享前置项：Android 必须先完成 Media3 / MediaSession foreground playback service、系统媒体控件、pending narration 持久化、task removal/进程恢复和 audio focus。当前 Android 在进入后台时会关闭 foreground playback 并取消 pending/loading 请求，因此不能把“锁屏后准备完成自动播放”视为已有能力。

## 7. Zhuangzi 独立核心体验

### 7.1 Story Path

目的：解决《庄子》篇章长、故事与论述交织，不适合沿用 81 个短章线性阅读的问题。

能力：

- 显示当前篇章的 passage 路径；
- 直接进入任一故事或对话；
- 显示当前 passage 在完整篇章中的位置；
- 在 Story、Full Text、Insight 间切换并保持语义位置；
- 完成后继续下一 passage、回到篇章，或进入相关寓言；
- 阅读和朗读共享同一 ReadingPosition：`productId + unitId + sectionId + blockId? + semanticAnchorId + offset? + quoteHash? + contentRevision`；
- 内容升级时按 semantic anchor、同 section quote hash、最近合法 section 起点的顺序恢复，不保存像素滚动值作为永久位置。

### 7.2 Parable Atlas

目的：让用户按记得住的寓言、人物和主题进入，而不是要求记忆章号。

能力：

- 按主题、人物和三大分部筛选；
- 搜索寓言名、人物名和 `Chuang Tzu` 等常见拼写；
- Parable 卡片显示一句背景、所在篇章与预计时长；
- 可进入故事、完整上下文、Insight 或直接 Listen；
- 完成后推荐 2–3 个编辑确认的相关寓言；
- 返回 Atlas 后保留筛选、搜索和滚动位置。

首发至少包含 30 个 Parable 条目。

### 7.3 Voices in Debate

目的：让《庄子》中大量辩论和人物视角转换在听觉上易于理解。

目标能力：

- Narrator、Zhuangzi、Huizi 使用稳定且可区分的声音角色；
- 其他人物使用有限的辅助角色集合，避免随机变声；
- 当前 speaker 有轻量视觉提示，不能只靠颜色表达；
- 用户可切换 Story Voices / Single Narrator；
- 切换前先暂停并取消旧合成队列，再从当前 passage 边界继续；
- 不允许两套音频并发；
- 不支持角色标注的 passage 自动使用 Narrator。

V1 配置所有权：

- `Single Narrator` 的 Voice 选择作用于全部 segments；
- `Story Voices` 使用一个经过 feasibility gate 的固定 Voice Cast，用户不能逐角色替换声音；
- Story Voices 资源包未 Ready 时显示其独立大小和准备进度，不得静默降级成 Single Narrator；用户可以明确选择 Single Narrator 立即继续；
- 5 个免费 AccessGrant 都允许 Single Narrator 与 Story Voices，前提是对应资源包已获同意并 Ready；
- style、single voice 或 cast release 变化都生成新的 `voiceMapHash` 并失效不兼容缓存。

当前 Chang Dao 的英语模型主要提供不同口音，不等于拥有足够的角色音色。因此开发前必须先完成声音模型 feasibility gate：

1. 至少 10 名英语听众，对 20 个随机化真实对话样本做平衡三选一 speaker 识别；总体正确率 ≥ 85%，且每个角色召回率 ≥ 80%；
2. 同一批听众对自然度做 1–5 分盲评，均值 ≥ 4.0，且不使用夸张口音代替人物性格；
3. 测试脚本、音量和出现顺序固定并保存，可重复生成同一评审包；
4. 模型许可允许商业分发；
5. 包体仍不内置模型；V1 必需声音资源 installed size ≤ 250 MB，合成缓存硬上限 ≤ 100 MB；
6. iOS 与 Android 的首响、连续合成、内存和耗电达到本文指标。

若 gate 不通过，必须回到产品评审决定更换模型或调整范围，不能静默把该功能降级为相同口音切换。

## 8. 关键流程

### 8.1 首次打开

1. 启动画面主按钮立即可见；
2. 文案说明该 App 通过 stories and voices 阅读完整 Zhuangzi；
3. 提供 `Start with The Butterfly Dream` 与 `Explore the Chapters`；
4. 用户可立即阅读；首次声音资源卡片先披露当前 resource pack 及依赖项的用途、预计下载大小和设备占用，并提供 `Prepare Narration` / `Not Now`；
5. 只有用户确认后，且可用空间满足“资源大小 + 500 MB 安全余量”时，Wi-Fi 才开始后台续传；确认按 pack 和 release 持久化；
6. 用户选择 Not Now 后记为 deferred，不下载、重启后也不反复弹首次卡片；首次点击 Listen 时再次出现同一披露与确认；
7. 设置页可查看 Narration readiness 和存储占用；
8. 若用户在已确认但尚未准备完成时点击播放，300 ms 内进入明确进度状态；
9. 准备完成后按 10.3 的 pending narration 平台规则继续，不要求用户盲目重复点击。

Wi-Fi 也不能在首次披露和确认前静默下载。每条 consent 以 `resourcePackId + modelRelease + installedSize` 为 key，状态至少包括 `notDecided`、`deferred`、`wifiApproved` 与 `cellularApproved`；批准 Single Narrator 不能授权 Story Cast，新 release 或大小变化必须重新披露。Wi-Fi 授权不自动授权蜂窝；下载中途从 Wi-Fi 切到蜂窝时先暂停，显示剩余大小，并由用户选择 `Wait for Wi-Fi` 或 `Use Cellular`。已经明确授权蜂窝后不重复弹窗。用户在 Settings 撤销时立即暂停在途传输，已校验 partial 和已 Ready 资源默认保留；删除它们需要另点 `Remove Narration Resources`。面向用户的状态文案使用 `Preparing narration…`，不把内部模型实现作为主界面概念。Privacy / About 中仍需准确说明声音资源下载后在设备上离线运行。

### 8.2 从 Parable Atlas 进入

1. 用户选择主题、人物或搜索；
2. 打开 Parable 详情；
3. 选择 Read 或 Listen；
4. 完成后可回到完整篇章或相关寓言；
5. 返回列表时保留筛选和滚动位置。

### 8.3 朗读风格切换

1. 用户播放当前 passage；
2. 切换 Story Voices / Single Narrator；
3. 当前播放先暂停，旧合成任务和播放队列失效；
4. 新策略从当前 passage 的安全边界继续；
5. 文字高亮与新音频重新同步；
6. 页面上永远只有一个有效播放状态机。

### 8.4 阅读模式与页面切换

- 从 Story 切换到 Full Text 或 Insight 时，旧模式 TTS 立即停止；
- 进入另一个 passage 或 chapter 时取消旧合成任务；
- 返回原位置时恢复文本进度，但不未经用户操作自动播放；
- Previous / Next 以 passage 为最小单位，跨篇边界时明确显示目标。

### 8.5 购买

- iOS 商品类型固定为 StoreKit `Non-Consumable`；Android 固定为 Play Billing one-time non-consumable product；
- 免费内容未读完或已读完时，Unlock 按钮都可点击；
- Restore Purchases 始终在 Paywall 和 Settings 可见；
- 只有平台校验后的 purchased 状态才解锁；pending/ask-to-buy 不解锁，完成后通过 transaction update 转正；
- iOS 启动和 transaction updates 读取 current entitlements，并处理 revocation/refund；
- Android 启动/回前台 query purchases；PURCHASED 校验后 acknowledge，必须在 Play 三天窗口内完成；PENDING、cancel、refund/revoke 各自进入明确状态；
- 临时离线可使用最近一次已验证 entitlement；成功联网对账后的退款/撤销必须回收付费访问；
- 购买成功后立即开放所有内容，不要求重启；
- 删除重装后，只能使用同一平台、同一 Apple/Google 商店账号恢复；iOS 与 Android 不能互相恢复，也没有自有账号跨平台同步；
- V1 关闭 Apple Family Sharing：一次性解锁只属于购买所用的 Apple Account，不承诺家庭成员共享；同一 Apple Account 的 Restore Purchases 仍须正常工作；
- 不要求创建账号；
- 所有价格来自 StoreKit / Play Billing，不在 UI 硬编码 `$2.99`。

## 9. 免费与付费范围

免费提供以下 5 个完整寓言的 English Edition、Insight 和 Narration：

- The Butterfly Dream；
- Cook Ding；
- The Useless Tree；
- The Happy Fish；
- The Frog in the Well。

对应的 5 个授权 ID 固定为：

```text
zhuangzi.free.butterfly-dream
zhuangzi.free.cook-ding
zhuangzi.free.useless-tree
zhuangzi.free.happy-fish
zhuangzi.free.frog-in-the-well
```

Parable 只是发现实体，不能直接作为付费授权。每个 ID 必须在内容 manifest 中映射到明确的同产品 Section/Block ranges，并只允许这些 ranges 的 English Edition、Insight 和 Narration。用户从免费寓言进入完整篇章时可以看到篇名、当前位置和锁定提纲，但相邻付费正文不得被渲染、搜索、缓存或朗读。ProductSpec 引用上述 5 个 AccessGrant ID，不使用“前 N 篇”或 parable ID 硬编码。

完整解锁包括：

- 全部 33 篇；
- 完整 Parable Atlas；
- 所有 Insight；
- 全部可用朗读模式与离线使用。

首发采用一次性购买。美国 base price 为 `$2.99`，其他市场使用商店返回的本地化价格。

## 10. TTS 与播放要求

### 10.1 内容编排

- 朗读脚本按语义和呼吸节奏编辑，不机械按标点切割；
- 单 segment 目标约 8–20 秒；
- 预合成当前段及至少后续两段；
- 同一角色在全书保持一致映射；
- 角色切换可有自然短停顿，但不得出现明显等待合成的空白；
- 离开页面后，旧队列不能继续播放隐藏内容。

### 10.2 高亮

- V1 允许按 segment PCM 播放比例估算短语级时间；当前离线引擎没有词级 timestamp 时，不宣称逐词同步；
- 评测集至少包含 20 个 passages、300 个编辑标注的短语边界，覆盖两种朗读模式和三个主要 speaker；高亮边界误差 p95 ≤ 500 ms；
- 已读内容保持轻量高亮，直到当前 passage 结束；
- 不加粗、不加下划线；
- 停止或完成后清除累计高亮；
- Story Voices 与 Single Narrator 行为一致。

### 10.3 锁屏与中断

- pending narration 仅由一次明确 Listen intent 建立，绑定当前 passage/mode/style/request ID，TTL 30 分钟；
- Stop、切换 mode/style、进入其他内容、权益失效、拒绝准备、force-stop、设备重启或 TTL 到期立即取消；取消后返回页面只能恢复文本位置，不得自动播放；
- iOS：前台或已有用户发起且仍活跃的 background audio session 可在 Ready 后自动开始；用户选择 `Notify me when ready` 时才请求通知权限。若首响前 App 已被挂起/终止，则更新为 `Ready, tap to listen`；通知获批时发送可操作通知，未决定/拒绝时只在下次前台显示 Ready，通知缺失不算音频失败；
- Android：依赖开发前置的 Media3 foreground service、用户可见 preparation notification 和持久化 pending intent；首响前移除 task 取消请求，系统回收只在通知仍有效时恢复；
- Android 通知权限被拒绝时不承诺通知栏/锁屏控制或后台首响，提示用户回到 App；该降级路径不得按完整后台能力验收；
- 电话、Siri、耳机断开和音频路由变化按平台规则暂停；
- 中断恢复后不得出现两路播放；
- 播放 session 建立后，控制中心显示作品、篇章、passage、speaker 和进度；
- 熄屏、回前台和切换输出设备后进度一致。

## 11. 数据与指标

V1 已确认接入最小化的 app-scoped pseudonymous product analytics；它不是严格“匿名数据”。App Store / Google Play 原生报表只能提供商店展示、产品页、下载等聚合数据，不能回答“读了多久、读了几段、是否开启音频”。事件契约先独立于供应商；供应商、数据地区、同意机制和隐私披露仍须单独通过评审。任一项未通过都会阻止 V1 提交，不能把无 analytics 的发行构建当成降级路径；若产品决定关闭，必须先升级 PRD 并删除对应 KPI 和事件。

隐私与身份规则：

- 首次安装随机生成 app-scoped `installation_id`；不使用 IDFA、邮箱、Apple/Google 账号或硬件标识，不跨 App、设备或重装关联；
- Settings 提供关闭 Product Analytics 与 `Delete Product Analytics Data`；关闭后立即停止新事件并删除本地队列，删除请求按当前 installation ID 调用供应商删除流程；Reset Identifier 只用于断开后续关联，不能替代 opt-out 或删除；
- 每次前台会话生成随机 `session_id`，每个事件生成随机 `event_id` 用于幂等去重；
- 不发送正文、原文片段、书签文本、搜索词、邮箱、电话号码、广告标识或精确设备身份；
- 原始行为事件最长保留 90 天，去标识聚合最多保留 13 个月；按章节/设备等维度展示时样本少于 20 个 installation 时隐藏该切片；
- SDK 自动采集全部关闭；禁用广告、跨产品画像和精确位置，默认设备字段做 allowlist，网络层 IP 不保留或在入口截断；
- 上线前确定供应商/子处理者、数据地区与跨境传输、各地区 legal basis/consent、隐私政策 URL、opt-out/delete SLA，并把字段逐项映射到 App Privacy、Data safety 和 SDK privacy manifest；
- chapter/passage/parable 与 purchase outcome 属于 pseudonymous Product Interaction / Purchase 类数据，不能因为没有姓名就标成 anonymous；客户端事件时间最多保留到分钟粒度。

### 11.1 关键事件

- `app_open`
- `onboarding_complete`
- `division_open`
- `chapter_open`
- `passage_open`
- `parable_open`
- `parable_filter`
- `reader_mode_change`
- `reading_heartbeat`
- `bookmark_add` / `bookmark_remove`
- `narration_prepare_start` / `progress` / `result`
- `narration_play` / `pause` / `resume` / `playback_summary`
- `narration_style_change`
- `narration_speaker_change`
- `voice_change` / `speed_change`
- `paywall_view`
- `purchase_start` / `result`
- `restore_start` / `result`

事件 envelope 只允许：

- `event_id`
- `installation_id`
- `session_id`
- `product_id`
- `occurred_minute`
- `content_version`
- `app_version`
- `platform`

内容事件公共维度只允许：

- `division_id`
- `chapter_id`
- `passage_id` / `parable_id`
- `theme_id` / `character_id`
- `free_or_paid`
- `narration_style`
- `voice_id`
- `duration_bucket`

关键 event-specific schema：

| 事件 | 必填字段 | 触发与去重 |
|---|---|---|
| `reading_heartbeat` | `passage_id`, `reader_mode`, `active_ms` | 正文前台可见且发生滚动/翻页时每 30 秒一次，离开时补尾包；`active_ms` 为 1–30,000，event ID 去重 |
| `parable_filter` | `filter_type`, `theme_id?`, `character_id?`, `result_count_bucket` | 每次明确筛选一次；不发送搜索词 |
| `narration_prepare_start` | `operation_id`, `resource_pack_id`, `model_release`, `expected_bytes_bucket` | 每个用户请求一次 |
| `narration_prepare_progress` | `operation_id`, `progress_10pct_bucket` | 仅 10% 阶梯，`operation_id + bucket` 幂等 |
| `narration_prepare_result` | `operation_id`, `result`, `latency_ms`, `failure_stage?`, `error_type?`, `model_release` | success/fail/cancel 三选一，恰好一次；错误使用白名单枚举 |
| `narration_playback_summary` | `operation_id`, `played_ms`, `segment_count`, `completion_reason`, `first_audio_latency_ms?` | complete/stop/error/background-expired 时一次 |
| `purchase_result` | `operation_id`, `store`, `product_id`, `result` | success/pending/cancel/fail/revoked；不发送 transaction/order ID |
| `restore_result` | `operation_id`, `store`, `result` | restored/no-purchase/fail 三选一，恰好一次 |

所有 duration/latency 使用整数毫秒，progress 使用 0–10 枚举。`operation_id` 只在同一次本地操作内关联，随机生成且不复用。

### 11.2 崩溃与性能诊断

崩溃/性能不是 Product Analytics 的默认附属功能，需独立决策供应商和字段。允许字段限定为 crash signature、app version/build、OS major、device-class bucket、memory/thermal bucket、model/engine release 和脱敏 stack；默认禁止 passage/chapter、正文、installation ID、购买事件及 SDK 自动 breadcrumbs。原始诊断默认最长保留 30 天，并分别完成网络 IP、SDK 默认字段、隐私清单和 App Privacy/Data safety 审计。

### 11.3 首版关注指标

- 首次会话开始第一个故事的 app-scoped installation 占比；
- 首次会话完成一个免费寓言的 app-scoped installation 占比；
- 只读文本、使用音频及两者都使用的 app-scoped installation 占比；
- 阅读/收听 passage 数量和有效时长；
- Narration 准备成功率；
- 首响 p50 / p95；
- 连续播放完成率；
- Paywall 到购买成功转化率；
- Restore 成功率；
- Crash-free launches；
- 各篇章、寓言和主题的使用分布。

计算口径：首次会话以首次前台打开至连续后台 30 分钟为结束；有效阅读由前台可见且有滚动/翻页的心跳累计，有效收听只累计实际播放时间；暂停、缓冲和准备时间不计入；转化默认看首次安装后 7 天。所有比例以去重 `installation_id` 为分母，不称为“真实用户人数”。

## 12. 商店增长与发布契约

架构获批后创建 `Products/Zhuangzi/Store/store.json`；本轮不创建该实现文件。它保存 desired state，外部商店返回的商品状态、territories 和本地化价格权威。schema 至少包含两端 app/package ID、IAP ID/type/目标状态、已确认的 US base price、primary locale、四类 territories、metadata/assets version、privacy/support URL 和 release/rollout policy。首发建立 5–15 个真实搜索意图 cluster，初始建议：

- `Zhuangzi` / `Chuang Tzu`；
- `Taoist stories`；
- `Chinese philosophy`；
- `Butterfly Dream`；
- `philosophy audiobook` / `listen to philosophy`；
- `Taoism reading`；
- `ancient wisdom stories`；
- `stories about freedom and perspective`。

每个 cluster 必须映射到准确的 metadata 叙事、截图顺序、素材 ID 和 app/universal link；付费或可归因 campaign 才要求 campaign ID，自然搜索 cluster 不强制。不相关词不得进入名称或 keyword field。Apple 配置 title/subtitle/100-byte keyword field、适用的 Custom Product Pages；Google 配置 short/full description 与适用的 keyword-targeted Custom Store Listings。落地页只能展示发行版本真实存在的功能。

建议深链至少覆盖：

```text
/stories/butterfly-dream
/stories/cook-ding
/themes/transformation
/themes/freedom
/chapters/inner
```

已安装时，Universal/App Links 必须进入对应内容；未安装时只要求进入匹配的 HTTPS 落地页或正确商店页。V1 不承诺“安装后自动恢复原深链”，除非以后单独批准 deferred-deep-link/归因供应商和隐私方案。测试矩阵按 iOS/Android、最低 OS、installed/uninstalled、locked/unlocked 分开。

发布门禁必须对账 App Store Connect / Google Play 的商品 ID、类型、平台原生状态、metadata、素材版本和 deep link。`CHN` 排除必须分别覆盖 Apple App、Apple IAP、Google App countries、Google one-time product availability。API 无法读取的字段使用带时间戳的导出或人工签字 snapshot。商品未达到各平台要求状态、任一 territory 包含中国大陆、价格读取失败、素材或链接不一致时不得提交。

增长漏斗为 store impression → product page → install → first story → paywall → purchase。前三段使用平台聚合报表；App 内阶段通过已确认的 pseudonymous product analytics 计算，并受供应商与隐私上线 gate 约束。

## 13. 非功能要求

### 13.1 性能

发布基准设备固定为 iPhone 11（最新受支持 iOS）与 Pixel 6a（项目支持的最新 Android）。使用 Release build、无调试器、电量 ≥ 50%、Low Power/Battery Saver 关闭、thermal state nominal、关闭其他前台应用。每个 latency 场景恰好记录至少 30 次有效运行，p95 使用 nearest-rank `ceil(0.95 × n)`（30 个样本取升序第 29 个）；报告全部原始数据、p50 与 p95。更换设备或系统版本必须新建基线，不能混合样本。

计时口径：冷启动从用户 tap/系统 launch request 到首个可交互 Story/Wander frame；页面进入从 navigation intent 到正文可滚动；缓存首响从 Listen intent 到首个非静音 PCM frame；新合成首响使用已下载模型、清空该 passage 合成缓存后测量；segment gap 从前一段最后非静音 frame 到后一段首个非静音 frame。冷启动每次先强制终止，warm/cache 与 cold/cache 分开报告。

指标：

- 冷启动 p95 ≤ 2.5 秒；
- 本地内容页面进入 p95 ≤ 500 ms；
- 模型已准备时，缓存命中首响 p95 ≤ 700 ms；
- 新合成首响 p95 ≤ 2.5 秒；
- 连续同角色 segments 间静音 p95 ≤ 350 ms；
- 角色切换间静音 p95 ≤ 600 ms；
- 合成+播放峰值：iOS physical footprint ≤ 650 MB，Android TOTAL PSS ≤ 650 MB；连续 60 分钟无 memory warning、jetsam/LMK 或 OOM；
- 播放时 >50 ms slow frames 占比 < 1%，30 次场景中没有 ≥250 ms 主线程 hang；
- 模型已准备、屏幕关闭、飞行模式的 30 分钟连续播放做 3 次，电量下降中位数 ≤ 5%，且 thermal state 不进入 serious/critical。

若任一基准设备无法满足，必须通过分段、量化、缓存或支持范围决策解决，不能只在最新旗舰机验收。

### 13.2 可靠性

- Crash-free launches ≥ 99.8%，默认使用平台可验证口径；只有诊断方案另行批准 session denominator 及其关联字段后，才允许增加 Crash-free sessions 指标；
- 资源准备支持断网、退出 App、杀进程和重启后的断点续传；
- 校验失败的文件永远不能进入 Ready；
- 权益读取临时失败不能永久降级已购买用户；
- 支付、朗读和页面切换各自只有一个有效状态机；
- 下载、TTS 和购买失败均有可恢复动作。

### 13.3 离线

内容和声音资源准备完成后，飞行模式下可使用：

- 所有已解锁内容；
- Story Path 与 Parable Atlas；
- 书签和进度；
- TTS 合成、播放、音色与速度切换。

购买和 Restore 可以提示需要网络。

### 13.4 存储

- IPA/AAB 不内置声音模型 payload；
- V1 必需声音资源 installed size ≤ 250 MB；可选角色包单独展示大小并按需准备；
- synthesized audio cache 软上限 80 MB、硬上限 100 MB，按 LRU 清理；
- 清理不得删除当前播放、pending narration 或正在写入的 segment；
- Settings 展示 Narration Resources 与 cache 占用，并提供 `Remove Narration Resources`；删除后文本、书签、进度和购买权益不受影响；
- 每个独立 App 都有独立 sandbox；产品文案不得暗示多个经典 App 可共享设备内模型。

### 13.5 可访问性

- VoiceOver / TalkBack 可完成打开寓言、播放、购买和恢复；
- 支持 Dynamic Type / Android 字体缩放；
- 正文、高亮和控件达到 WCAG AA 对比度；
- 触控目标至少 44×44 pt / 48×48 dp；
- speaker 差异不能只依赖颜色。

### 13.6 隐私与合规

- 不要求账号；
- 不上传正文和用户书签内容；
- 崩溃与分析实现必须与 App Store / Play 隐私披露一致；
- 声音资源的大小、存储与离线处理方式在合适位置透明说明；
- 中文母稿、英文 Edition、Insight、音频和插画保留来源、审阅记录及授权记录；
- 商店销售地区明确排除中国大陆。

## 14. 明确不做

V1 不包含：

- 中文 UI 或中文 TTS；
- 其他语言版本；
- 多个英文译本切换；
- AI 聊天、即时生成 Insight 或问答；
- 社区、评论、关注和用户投稿；
- 云账号与跨设备同步；
- 笔记功能；
- 订阅、广告和推荐返佣；
- 签到、积分和重度游戏化；
- 占卜或算命；
- 完整学术校勘与异文数据库；
- 预生成商业有声书音频包；
- 在 App 内聚合或销售其他经典；
- 专门的 iPad / Mac 桌面级布局，首版只要求基础自适应可用。

## 15. 验收标准

以下 checklist 对应第 0 节已经确认的决策；若产品负责人改变任一已确认项，必须先修订本节，不允许跳过不适用项后沿用旧 Review Notes。

### 15.1 内容

- [ ] 存在完整 33 篇，准确分为 7 / 15 / 11。
- [ ] 完整中文内容母稿先通过产品负责人审阅；未通过前不批量制作英文成稿。
- [ ] 每篇包含简介、完整 English Edition、passages、Insight 和 Narration Script。
- [ ] 英文成稿是面向欧美读者的独立编辑重写，不是逐句直译；忠实性复核确认核心论点、人物立场、故事因果和哲学张力未被改写。
- [ ] 每篇都有英语编辑 sign-off，记录审阅人、日期和 content revision，并确认英语自然、适合朗读、文化语境足够且全书语气一致。
- [ ] 所有永久实体使用稳定字符串 ID。
- [ ] 所有实际发行的 English Edition、Insight、Narration 及可选 Original segments 具有可校验的 semantic-anchor mapping；未发行 Original 时不要求空映射。
- [ ] Parable Atlas 至少有 30 个编辑确认条目。
- [ ] UI、English Edition、Insight 和 Narration 全部为英文；中文母稿不在发行包内；若保留古文 Original Text，只能由用户主动展开。
- [ ] 无 TODO、占位段落、空章节、轻度改写的未授权现代英文译本或运行时生成内容。
- [ ] 内容版本、来源与授权记录可追踪。

### 15.2 Story Path

- [ ] 每篇都能显示自己的 passage 路径。
- [ ] 点击任一 passage 到达正确文本和音频位置。
- [ ] Story / Full Text / Insight 切换后保持同一语义位置。
- [ ] ReadingPosition 持久化 product/unit/section/anchor/content revision，不以滚动像素作为永久位置。
- [ ] fixture 将内容升级到新 revision 后，依次验证 anchor、quote hash、最近 section 三层恢复路径。
- [ ] ReadingProgress 按 Unit 保留 highest fraction、completed sections、readCount；切换当前 passage 不覆盖其他篇章历史。
- [ ] Previous / Next 跨篇时行为明确。
- [ ] 返回目录后保留进度和滚动位置。

### 15.3 Parable Atlas

- [ ] 可按主题、人物和分部筛选。
- [ ] 组合筛选正确且无重复。
- [ ] 英文搜索可命中寓言名、人物名和常见别名。
- [ ] 锁定内容的 title/alias/theme/人物 metadata 可搜索，但正文不进入全文索引或结果 snippet。
- [ ] 每个 Parable 可跳到准确上下文。
- [ ] 返回后保留筛选、搜索和滚动位置。
- [ ] 相关推荐来自内容配置，不是随机结果。

### 15.4 Voices in Debate

- [ ] 声音模型 feasibility gate 全部通过。
- [ ] 至少 10 名听众、20 个随机样本的 speaker 盲听正确率 ≥ 85%，各角色召回率 ≥ 80%，自然度均值 ≥ 4.0/5。
- [ ] 至少 20 个对话场景启用 speaker-aware narration。
- [ ] Narrator、Zhuangzi、Huizi 在全书保持稳定映射。
- [ ] 当前 speaker 提示与实际声音一致。
- [ ] 切换 Single Narrator 时旧队列停止且没有重叠播放。
- [ ] 切回 Story Voices 后从安全 passage 边界继续。
- [ ] 未标注角色的内容自动使用 Narrator。
- [ ] Single Narrator Voice 只影响单旁白模式；Story Voices 使用固定 cast，设置和缓存 identity 与该规则一致。
- [ ] Story Cast pack 未 Ready 时显示大小/进度且不静默降级；5 个免费 grants 在资源 Ready 后可使用两种 narration styles。

### 15.5 TTS 与并发状态

- [ ] 声音未准备时点击播放，300 ms 内出现 `Preparing narration…` 和进度。
- [ ] App 前台或活跃媒体 session 中，准备完成后自动播放；不要求重复点击。
- [ ] iOS 在首响前被挂起/终止时不擅自开声；通知获批时 `Ready, tap to listen` 可进入正确 passage，未决定/拒绝时下次前台显示同一 Ready 状态且不报失败。
- [ ] Android 使用 Media3 foreground service；通知权限获批时锁屏、通知、蓝牙控制和系统回收恢复通过真机测试。
- [ ] Android 首响前移除 task、force-stop、reboot、TTL 到期均取消 pending；通知权限拒绝时按前台降级路径验收。
- [ ] Stop、切 mode/style、换内容、权益失效会取消 pending，30 分钟后不会突然播放。
- [ ] 阅读模式、passage 或 chapter 切换时旧 TTS 停止。
- [ ] 快速播放、暂停和切换模式不会产生两路声音。
- [ ] 音色切换前暂停并取消旧合成队列。
- [ ] 电话、Siri、耳机断开和路由变化后状态正确。
- [ ] 高亮按短语推进，不加粗、不加下划线，完成后清除。
- [ ] 20 个 passages、至少 300 个标注边界的高亮误差 p95 ≤ 500 ms；无词级 timestamp 时 UI 不宣称逐词同步。

### 15.6 资源准备与离线

- [ ] 设置或准备状态可查看资源大小和进度。
- [ ] 首次下载前在 Wi-Fi/蜂窝都显示用途、总大小和设备占用，并需用户确认；Not Now 持久化为 deferred，重启后不重复弹首次卡片且网络请求为零，用户明确点击 Listen 时才再次询问。
- [ ] 断网后进入可理解的等待/重试状态。
- [ ] 下载约 30% 时杀进程，重启后从已有进度续传。
- [ ] 哈希校验失败不能进入 Ready。
- [ ] 准备完成后飞行模式可连续朗读。
- [ ] 未准备完成且离线时有明确、可恢复的提示。
- [ ] IPA/AAB 不包含声音模型 payload 或其他产品内容。
- [ ] 必需声音资源 installed size ≤ 250 MB，合成缓存达到 80 MB 后可回收且绝不超过 100 MB。
- [ ] `Remove Narration Resources` 可回收模型与缓存，不影响正文、书签、进度和权益。
- [ ] consent 按 `resourcePackId + modelRelease + installedSize` 隔离；批准 Single Narrator 不会启动 Story Cast，新 release 或大小变化会重新披露。
- [ ] `wifiApproved` 下可后台续传但切到蜂窝会暂停；显示剩余大小并取得 `cellularApproved` 后才用蜂窝继续；磁盘不足路径也完成真机验收。
- [ ] Settings 撤销 consent 会立即暂停在途传输并保留已校验 partial；已 Ready 资源不会被暗中删除，用户只有通过 `Remove Narration Resources` 才清除资源和 partial。

### 15.7 支付

- [ ] ProductSpec 恰好引用 5 个指定 AccessGrant，且每个 grant 的 Section/Block ranges 非空、合法、仅属于当前产品。
- [ ] 5 个指定免费寓言只在 grant 范围内可完整阅读、Insight 和收听。
- [ ] 从免费寓言进入篇章时，只显示付费区 metadata/锁定提纲；相邻付费正文无法渲染、搜索、缓存或朗读。
- [ ] 其他内容显示清楚的锁定状态。
- [ ] 免费内容未用完时 Unlock 仍可点击。
- [ ] Restore Purchases 始终可找到。
- [ ] iOS Non-Consumable / Android one-time non-consumable 沙盒购买成功后无需重启即解锁。
- [ ] pending/ask-to-buy 不解锁；success、pending、cancel、fail、refund/revoke 和无历史购买有不同状态。
- [ ] Android PURCHASED 在三天内 acknowledge，启动/回前台 query purchases；iOS current entitlements/transaction updates 可处理 revoke/refund。
- [ ] 同一平台、同一商店账号删除重装后 Restore 可恢复；iOS 购买不能在 Android 恢复，反之亦然。
- [ ] Apple Family Sharing 关闭，Paywall/FAQ 不暗示家庭或跨平台共享；同一 Apple Account 的 Restore Purchases 正常。
- [ ] 展示价格来自商店，不是硬编码。

### 15.8 数据、质量与上架

- [ ] pseudonymous product analytics 的供应商与隐私 gate 已通过，发行构建包含获批实现，iOS/Android 对相同动作产生相同事件名和 event-specific schema；gate 未通过时不得提交 V1。
- [ ] `installation_id` 只限本 App 且可重置；session/event ID 可去重，不能跨 App、跨设备或重装关联。
- [ ] opt-out 会停止新事件并清空队列，delete request 可删除供应商原始数据；Reset Identifier 不冒充删除。
- [ ] 事件不含正文、书签文本、搜索词、邮箱、硬件标识或广告标识；IP/default SDK fields、保留期、地区 consent 和最小样本规则已验证。
- [ ] 崩溃/性能供应商、字段白名单、IP、30 天保留期、隐私披露和 SDK manifest 独立通过审核。
- [ ] TTS 准备失败可在异常平台按版本和错误类型定位。
- [ ] 两台指定真机按 30 次、thermal nominal、Release build 协议达到性能指标，并保存原始测量结果。
- [ ] VoiceOver/TalkBack 可完成核心路径。
- [ ] iOS 与 Android 可独立构建、测试和发布。
- [ ] 销售地区配置为全球但不含中国大陆。

### 15.9 商店增长与外部配置

- [ ] Phase 1 已创建并校验 StoreSpec，包含两端 identity/IAP/type/state/territories/release policy、5–15 个准确 query clusters、素材 ID、可选 campaign ID 和 deep links。
- [ ] Apple keyword field 的 UTF-8 长度不超过 100 bytes。
- [ ] Apple metadata/keyword/Custom Product Pages 与 Google metadata/Custom Store Listings 使用真实发行功能和独立素材。
- [ ] App Store Connect / Google Play 的商品 ID、类型、各平台原生状态与仓库 desired state 对账通过。
- [ ] Apple App、Apple IAP、Google App、Google one-time product 四处都以时间戳证据确认排除 `CHN`。
- [ ] App 内价格只使用商店返回的本地化价格。
- [ ] 至少 5 条首发 links 在已安装 locked/unlocked 状态进入正确 App 落点；未安装时进入匹配 HTTPS/商店页，不宣称 deferred routing。
- [ ] 人工差异化评审签字确认首页、核心旅程和主要截图不是 Chang Dao 换皮。
- [ ] 生产包中 Story Path 与 Parable Atlas 必须可用；若商店文案/截图出现 Voices in Debate，voice gate 和至少 20 个场景必须全部通过。

## 16. 与 Chang Dao 的差异

| 维度 | Chang Dao | Zhuangzi |
|---|---|---|
| 核心任务 | 阅读和聆听 81 个短章 | 通过故事、寓言和辩论理解 Zhuangzi |
| 内容结构 | Dao / De，81 Chapters | Inner / Outer / Miscellaneous，33 篇与篇内 passages |
| 最小阅读单元 | Chapter | Passage / Parable / Dialogue |
| 首页 | Continue Chapter、线性阅读 | Wander、Featured Parable、Theme Paths |
| 发现方式 | 章节顺序 | Parable Atlas、人物、主题与搜索 |
| 阅读模式 | Text / Reflection | Story / Full Text / Insight |
| 朗读 | 单一 narrator 为主 | Speaker-aware dialogue + Single Narrator |
| 专属体验 | 原文与 Reflection 的自然衔接 | Story Path |
| 专属体验 | 81 章 Previous / Next | Parable Atlas |
| 专属体验 | 章节式沉思 | Voices in Debate |
| 免费策略 | 前 5 章 | 5 个跨篇精选寓言 |
| 商店视觉 | 短章、留白、沉思 | 故事、人物、寓言关系和对话 |
| 共享范围 | TTS、下载、购买、书签等 Core | 同一 Core，仅共享基础设施 |

内部发布判断：

> 如果移除作品名称和正文后，Zhuangzi 的首页、导航、主要截图和核心任务仍与 Chang Dao 基本相同，则不得进入商店提交阶段。

## 17. 商店审核证据

送审前按最终获批 ProductSpec/StoreSpec 生成证据，不能把草稿直接复制到控制台。若 33 篇、5 个样本、英文重写策略或 Voices in Debate 任一决策改变，下面的数量、截图、视频和 Review Notes 必须同步重生成。

送审前准备：

- Chang Dao / Zhuangzi 功能差异矩阵；
- 2–3 分钟无剪辑演示视频；
- 视频展示 Story Path、Atlas 筛选和朗读风格切换；
- 33 篇目录、中文母稿和英文 Edition 字数、Insight 字数、Parable 数量和预计收听时长；
- 至少 30 个 Parable 和 20 个多角色场景清单；
- 中文母稿来源、英文重写审阅记录、Insight、声音模型和插画的原创/授权证明；
- 5 个免费寓言及解锁范围；
- 购买和 Restore 审核步骤；
- 声音资源准备、断点续传和离线运行说明；
- 首次附加资源的大小披露与确认流程；
- 独立截图，至少两张突出 Zhuangzi 专属体验；
- 全球销售地区配置截图，明确不含中国大陆。

Apple Review Notes 草稿骨架（剩余产品选择与最终功能通过后再使用）：

```text
This is a standalone, interactive English study edition of Zhuangzi.

It contains all 33 chapters, organized as the Inner, Outer, and
Miscellaneous Chapters, with an original English adaptation written for
contemporary readers, passage-specific insights, work-specific narration,
and more than 30 indexed parables.

Its primary experiences are:
1. Story Path — long chapters are organized into navigable passages.
2. Parable Atlas — discovery by theme, character, and division.
3. Voices in Debate — speaker-aware narration for dialogue passages.

Unlike our Tao Te Ching app, this product has a different content hierarchy,
navigation, discovery model, reading workflow, free sampling model, and audio
experience. Shared technology is limited to infrastructure such as offline
narration, downloads, purchases, bookmarks, and local storage.

No login is required.
[review steps]
```

## 18. 风险与前置条件

| 风险 | 影响 | 处理 |
|---|---|---|
| 33 篇中文母稿、英文重写和 Insight 工作量大 | 延期或内容质量不足 | 开发前先完成内容样章、字数和两阶段编辑排期 |
| 现有模型没有足够角色音色 | 核心体验无法成立 | 先做 voice feasibility gate，再锁技术方案 |
| 新模型体积或内存过高 | 老设备体验差 | 量化、按需 voice pack、参考真机性能门禁 |
| 多个独立 App 重复占用模型空间 | 用户设备累计占用过高 | 每 App 预算、按需 role pack、LRU 与用户可移除资源 |
| 多角色合成出现停顿 | 听感割裂 | 语义分段、lookahead、缓存和 passage 边界切换 |
| Android 锁屏准备/播放能力未完成 | 核心音频流程在后台失效 | Zhuangzi 前先完成 Media3 shared-audio prerequisite |
| iOS 挂起后无法合法主动首响 | 用户以为 Ready 仍没播放 | 持久化 pending，改为 Ready notification + 用户动作启动 |
| 首次附加资源未经确认即下载 | App Review 4.2.3(ii) 风险 | Wi-Fi/蜂窝都先披露大小并明确确认 |
| 与 Chang Dao 视觉/流程过近 | 商店重复内容风险 | 差异化 Gate、独立截图与审核证据 |
| 英文成稿与受版权保护的现代译本过近 | 无法发布或被投诉 | 保留中文母稿、独立重写记录，并在内容进入仓库前完成来源和商业授权审计 |
| 行为分析披露不一致 | 隐私审核风险 | 供应商选型单独评审，事件白名单和商店披露同步 |

## 19. 开发启动条件

只有以下条件全部满足，才进入实现：

- 第 0 节所有产品决策已确认；
- 至少一个完整 Chapter 依次完成中文母稿审核、English Edition 重写、Insight、passage 拆分和关系数据样章审核；
- Voices in Debate feasibility gate 有结论；
- ProductSpec / StoreSpec schema、AccessRange/Grant/Context、ReadingPosition/Progress、TTS cache identity 和迁移架构通过技术评审；
- Android Media3 后台/锁屏共享能力通过 Chang Dao 回归和 Zhuangzi 原型验证；
- pseudonymous product analytics 的供应商/子处理者、数据地区、IP/默认字段、地区 consent、事件 schema、opt-out/delete、保留期和隐私披露获批；
- 崩溃/性能上报方案独立完成字段、供应商、保留期、隐私和 SDK manifest 评审；
- 声音资源 activation policy、250 MB 必需资源预算和 100 MB cache 上限获批；
- 首次声音资源大小披露、确认文案和 iOS/Android pending lifecycle 获批；
- StoreSpec 明确 Apple Family Sharing 为 disabled，Paywall/FAQ 不暗示家庭共享，同一 Apple Account 的 Restore Purchases 已验证；
- 内容制作、版权和编辑排期明确；
- Chang Dao 基线测试与数据迁移 fixture 已冻结；
- iOS 与 Android 的 V1 范围、验收设备和发布负责人明确。

## 20. 政策参考

- [Apple App Review Guidelines 4.2–4.3](https://developer.apple.com/app-store/review/guidelines/#spam)
- [Google Play Repetitive Content and Minimum Functionality](https://support.google.com/googleplay/android-developer/answer/9899034)
- [Google Play Billing integration and purchase processing](https://developer.android.com/google/play/billing/integrate)
- [Apple App privacy details](https://developer.apple.com/app-store/app-privacy-details/)
- [Google Play Data safety](https://support.google.com/googleplay/android-developer/answer/10787469)

产品差异与审核证据应真实反映发行版本。不得使用审核专用开关、二进制填充或隐藏功能规避平台判断。
