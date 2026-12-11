# Chang Dao 远程 TTS 模型交付 PRD

状态：v1 历史基线；下一版 iOS 的首次下载策略以第 17 节修订为准
版本：1.0
日期：2026-08-19
适用平台：iOS 17+、Android 8.0+

## 1. 背景与已确认基线

首发英文版使用同一套 MeloTTS / VITS fp32 模型。当前它同时被复制进 iOS App Bundle 和 Android Assets：

| 文件 | 字节数 | SHA-256 |
| --- | ---: | --- |
| `model.onnx` | 170,604,201 | `5f72fbbc4105b008de8141049c0535b7a99a527ddb80fcbc0c0ac8a046997544` |
| `lexicon.txt` | 4,814,824 | `d9180223df27dc6addafbcc2a4236388ebd170d22df89ac7008a24448d37906b` |
| `tokens.txt` | 1,440 | `96026b19956133d23b7048c0e75466d061f31dea4e848315689259876b531376` |
| 合计 | **175,420,465** | — |

当前 Android Release AAB 为 188,616,344 字节；模型在 AAB 内压缩后占 159,035,092 字节，约 84.3%，剥离后的静态估算约为 29,581,252 字节（28.2 MiB）。iOS 当前英文模型目录占约 167.3 MiB。Android 与 iOS 可直接共用同一份远程文件，不需要按平台重复存储。

本次只剥离模型数据文件；`sherpa-onnx`、`onnxruntime` 及平台音频代码仍保留在安装包内。

## 2. 产品目标

1. 安装包不再包含 MeloTTS 模型文件。
2. 用户首次打开 App 后，不阻塞阅读，立即在后台准备英文离线语音模型。
3. 下载在 App 切后台、被系统终止、用户主动划掉或设备重启后可以继续，不从零开始。
4. 模型未就绪时点击播放或试听，界面立即说明正在准备离线语音并展示真实下载进度；准备完成后，在原页面仍有效的前提下自动执行这次播放请求。
5. 下载完成后继续保持完全本地 TTS；阅读文字和合成文本不上传服务器。
6. 下载结果必须经过大小和 SHA-256 双重校验，未完整验证的文件永不交给 TTS 引擎。
7. iOS、Android 共用一份版本化清单和同一套 R2 对象。

## 3. 非目标

- 本期不恢复中文内容或中文 TTS 模型。
- 本期不做按需多音色模型下载；四种英语口音仍由同一模型的 speaker ID 提供。
- 本期不把 native inference libraries 从安装包拆出。
- 本期不要求用户登录，也不把模型下载与付费账号绑定。
- 本期不远程热更新可执行代码。

## 4. 用户体验

### 4.1 首次启动

- 首页和阅读功能立即可用。
- App 启动后自动排队下载，不弹权限框、不弹阻塞式对话框。
- 普通阅读界面默认不常驻展示下载条，避免干扰用户。
- Android 若下载持续到系统要求长期后台任务的程度，可展示系统要求的低打扰下载通知；这是“静默”的平台边界，不伪装或规避系统规则。

### 4.2 模型未就绪时点击播放/音色试听

- 播放按钮立即进入下载准备态，不得无反馈，也不得悄悄切换为系统 TTS。
- 播放区显示：
  - 标题：`Preparing offline voice`
  - 可确定总大小时：`Downloading voice model · 37%`
  - 等待网络时：`Waiting for a connection to download the offline voice`
  - 校验时：`Finishing voice setup`
  - 可重试失败时：错误原因摘要 + `Retry`
- 有字节总数时展示确定型进度；无法确定时才使用不确定型 loading。
- 用户这次点击形成一个“待播放意图”。下载完成后自动播放，但必须同时满足：
  1. App 当前仍在前台；
  2. 用户仍停留在同一章节、同一 Text/Interpretation 模式；
  3. 用户没有再次点击取消或切换到另一条播放请求。
- App 退出后只恢复下载，不在下次启动时突然自动播放。
- 用户再次点击处于等待态的播放按钮，取消本次待播放意图，但不取消后台模型下载。

### 4.3 已就绪

- 体验与当前离线 TTS 一致。
- 设置页音色试听、正文播放、解读播放都使用已安装的本地模型。
- 不出现重复下载或每次启动重新校验 175 MB 文件的行为；启动只检查安装完成标记与版本，完整散列校验发生在下载完成或安装异常恢复时。

