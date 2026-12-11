# 庄子发布隐私核对

这是提交前证据清单。Android 5 的 Play 数据安全最终答卷已随版本送审；iOS App 隐私标签已发布，11 月 8 日取消 Build 10 的审核没有改动隐私答卷。

## 2026-11-07：iOS Build 10 标签已发布

- 实际 [App Store Connect](https://appstoreconnect.apple.com/apps/6803124457/distribution/privacy) 回读：庄子隐私政策 URL，且仅有「其他数据」一项，用途为 App 功能、与用户关联、不追踪。保存后曾仍阻止版本进入审核草稿；发行方确认后完成独立「发布」及确认框，页面保留相同答案，发布按钮消失；App 版本可加入既有审核草稿。这不等于 App 已送审或公开。
- 语音资源是固定文件，只有用户同意准备后才请求 CDN，不传阅读、书签、合成音频或交易凭据。R2 访问日志关闭、账号/域未启用 Logpush 仅证明发行方未开启这些日志。Cloudflare 对 End User 请求可能处理 IP，且公开说明独立保存用于安全的网络数据（例如 IP 威胁评分）；没有证据证明这些数据在收集前全部去标识化，也未确认该域的服务商内部保留时间。依据 [Apple 隐私定义](https://developer.apple.com/app-store/app-privacy-details/) 保守按可关联「其他数据」披露，不填用户账号、设备 ID、定位或广告追踪。
- StoreKit 交易由 Apple 处理，权益在设备端使用，不向发行方后端上传；本版无产品统计传输，MetricKit 诊断留在设备端。Apple 自行收集的数据不由此问卷重复申报。构建的隐私清单描述 bundle 内的 API/SDK 行为，不能代替对 CDN 的商店披露。网站、Cloudflare 配置和构建均未修改。

## 2026-11-07 最新：Android 5 答卷已保存

- 实际 Cloudflare 控制台：模型域启用，R2 桶 Data Access Logs 关闭，账号级 Logpush 无任务，域级未订阅 Logpush。未改变任何设置，未查看原始请求。与 [Cloudflare 自有网络数据](https://www.cloudflare.com/privacypolicy/) 分开：不能据此承诺服务商不处理 IP 或不作安全留存。
- 实际 Play 商品详情预览及 App content 处理清单：申报交易记录（收集、可选、用于购买/恢复）、Billing 技术诊断（收集及分享、不可关闭、分析）和可选语音下载的连接信息（其他个人信息；收集用于交付/安全，分享用于服务商的网络安全）。不把 OS 构建指纹当设备广告 ID，不把系统 locale 当物理位置；没有第一方使用统计、云 TTS、阅读或书签传输。保守不使用「仅临时处理」例外，数据传输加密，无应用账号。
- [公开隐私政策](https://rockhammerlabs.com/zhuangzi/privacy/) 已披露 Cloudflare IP 和商店支付，Android 5 设置提及 Play 购买诊断；网站未改动。本次未采集用户载荷、未确认供应商原始数据保留时长，未声明 App 能删除第三方购买记录。其余历史草稿条目以本节为准；细节见 `zhuangzi-google-play-production-2026-11-07.md`。

## 2026-11-07 控制台回读：Android 5 数据安全草稿

- Play 隐私网址已保存，问卷草稿有应披露数据／传输加密／不提供应用账号创建或外部账号登录；未选择可选的数据删除保证。交易记录填为收集、可选、非临时、用于购买解锁与恢复（应用功能）；已列诊断信息，处理细项仍待核实，未保存最终答卷。
- 从实际 Billing 9.1.0 的 DataTransport 兼容／默认目标还原协议，均为 HTTPS Google 端点；R2 的声音交付域最低 TLS 1.2。最终 AAB Manifest／DEX 未见广告 ID 权限和常见广告 ID API 标记，Play 已保存无广告 ID；不据此排除所有其他数据类型。
- 使用已配置 Wrangler 的官方授权，仅 GET 桶元数据和域／账户 Logpush 配置：桶 GET 200 未返回日志开关，Logpush 403。没有改权限或日志，没有读取原始用户请求。Cloudflare 网页需已有账号登录，实际留存／字段范围仍未核实。详见 `zhuangzi-google-play-production-2026-11-07.md`。

## 2026-11-07 最新 Android 5：诊断传输与 R2 配置部分核实

- 最终 AAB5 `ecc91be32369f8ab1571cc7acdcb143c83030a0359d3ab12a737050d6cc8f9f1` 的 Billing 仍为 9.1.0。解读实际 AAR，`zzdt` 创建名为 `PLAY_BILLING_LIBRARY` 的 Google CCT 传输并调用 `Transport.send`，该标识和后端保留在最终包。后端附带设备型号、OS／应用构建、网络类型、系统 locale 国家／语言和运营商等。系统 locale 和 build fingerprint 不分别等同于实际位置和唯一广告标识。此处是代码路径证据，不是捕获了真实用户请求或确认了服务端留存。
- 已查阅 [Google SDK Index](https://play.google.com/sdks/details/com-android-billingclient-billing) 的实际版本页，未取得逐类数据／保留说明。设置明确阅读和收听不做应用使用统计，Google Play 可能处理购买诊断；未新增数据传输。不得据统计关闭选择完全不收集。
- 已用 Cloudflare 只读结果验证 `models.rockhammerlabs.com` 接到 `changdao-models-production`，TLS 最低 1.2。R2 桶的 Data Access Logs、域和账户 Logpush 状态仍未确认；没有访问原始请求日志或修改配置。具体 Google 字段证据和限制见 `zhuangzi-google-play-production-2026-11-07.md`。
- 本轮只处理 Android。Data safety 未保存为最终答卷；正式候选和隐私处理按最新底稿，下面 AAB4/AAB2 和 iOS 记录只作历史证据。

## 2026-11-07 后续：证据绑定当前AAB4，供应商字段仍未定稿

当前Android候选为4，SHA-256 `706958443d2bca24a8618ca4a1005238522aa989549708c7013394883663f00c`。只读重新解析releaseRuntimeClasspath，`/tmp/zhuangzi-aab4-privacy-dependencies.log`终态成功；从实包读出billing.properties=9.1.0，并比较14件base/root下properties与AAB2完全相同（`/tmp/zhuangzi-aab4-sdk-properties-compare.log`）。这将下表的版本来源衔接至4，但不以属性相同声称SDK字节、动态传输或服务端留存全部相同。

4在16KB专用模拟器已完成阅读／四音色及真正断网后的本地朗读；细节见`zhuangzi-android-local-qa-2026-11-07.md`。没有网络时可合成不等于联网时SDK／CDN无元数据处理。Billing9.1.0具体Data safety供应商披露与models域名实际留存仍待权威依据；本轮公开资料检索未获得更具体字段，未填最终隐私表或做新架构假设。iOS10保持原摘要，首版统计仍disabled。

## 2026-11-07 正式候选复核：SDK 与付款信息边界

本节基于签名 AAB2（SHA-256 `051f5fb6bdd70398dff5a2d79ace14026b6859ce3950e54ed3c14582d23f83b8`），不是早期 Debug APK。本轮仅执行本地只读分析与公开官方文档查阅，未启动手机、商店后台或上传。iOS对应本地候选仍为发行签名IPA10，SHA-256 `f7e052611ebefbff920d8fa148e9056c1a8a1e99748b772673a907a9096d6beb`。

- 当前 Release runtime 依赖以离线 Gradle report重新解析，`/tmp/zhuangzi-aab2-privacy-dependencies.log` 终态成功；没有编译新包或更换依赖。旧Debug依赖报告只保留为历史来源。
- 用官方 bundletool 从该AAB重新导出manifest，`/tmp/zhuangzi-aab2-privacy-manifest.xml` 与此前候选2检查逐字相同。Billing元数据为9.1.0，DataTransport组件仍在；直接读取AAB的六件properties核对下表中的transport／encoders版本，不只依赖源码声明。
- 同AAB生成的本地验证universal APK，经aapt2读取旧版backup_rules和现代data_extraction_rules；云备份与设备迁移均排除`zhuangzi-purchases.xml`。该APK为验证专用debug签名，资源检查不等于Play签名安装、真实恢复或换机行为通过。
- 实际入口 `ZhuangziApp → GooglePlayPurchaseController` 只向Billing提供应用context、商品、offer及商店purchase token确认；本地只缓存布尔权益。当前控制器没有银行卡／银行账户输入，也没有setObfuscatedAccountId／ProfileId、用户邮箱或自建验单／分析上传端点。只分析这条实际入口，不将另一套未接入仓库当作本产品。

商店问卷的本地填写依据（**尚未提交**）：

| 项目 | 当前已证实的边界 | 待办 |
| --- | --- | --- |
| 银行卡、银行账户等付款详情 | App不访问，交易由Google／Apple支付界面处理；Google付款例外有明确前提，不能直接套用到全部交易或SDK数据 | 实际表单按支付处理方式核对，不选App自行收集卡号 |
| App自行收集的使用统计 | 产品transport关闭，本机阅读／朗读偏好没有业务统计上传接线 | 不把此结论扩展为SDK／CDN完全不收集 |
| 购买状态／历史 | App通过商店API接收权益与商品状态；购买确认token仅交回Billing，本地权益缓存排除备份 | 与付款详情分开检查，仍须渠道订单／恢复验收 |
| SDK数据 | Release确实携带Billing及DataTransport，依赖存在不证明具体字段已发送，也不证明无发送 | Billing9.1.0的供应商数据说明与实际处理边界未最终核实 |
| 模型CDN | 固定声音资源下载可产生请求元数据；本地TTS不等于CDN无日志 | 核实models域名实际接收／留存／用途后才能完成两商店声明 |

官方依据于2026-11-07重新核对：[Google Data safety](https://support.google.com/googleplay/android-developer/answer/10787469?hl=en) 的支付、设备内处理与SDK章节，及 [Billing9.1.0发布说明](https://developer.android.com/google/play/billing/release-notes)。支付例外仅适用于App不接触、由支付服务按其条款直接取得的信息；不免除其它购买数据、SDK数据的核对。设备内处理不等于设备外短暂处理；主定义明确ephemeral数据仍需在表单响应中处理，不能只因“无持久日志”便自动忽略。具体选项以最终Console表单为准。

本轮公开网页阅读器只能读取[Billing SDK Index](https://play.google.com/sdks/details/com-android-billingclient-billing) 的iframe壳。随后只读获取同一公开页面的HTML（未使用Chrome或任何已登录会话），其启动元数据能确认Google Play Billing／Google／artifact身份及9.1.0字符串，但没有可读取的Data safety字段说明；没有执行网页脚本、调用未观察到的私有接口或凭数字字段猜语义。猜测的billing/privacy文档路径也不可读取。这是**供应商具体数据声明证据未取得**，不是供应商没有说明，更不是收集／不收集的结论。没有用其它App的自报标签代替本产品SDK依据，没有因此勾选“完全不收集”，也没有改最终隐私ready标记。

## 2026-11-07 本地补充：iOS required-reason 清单按实际 bundle 修复

Build9 归档仅有 App 根目录的 UserDefaults CA92.1；`Audio.framework` 与 `ZhuangziExperience.framework` 均没有自己的隐私清单。Apple 当前文档要求使用相关 API 的可执行文件／动态库所在 bundle 分别报告，不能依靠链接它的 App 清单替代。

| 实际 bundle | 已查明用途 | 原因 |
| --- | --- | --- |
| Zhuangzi.app | App 自身的阅读语言与偏好 | UserDefaults CA92.1（保留原声明） |
| ZhuangziExperience.framework | AppStorage、书签和逐故事已读状态，均为本 App 数据 | UserDefaults CA92.1 |
| Audio.framework | 音色、朗读位置等 App 内偏好 | UserDefaults CA92.1 |
| Audio.framework | TTSCache 按修改时间清理自身缓存；RemoteModelStore 检查自有模型分块文件大小；静态原生库随 Audio 链接，并对模型文件使用 stat/fstat | FileTimestamp C617.1 |
| Audio.framework | SherpaOnnxEngine 和 SynthesisScheduler 的 systemUptime 只用于两次 App 内事件之间的合成耗时；不传输原始开机时间 | SystemBootTime 35F9.1 |
| Audio.framework | RemoteModelManager.availableCapacity 检查下载所需空间，不足时取消传输并向用户显示存储不足；availableBytes 仅进入本机 Logger | DiskSpace E174.1 |

源码与 Build9 二进制相互核对：Audio 导入 stat/fstat、NSUserDefaults，objc selector 含 systemUptime；ZhuangziExperience 导入 NSUserDefaults。磁盘空间用途由 `RemoteModelManager.init → availableCapacity(at:) → hasCapacity` 的源码闭包确认，图工具未解析此闭包边，未将“无 caller”误判为未使用。不以字符串出现本身推断用途，也没有加入键盘、MDM、SDK wrapper 或分享给其他 App 的原因。

新增3项本地契约测试先红（缺两个framework资源／Audio未接资源），接线后通过。最终 App 的采集声明仍可能因 CDN 日志核对而变化，测试没有把 App 的 `NSPrivacyCollectedDataTypes=[]` 锁死为最终答案。框架本身没有新增收集或统计传输。后续候选归档验证及哈希以最新上线日志为准。

依据（2026-11-07 重新核对）：[Apple required-reason 规则](https://developer.apple.com/documentation/bundleresources/describing-use-of-required-reason-api)、[API 分类及允许原因](https://developer.apple.com/documentation/bundleresources/app-privacy-configuration/nsprivacyaccessedapitypes/nsprivacyaccessedapitype)。这只是 API 用途申报，不等于 App Store Connect 数据收集问卷已完成。

## 2026-11-07 更新（以下旧快照有变动时以本节为准）

- 发行方已明确批准首版暂缓产品使用统计。当前 product.json 的 transport=disabled、enabledByDefault=false；设置中的统计占位开关已移除。不再把选择统计平台或开通接收方作为首版依赖。
- 正式庄子产品、支持和隐私页面已部署；App Store Connect 已保存专属网址。iOS Build9 归档新增应用内入口，PrivacyInfo.xcprivacy 为不跟踪、无应用申报采集项、UserDefaults CA92.1。本机 MetricKit 仍无上传。这不是 Cloudflare 或商店 SDK 的最终数据行为结论。
- Apple 当前问卷定义“收集”为设备外可访问、超过实时请求服务所需时长的数据。本轮只查看后取消，未在尚未核实 CDN 请求日志留存时勾选“完全不收集”。网址已保存不等于隐私问卷已发布。
- Android 实际 Play v1 渠道安装已核验，但支付功能验收按用户指示延后；新图标尚未进入新 Android 分发包。另有上游原生依赖许可风险，见 `zhuangzi-native-license-audit-2026-11-07.md`；不据已上传首包推断许可证或最终隐私声明完整。

## Android Release候选2实际依赖与产物

当前依据为上方签名AAB2、Release runtime解析、实包properties、manifest及同包生成的验证APK资源。早期开发APK `9a4e05a44c144c68236d391a5eb696bcd79422002a6da7796ad7bdf8aa51c8e7` 和 `/tmp/zhuangzi-android-runtime-AB.log` 仅为旧快照，不再作为正式候选的唯一证据。

| 组件 | 已证实 | 不能据此声称 |
| --- | --- | --- |
| Play Billing 9.1.0 | core:purchases 实际接入，自动连接、查询商品和历史有效购买；没有应用账号，不传 obfuscatedAccountId/ProfileId | 没有用户账号不等于 Google 不处理交易数据；购买权威验收仍未完成 |
| Google DataTransport | Billing 依赖带入 transport-api 3.0.0、transport-runtime／backend-cct 3.1.8；Manifest 有 TransportBackendDiscovery、JobInfoSchedulerService 与 AlarmManagerSchedulerBroadcastReceiver | 不能凭依赖存在就宣布具体数据已发送，也不能凭没有 Firebase Analytics 就忽略这些组件；须核对 Billing 固定版本的数据行为与真实渠道运行 |
| Firebase encoders | 17.0.0、proto 16.0.0、json 18.0.0 为 transport 的传递依赖 | encoders 不是 Firebase Analytics 或 Crashlytics 的启用证明 |
| Play services | base 18.5.0、basement 18.9.0、tasks 18.2.0、location 19.0.0 由 Billing 依赖带入 | location 类库存在不是 App 已取得位置权限或已获取位置的证据 |
| Sherpa ONNX 1.13.4-noespeak1 | 庄子独立构建，实际AAB库摘要与构建记录一致；保留本地Melo，不把阅读正文交云TTS | 静态排除验证和原生许可不替代真实渠道合成／网络行为验收 |
| WorkManager 2.11.2 | AndroidX Startup 自动初始化；用于声音资源下载，模型放 no-backup 存储 | 后台任务存在不代表无需用户下载同意 |
| AndroidX Startup | WorkManager、EmojiCompat、ProcessLifecycle、ProfileInstaller 初始化项在 Manifest 可见 | 不能将初始化项数量当成数据采集 SDK 数量 |

当前AAB2实际manifest权限含 INTERNET、ACCESS_NETWORK_STATE、BILLING、WAKE_LOCK、RECEIVE_BOOT_COMPLETED、FOREGROUND_SERVICE及App私有动态receiver权限；未见定位、麦克风、联系人或广告ID权限。这不是“不会通过网络IP推断位置”或“没有SDK传输”的证明；动态网络行为尚未验收。

## 业务数据路径

| 路径 | 当前实现 | 待完成 |
| --- | --- | --- |
| 阅读、故事和书签 | 本地资源与阅读偏好；无业务上传端点接线 | 最终双平台产物、系统备份披露核对 |
| 声音准备 | 用户明确同意后，从 `https://models.rockhammerlabs.com/tts/melo-en/fp32-v1/` 下载固定资源；约 175 MB，支持分块校验 | CDN 请求元数据、日志留存与接收方披露；真机完整公网下载／续传验收，不能用本地暂存资源代替 |
| 英文朗读 | 手机本地合成；中文没有朗读 | 真实渠道安装后的完整功能回归 |
| iOS MetricKit | LocalMetricMonitor 保存最多 24 份本地轮转报告，排除备份；没有上传代码 | 最终 archive 与完整依赖／隐私清单复核；不把此处本地报告与 Apple 系统层诊断混为一谈 |
| 产品分析 | 发行方已批准首版暂缓；IPA10／AAB2内product.json均transport=disabled、enabledByDefault=false，原占位开关已移除 | 不再等待统计平台选择；SDK／CDN数据仍需另审，不可据此宣布整个App无数据处理 |
| 支付 | 商店商品与本地权益缓存；Android 购买缓存已排除系统备份和设备迁移 | Play／StoreKit 真实目录、购买、取消、恢复、退款和账户切换验收 |

没有选择“完全不收集任何数据”或填写最终 Data safety／App privacy。SDK 处理与开发者可访问数据需分开判断，不能从本地 TTS 推导整个应用无网络数据行为。

## 官方核对入口

- [Google Play 数据安全说明](https://support.google.com/googleplay/android-developer/answer/10787469)：包括 SDK 数据和支付服务条件，应根据最终实现逐项判断，不套用支付服务例外到其它诊断或分析行为。
- [Billing 固定版本发布说明](https://developer.android.com/google/play/billing/release-notes)：确认 9.1.0 是本轮解析版本；发布说明不是完整数据披露。
- [Billing 集成链路](https://developer.android.com/google/play/billing/integrate)：购买与权益交付、确认及恢复分别验收。
- [Android 备份规则](https://developer.android.com/identity/data/autobackup)：云备份与设备迁移规则分别配置。

下一步：浏览器允许操作后补齐商店配置；核实 CDN 实际日志留存与 SDK 数据边界，完成最终隐私问卷，再做渠道验收。首版统计已按用户决定暂缓，不再要求选择分析接收方。此清单不放行 release 门禁。