## 5. 交付与版本设计

### 5.1 R2 对象布局

生产下载域名：`https://models.rockhammerlabs.com`。

对象采用不可变、带内容散列的 key：

```text
tts/melo-en/fp32-v1/
  5f72fbbc4105b008d-model.onnx
  d9180223df27dc6a-lexicon.txt
  96026b19956133d2-tokens.txt
  manifest.json
```

- 已发布对象不覆盖、不原地修改。
- 新模型使用新 release ID 和新 key。
- 二进制对象返回 `Cache-Control: public, max-age=31536000, immutable`。
- `Content-Type` 分别为 `application/octet-stream` 和 `text/plain; charset=utf-8`。
- 生产使用自定义域，不使用受限的 `r2.dev` 开发地址。
- Native App 不受浏览器 CORS 约束，因此本期不为 App 下载额外开放 CORS；如官网未来需要浏览器访问，再单独按最小来源配置。

### 5.2 App 内置清单

每个 App 版本内置一份很小的、可信的模型清单。清单包含：

```json
{
  "schemaVersion": 1,
  "release": "melo-en-fp32-v1",
  "engine": "melo",
  "locale": "en",
  "baseURL": "https://models.rockhammerlabs.com/tts/melo-en/fp32-v1/",
  "files": [
    {
      "name": "model.onnx",
      "object": "5f72fbbc4105b008d-model.onnx",
      "size": 170604201,
      "sha256": "5f72fbbc4105b008de8141049c0535b7a99a527ddb80fcbc0c0ac8a046997544"
    }
  ],
  "installedSize": 175420465
}
```

选择内置清单而不是启动时获取一个可变的远程清单，原因是：安装包签名同时保护清单，服务端无法在用户不更新 App 的情况下把模型 URL 或散列替换为任意内容。后续若需要独立更新模型，再增加签名远程清单协议。

### 5.3 本地目录与原子安装

iOS：`Application Support/RemoteModels/melo-en-fp32-v1/`，设置 `NSURLIsExcludedFromBackupKey`。
Android：`noBackupFilesDir/remote-models/melo-en-fp32-v1/`。

目录约定（示意；两端使用各自更适合原子提交的布局）：

```text
remote-models/
  melo-en-fp32-v1.partial/
    chunk-0-0
    chunk-0-1
    etag-0.txt
  melo-en-fp32-v1/
    model.onnx
    lexicon.txt
    tokens.txt
    install.json
```

- iOS 将每个已验证分块独立持久化；Android 在 staging 文件内只保留连续且逐块验证过的前缀。
- 单文件完成后校验完整字节数与 SHA-256，再进入最终安装目录。
- 三个文件全部通过后，写入临时 `install.json`，fsync/关闭后原子改名为最终版本目录。
- TTS 只接受存在且与当前 release 匹配的 `install.json` 对应目录。
- 新版本安装成功后再清理旧版本；失败时旧版本继续可用。
- 预下载前检查可用空间至少为“未完成字节 + 64 MiB 安全余量”。空间不足不循环重试，明确提示用户释放空间。

## 6. 断点续传协议

大文件按固定 8 MiB 逻辑分块下载。R2 仍只存一个不可变的 `model.onnx` 对象，客户端通过 Range 请求分块；每个完成并校验的块立即持久化，因此用户主动强退时最多损失当前未完成的一块。平台传输层可能继续当前请求，但跨进程的最低保证是从最后一个已验证分块恢复。清单保存每块的 offset、size 与 SHA-256，最终安装还要再次校验整文件 SHA-256。

每个块保存已落盘状态和最近一次服务器 ETag。

1. 缺少某个分块时，发送该分块的精确 `Range: bytes=<chunkOffset>-<chunkEnd>`。
2. 当前分块若在平台传输层被挂起，可由同一个后台任务继续；若进程重建后只留下未验证的分块尾部，则丢弃该尾部并重下这一个分块，不回退此前已验证的分块。
3. `If-Range` 只能作为优化，不能依赖它保证正确性；不可变 URL、持久化 ETag、`Content-Range`、分块 SHA-256 和整文件 SHA-256 才是正确性基础。
4. 收到 `206 Partial Content`：校验 `Content-Range` 起点、终点和对象总大小都与清单及本地长度一致后追加。
5. 收到 `200 OK`：永不把整对象追加到分块。iOS 只完整校验这一次响应，再拆成已验证分块；Android 清空该文件的旧 staging/ETag 并进入可见失败态，避免代理持续忽略 Range 时反复下载 170 MB。
6. 收到 `416 Range Not Satisfiable`：
   - 若本地大小等于清单大小，直接做 SHA-256 校验；
   - 否则删除该 partial 并重新下载。
7. ETag 改变、`Content-Range` 不一致、文件超过声明大小：立即丢弃该 partial，禁止拼接不同对象。
8. 网络中断保留所有已完成块和当前 partial；指数退避重试，网络恢复后继续。
9. SHA-256 失败：删除该文件并重下，最多自动重试 2 次；仍失败则进入可见错误态，等待用户重试。

iOS 使用单一 background `URLSession`，系统在 App 挂起或被系统终止时继续下载，并在重启后用相同 session identifier 重新关联任务。用户从多任务界面主动强退时，iOS 会取消后台传输；已完成的 8 MiB 块仍保留，下次启动继续缺失块。
Android 使用唯一命名的 WorkManager 工作链，每个短 worker 处理有限数量的 Range 块，状态持久化在 WorkManager 与本地 transfer state；进程或设备重启后继续。HTTP 客户端仍实现上述 Range 规则，不能只依赖进程内连接。若用户点击播放后要求立即完成，可升级为系统规定的 user-initiated/foreground transfer，并接受可见通知。

## 7. 下载状态机

| 状态 | 含义 | 可进入状态 |
| --- | --- | --- |
| `notInstalled` | 无可用版本 | `queued`, `failed` |
| `queued` | 已排队，等待系统/网络 | `downloading`, `waitingForNetwork`, `failed` |
| `waitingForNetwork` | 当前无可用网络 | `downloading`, `failed` |
| `downloading` | 正在接收并落盘 | `downloading`, `verifying`, `waitingForNetwork`, `failed` |
| `verifying` | 大小/SHA-256/目录完整性校验 | `ready`, `downloading`, `failed` |
| `ready` | 当前清单版本可供 TTS 使用 | `queued`（仅新版本） |
| `failed` | 需重试、空间不足或完整性错误 | `queued` |

进度统一定义为所有清单文件的 `已验证字节 + 当前 partial 字节` / `installedSize`，必须单调不下降；只有确认对象变化并重置损坏 partial 时允许回退，并在 UI 中保持“正在重新验证”语义，避免看起来无故倒退。

## 8. 平台集成

### 8.1 iOS

- App 启动时创建共享 `RemoteModelManager` 并调用 `startIfNeeded()`。
- `NeuralSpeechProvider` 不再读取 Bundle 内的 `melo-en`，只从 manager 的 ready directory 创建 `SherpaOnnxEngine`。
- 模型未就绪时，`SpeechPlayer` 保存最新待播放请求并观察下载状态。
- Settings 音色预览复用同一等待逻辑。
- background session completion 必须接回 App 生命周期 completion handler。
- 已下载模型不进入 iCloud/iTunes 备份。

### 8.2 Android

- `Application.onCreate()` enqueue 唯一的模型下载 work；`KEEP` 防止重复任务。
- `MeloSpeechController` 不再向 `AssetManager` 传模型路径，而使用已安装目录的绝对路径。
- 模型未就绪时不回退 Android 系统 TTS；下载/校验失败和 native engine 初始化失败是两个不同错误。
- `SpeechState` 暴露模型准备状态、已下载字节、总字节与错误类型，Compose 播放控件展示进度。
- 工作持续过久时按系统要求提升为 foreground worker，并使用低重要性 `Voice model download` 通知频道。
- 模型存入 `noBackupFilesDir`，并确认 Android backup 规则不会包含它。

## 9. 错误与恢复

| 场景 | 行为 |
| --- | --- |
| 首次启动离线 | 阅读可用；播放时显示等待网络；网络恢复自动继续 |
| Wi-Fi/蜂窝切换 | 保留 partial，继续 Range 下载 |
| App 切后台/锁屏 | 下载继续或由系统调度；状态可恢复 |
| 用户划掉 App | iOS 受系统后台传输语义约束；Android work 保持可恢复；下次启动至少从 partial 续传 |
| 设备重启 | Android work 重排；iOS 下次启动扫描 partial 并恢复 |
| R2 返回 5xx/429 | 指数退避并尊重 `Retry-After` |
| R2 返回 404/403 | 不无限重试；显示暂时无法准备语音并记录 release/object |
| 磁盘不足 | 停止、保留可安全复用的 partial，提示至少需要的空间 |
| hash 不匹配 | 删除对应 partial，最多自动重下 2 次 |
| 下载完成但进程中断于安装阶段 | 下次启动根据 install marker 恢复或重新原子提交 |
| 新版本下载失败 | 旧 ready 版本继续工作 |

## 10. 隐私、网络与合规

- 仅下载公开的静态模型文件；请求中不包含章节文本、播放内容、购买状态或用户标识。
- Cloudflare 作为静态文件交付方会处理常规网络元数据；官网隐私政策需说明首次使用会从 Cloudflare 下载离线语音模型。
- 客户端不包含 R2 写入密钥、API Token 或账户凭证。
- 上传凭证只存在开发/CI 环境，并使用最小 Object Write 权限；运行时 App 只有公开 GET/HEAD 能力。

## 11. 可观测性

本期使用不含个人信息的本地结构化日志：平台、release、object、HTTP 状态、已下载字节、重试次数、耗时、校验结果。不得记录正文、解读文本、设备广告标识或用户邮箱。

发布前至少能从设备日志区分：等待网络、续传成功、服务器拒绝 Range、完整性失败、空间不足、native engine 初始化失败。

首版的异常与性能基线只使用平台原生能力：

- iOS 订阅 MetricKit，将最多 24 份 Apple 原始 metric/diagnostic payload
  保存在 App 沙盒并排除备份，不执行网络上传；模型下载、模型加载、单次
  合成和本进程首次合成只发出固定词表的低频 MetricKit signpost。
- Android 11+ 在后台读取 `ApplicationExitInfo`，仅将 crash、ANR、low
  memory、native crash 等系统原因归一成 `event/category/count`，以本地
  时间水位线去重；不读取 description、trace、路径、PID 或内存样本。
- 线上 crash、hang、termination、ANR 与 LMK 趋势分别以 Xcode
  Organizer/App Store Connect 和 Google Play Android vitals 为准。
- 首版不嵌入 Analytics、Crashlytics、Sentry 或第三方性能 SDK；触发重新
  评估的条件见 `docs/native-observability-runbook.md`。

## 12. 验收标准

### A. 安装包瘦身

- **AC-A1**：iOS 最终 `.app`/IPA 中不存在 `model.onnx`、`lexicon.txt`、`tokens.txt` 的 Melo 模型副本。
- **AC-A2**：Android 最终 AAB 中不存在 `base/assets/tts/melo-en/*`。
- **AC-A3**：Android Release AAB 小于 35 MiB；若依赖版本变化导致超过，至少须比基线减少 150,000,000 字节并提供内容清单解释。
- **AC-A4**：iOS 未压缩 App Payload 至少比当前基线减少 170,000,000 字节。

### B. 首次启动与交互

- **AC-B1**：全新安装首次启动后 2 秒内排队下载，阅读页面可操作且无阻塞弹窗。
- **AC-B2**：模型未就绪时点击正文播放或解读播放，100 ms 内出现准备态。
- **AC-B3**：有 Content-Length 时显示真实 0–100% 进度和可读状态文本。
- **AC-B4**：等待期间再次点击可取消待播放意图，但下载继续。
- **AC-B5**：仍位于同一播放上下文时，模型 ready 后自动开始；离开上下文或重启 App 后不得自动出声。
- **AC-B6**：音色试听遵循同一下载等待和取消规则。

### C. 断点续传与退出恢复

- **AC-C1**：下载到 25% 后断网，partial 大小保持；恢复网络时首个请求包含正确 Range，进度不从 0 开始。
- **AC-C2**：下载中切后台、锁屏、系统杀进程并重新打开，已完成块不丢失；用户主动强退后最多重下一个 8 MiB 块。
- **AC-C3**：Android 重启设备后唯一 work 仍可恢复，不产生重复文件或重复并行任务。
- **AC-C4**：服务器对 Range 返回 200 时安全重置文件，不追加造成损坏。
- **AC-C5**：416 + 本地完整文件走校验；416 + 错误长度重下。
- **AC-C6**：ETag 或 Content-Range 不匹配时不拼接旧数据。

### D. 完整性与原子性

- **AC-D1**：任一文件大小不符或 hash 不符时，TTS 永远看不到 ready 目录。
- **AC-D2**：在三个文件下载完成、逐个校验和最终目录提交的任一点模拟崩溃，下次启动均能恢复到“继续下载”或“ready”，不存在半安装状态。
- **AC-D3**：ready 后重启只做轻量 marker/version 检查，不重新 hash 175 MB。
- **AC-D4**：模型目录被外部破坏后能检测缺文件并重新准备。

### E. TTS 回归

- **AC-E1**：ready 后四种英文口音可选、可试听，speaker ID 与当前版本一致。
- **AC-E2**：正文/解读切换、暂停、继续、切换音色、逐字高亮行为不回归。
- **AC-E3**：模型下载中不使用系统 TTS 冒充离线 Melo 语音。
- **AC-E4**：下载完成后的首次播放能初始化 native engine 并输出非空 PCM。

### F. 网络、存储与隐私

- **AC-F1**：首次无网、429、500、404、磁盘不足均有确定状态且不会无限高频重试。
- **AC-F2**：下载请求不包含正文、购买状态或用户标识。
- **AC-F3**：模型目录被排除在 iOS 备份和 Android 备份之外。
- **AC-F4**：R2 生产对象通过自定义域提供，支持 HEAD、Range/206、ETag，并具有一年 immutable 缓存头。
- **AC-F5**：App 二进制和源码中不存在 R2 写权限凭证。

## 13. TDD 实施顺序

每一阶段严格执行 Red → Green → Refactor，并保留可复现的测试命令与结果。

1. **共享清单契约**
   - 先写失败测试：schema、release、唯一文件名、HTTPS URL、安全相对路径、正数字节数、64 位 SHA-256、总大小一致。
   - 实现双平台 parser/domain model，使测试转绿。
2. **本地安装状态机**
   - 先写失败测试：空目录、partial、完整 marker、缺文件、旧 release、原子恢复。
   - 实现 store/layout/marker。
3. **HTTP 续传核心**
   - 用 fake transport / mock server 写 200、206、416、ETag 变化、连接中断、hash 错误测试。
   - 实现下载器，不接真实 R2 也能覆盖协议。
4. **播放等待协调器**
   - 先写失败测试：排队最新请求、再次点击取消、上下文变化取消、ready 自动开始、重启不自动播。
   - 实现 iOS `SpeechPlayer` 与 Android `SpeechController` 集成。
5. **平台后台执行**
   - iOS background URLSession delegate 与生命周期恢复测试。
   - Android WorkManager worker、unique work、progress 与 retry 测试。
6. **R2 契约测试**
   - 上传后以 HEAD/GET/Range 验证大小、ETag、206、Content-Range、Cache-Control、SHA-256。
7. **包体与真机验收**
   - 构建 IPA/AAB，自动扫描模型残留并比较大小。
   - iPhone 与至少一台 Android 真机执行退出、断网、切网、锁屏、重启矩阵。

## 14. 发布与回滚

- 在 App Store / Play 首发前完成远端对象上传和契约测试；不能发布“安装包已剥离但 R2 尚未就绪”的版本。
- R2 对象不可变，因此回滚 App 版本仍能访问它内置清单指向的旧 release。
- 至少保留所有仍在商店可安装版本所引用的模型对象。
- 若 CDN 故障，修复域名/缓存配置；不得覆盖同 key 内容。需要换文件时发布新对象和新 App 清单。

## 15. 完成定义

只有以下条件全部满足才可关闭任务：所有自动化验收项通过；R2 生产契约通过；iOS/Android 包体扫描通过；两端真机完成至少一次中断续传；隐私政策已更新；发布清单记录模型 release、对象 hash 与回滚保留策略。

## 16. 实施与自动化验收记录（2026-08-19）

| 范围 | 结果 |
| --- | --- |
| 共享发布工具 | 9/9 测试通过；真实清单验证为 3 个文件、23 个分块、175,420,465 字节 |
| iOS | AppCore 5/5、Audio 65/65、ReaderFeature 2/2、App 4/4 适用项通过（另 2 项既有 StoreKit 测试按配置跳过）；Debug Simulator 与无签名 Release device build 均成功 |
| iOS 包体 | Release device `.app` 文件总字节 51,799,228；只含 3,734 字节清单与 1,096 字节 License；无 ONNX、lexicon、tokens；静态剥离 175,420,465 字节 |
| Android | 43 个 JVM 测试通过；App lint、AndroidTest APK 编译、Debug App 与 Release AAB 构建成功 |
| Android 包体 | AAB 29,964,970 字节（28.576822 MiB），SHA-256 `25b97ff716a8e36778b2d77cd3cf9bd52a6792e1260a1857b00ce684f78b1709`；无 ONNX、lexicon、tokens |
| R2 | 5 个生产对象已发布；完整 SHA-256、HEAD、首尾 Range/206、越界 416、ETag、TLS、自定义域和 immutable Cache-Control 已验证；`r2.dev` 已禁用 |
| UX/恢复 | 首启排队、真实字节进度、等待/失败/Retry、正文与试听待播、上下文取消、分块恢复、ETag 重置、原子安装、空间预检均有自动化覆盖 |
| 诊断 | iOS 使用本地 MetricKit payload 与固定词表 signpost；Android 使用去重的历史退出分类；两端模型事件均低频且受控，不记录正文、音频、URL、路径、账号或设备标识，也不引入第三方遥测 SDK |
| 隐私与支持 | 官网已披露约 175 MB Cloudflare 模型下载、可恢复行为、网络元数据边界与完成后的本地合成 |

尚未满足完成定义的发布门槛：

1. 生成并扫描最终签名 IPA 与使用正式上传密钥签名的 AAB，再记录商店实际压缩大小。
2. iPhone 与 Android 真机完成断网、切网、后台/锁屏、系统杀进程、主动强退、设备重启、低磁盘、待播与首次 PCM 矩阵；当前 iPhone 显示离线，未连接 Android 设备。
3. Cloudflare Cache Rule 尚未生效；生产 Range 正确返回 206，但当前 `CF-Cache-Status` 仍为 `DYNAMIC`。
4. 依据最终 Cloudflare 网络元数据处理口径，人工复核 App Store App Privacy 与 Google Play Data safety 表单。

## 17. 多语言版 iOS 首次准备修订（2026-11-05）

本节适用于尚未发布的多语言 iOS 版本，不表示线上版本已变更。它覆盖第 2、4.1、8.1 节及 AC-B1 中的首启静默下载要求。Android 在 iOS 体验验收后再对齐。

- 首次启动和章节预加载只检查本地安装，不弹框、不新建网络下载任务。
- 用户首次点击阅读或音色试听时，先展示实际需要准备的大小，并选择仅 Wi-Fi、允许移动数据或稍后准备。文案使用 narration，不暴露模型术语。
- 授权记录绑定本 App 的命名空间、资源包 ID、模型 release 和完整安装大小。单独改传输偏好或调用 Retry 都不构成授权。
- 已授权的下载可在重启后按原网络选择恢复；不恢复上一进程的播放意图。取消播放或离开页面不撤销已批准的后台下载。
- 已安装语音直接使用。完整分块齐备但安装提交被中断时，先完成本地校验和提交，不要求新的网络授权。
- 下载底层负责拦截未授权的启动、重试、续块和迟到回调，不能只依赖弹窗挡住入口。
- 阅读与设置试听分别管理弹窗呈现。确认和关闭回调绑定当次 consent ID，不得批准或取消后来的请求。
- 网站下载说明、商店审核说明、实际包内行为需在本版发布前一起更新；本次没有修改线上网站或商店资料。

新增自动化证据：版本/大小授权隔离、Wi-Fi 选择持久化、已安装和中断提交恢复、零请求预加载、拒绝后不再自动出声、前后台待播、阅读/试听切换、迟到确认与关闭、未授权 Retry 状态及迟到分块。当前这些是可移植核心回归与 iOS 编译证据，尚不是 TestFlight/真机验收。
