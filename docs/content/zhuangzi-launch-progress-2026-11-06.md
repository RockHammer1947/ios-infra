# 庄子上线进度（2026-11-06）

## 2026-11-08 11:57：iOS Build 11 与原内购重新送审

- 发行方确认完成 Apple 账户验证，明确授权重新送审并自动发布。重新核对 1.0 关联 Build 11、原内购同单和自动发布选项，Apple 回执「已提交 2 个项目」。[审核单](https://appstoreconnect.apple.com/apps/6803124457/distribution/reviewsubmissions/details/bd19e93c-c636-4501-9c99-042b9548703c) 中两项均为「等待审核」。尚未公开，Android 未操作。

## 2026-11-08 10:33：iOS Build 11 真机阅读通过，恢复入口待账户验证

- iPhone 从 TestFlight 打开 Build 11，CoreDevice 读回同一安装构建。已观察正文和故事朗读、正文高亮、暂停／续播和切换后停止；原有全书权益仍有效。恢复购买触发 Apple 系统认证，交接本人；尚未重新送审。见 [Build 11 验收](zhuangzi-ios-ui-polish-2026-11-08.md)。

## 2026-11-08 01:23：iOS Build 11 内测可用，联合审核草稿就绪

- 界面、首次语音授权及播放回归通过；Apple 实读 Build 11 已处理、在 Internal Testers。iOS 1.0 已换为 Build 11，原内购同单，仍设审核通过后自动发布。尚未安装本版到 iPhone 或重新送审，镜像需要本机认证。证据、发行包和截图见 [Build 11 验收](zhuangzi-ios-ui-polish-2026-11-08.md)。

## 2026-11-08：按授权取消 iOS Build 10 审核，进入 UI 打磨

- App Store Connect 旧审核单 `f3c09682-80f0-4f60-a225-86cf47487c33` 已取消，00:28 读回审核单及 App 版本、Full Zhuangzi 三处「已移除」。没有删除商品、变更价格地区、公开发布或动 Android。

## 2026-11-07 23:13：iOS Build 10 与首次内购已送审

- 发行方确认 TestFlight 恢复购买成功，并明确要求送审和自动发布。App Store Connect 保存并重新读回自动发布；销售范围 174/175，唯一排除中国大陆。
- Build 10 和 Full Zhuangzi 同单提交，Apple 回执「已提交 2 个项目」，审核详情两项均「等待审核」。审核通过后自动上线，当前未公开。未发起新测试订单或操作 Android。见 [App Store 首发记录](zhuangzi-app-store-production-2026-11-07.md)。

## 2026-11-07 22:32：iOS 隐私标签已发布，联合审核草稿两项齐备

- 发行方确认后发布已保存的 App 隐私答复。重新读回原单一数据类型和用途，发布按钮消失；原隐私前置阻断解除。
- 将 iOS 1.0（Build 10）添加到已有的 Full Zhuangzi 审核草稿。实际显示「可供审核」和「准备提交项目 (2)」，版本仍为手动发布。未点击正式送审或上线；真机交易与恢复未获得新验收证据，Android 未改。见 [App Store 首发记录](zhuangzi-app-store-production-2026-11-07.md)。

## 2026-11-07：iOS 首发恢复，Build 10 已关联，未送审

- App Store Connect 读回 iOS 1.0 保存 Build 10 与「手动发布」；174/175 个市场，唯一排除中国大陆。发行方已确认的内容版权项补齐，$5.99 非消耗型内购 Full Zhuangzi 已加入 iOS 审核草稿，尚未发送。
- Apple 隐私标签按 Cloudflare 可能留存的连接安全信息保存「其他数据」草稿，仅用于 App 功能，不追踪。Apple 复查只剩标签发布是版本入草稿的后台阻断。待发行方确认后再发布标签、关联版本，不公开 App。
- iPhone 系统实读仍是 TestFlight Build 10。已有权益和恢复入口触发验证已知，验证后的恢复结果和无扣费新购／取消未核实。17 项产品契约测试和候选包校验通过；没有重建、重新上传或改动 Android。见 [App Store 首发记录](zhuangzi-app-store-production-2026-11-07.md)。

## 2026-11-07：Android 5 通过真机恢复并已送审

- 用户在 Pixel 8 的 Play 商店点更新；17:51（UTC+8）实读 `com.rockhammerlabs.zhuangzi`、`versionCode=5`、`com.android.vending`，未卸载或清数据。版本 5 冷启动和同安装 Restore Purchases 通过，显示全书已恢复，试读仍 `1/3`。未发起新订单；原零扣费购买、取消和朗读证据仍为 4。
- 对两个已签名 AAB 使用各自 R8 映射还原 Billing 控制器与两个回调，归一化的 560 行指令／字段相同。结合本版恢复结果，Android 专属送审校验通过；17 项产品契约测试通过。
- 复核 177 个定位选项、唯一排除中国大陆及自管式发布关闭；按授权送交正式版 1.0.0（5）与 12 项更改。17:58（UTC+8）发布概览读回「正在审核中的更改」。审核通过将自动上线，当前未公开。iOS 未改；见 [Play 首发记录](zhuangzi-google-play-production-2026-11-07.md)。

## 2026-11-07：Android 5 正式配置齐备，进入内测实包验收

- 只读核实模型 R2 桶访问日志关闭，Cloudflare 账号无 Logpush 任务、域未订阅；未改设置、未读取原始请求。保存 Android Data safety 最终答卷，披露 Play 交易记录、Billing 技术诊断和可选语音下载连接信息；阅读、书签与本机合成不报作上传，首版产品统计保持关闭。
- Play 11 项声明处理完毕。IARC 读回北美 Teen、PEGI 12；目标受众 18+，应用级交易者身份继承。仅生成三个审核用一次性全书码，存私有审核说明，不消费或公开。支持资料在确认框内二次「保存并发布」后才真正持久化，信息中心解锁生产任务。
- `5 (1.0.0)` 已保存至生产发布概览，快速检查通过、仅缺原生调试符号的非阻断警告，未点正式送审。发行方已确认审核通过自动上线，再次读回全球除中国大陆范围不变。
- 同一 AAB5 从已有内容库加入原内部测试轨道 `4700913100543038830` release `3`，15:23（UTC+8）读回已面向内测人员发布。Pixel 8 最后实读 `com.android.vending` 版本 4；远程更新的 Google 系统 Passkey 超时，已在真机打开庄子 Play 详情等用户点更新。不卸载、不清数据、不发起购买。
- 原双平台 `--release` 仍因 iOS/整体草稿拒绝。新增 Play 专属 `--release --release-platform google-play`，要求对应的完整声明、审核访问、地区、授权、实机版号/安装来源/恢复及 AAB 实际摘要，仍不能把旧渠道证据当成 5。17 项产品契约测试通过。见 [Play 首发准备](zhuangzi-google-play-production-2026-11-07.md)。

## 2026-11-07：Android 5 正式草稿和地区已保存，尚未送审

- 在独立 Chrome 窗口核对 Google Play 应用 `4975742349585866787` 与包名 `com.rockhammerlabs.zhuangzi`，上传 `zhuangzi-1.0.0-5-ecc91be3.aab`。生产轨道 `4698348711543669355`、发布草稿 `1`，重进读回 `5 (1.0.0)`、ReTrace 映射已附及英文版本说明。Play 预估新安装 11.7 MB（不是 44.1 MB AAB 或另下 175 MB 声音资源）。现有内测／真机证据仍绑定版本 4，未重建或上传旧包。
- 生产地区从 0 保存为 176 个单列市场加「其他国家/地区」。刷新后「已定位 (177)」含香港、澳门、台湾；「未定位 (1)」唯一为中国（大陆）。发布概览列为待送审变更，不是公开分发。
- 保存隐私政策、无广告、无广告 ID、非政府、无金融产品、无健康功能六项声明；另保存图书与工具书分类、已公开的支持邮箱和庄子支持页。英文默认商品详情原为草稿，导致发布预览误看成无完整说明；「下一步 → 保存」进入发布概览后，完整说明错误消失。按来源只标注 `icon-512.png` 和置顶图为 AI 生成，未重传、重排或把七张实拍模拟器截图标为生成素材。
- 已在 Play 保存数据安全草稿：有应披露数据、传输加密、不提供应用账号创建或外部账号登录；列入交易记录（收集、可选、非临时、用于应用功能）及诊断信息。诊断的处理细项、CDN 日志及可能涉及的其他类别未定稿。当前 Wrangler 官方只读查询能读桶元数据，不返回 Data Access Logs；账户和域 Logpush 均 HTTP 403，Cloudflare 网页需登录。未增加权限、未改日志、未读取原始请求。
- Play App content 仍待 5 项：登录详细信息、IARC 内容分级、目标受众、数据安全、应用级交易者身份。目标受众表单明确先要登录详细信息。控制台明确审核员不会自费购买或使用试用；官方促销码允许早期审核用途，但进入创建前要求接受促销条款，未接受或创建。内容分级也需 IARC 条款确认；交易者身份默认继承账号，未保存应用级声明。待发行方逐项确认，不能填「没有任何限制」。
- Play 实际拒绝为首发开启自管式发布，维持关闭；审核通过会按所选范围自动上线，待明确接受该后果。生产预览最后实读仅一个应用设置未完成错误和一个缺原生调试符号警告，「将应用送审」未启用。**未送审或上线**，未操作 iOS。后续工作见 `zhuangzi-google-play-production-2026-11-07.md`。

## 2026-11-07：Android 5 购买提示修正，正式发布待保存草稿

- 用户要求本轮只推进 Android，按 Google Play 全球暂不含中国大陆准备送审。iOS 暂缓；未操作 Apple 控制台、iPhone 或 iOS 构建。
- 阅读页和设置页的购买区统一显示中英文用户提示。取消后可以再试，恢复成功说明全书已解锁，失败／未找到购买等状态给出对应下一步。移除内部枚举，TalkBack 可读状态变化；权益、支付、定价和三章试读逻辑不变。
- 候选 `1.0.0 (5)` 已独立签名：`artifacts/zhuangzi/releases/1.0.0-5/zhuangzi-1.0.0-5-ecc91be3.aab`，44,051,718 bytes，SHA-256 `ecc91be32369f8ab1571cc7acdcb143c83030a0359d3ab12a737050d6cc8f9f1`。对应 `mapping-ecc91be3.txt`。同版较早的 `7be71525` 不是上传候选。12 项庄子单测与 6 项支付单测通过，Release lint、R8 JNI 门禁、bundletool、独立签名及 16 KB 包配置验证通过；16 件原生库与 14 件 SDK 版本记录和内测 4 字节一致。未声称 5 已通过 Play 真机验收。
- 实际发行依赖确认 Billing 9.1.0 诊断传输链路；更新 Android 隐私提示，不启用产品使用统计。Cloudflare 只读确认模型自定义域对应的 R2 桶、HTTPS 和最低 TLS 1.2；没有读到实际请求日志开关。问卷依据、未确认字段、审核访问说明和发布说明见 `zhuangzi-google-play-production-2026-11-07.md`。
- 已从正确应用读回既有英文商品详情草稿；共享 Chrome 切到其他应用并失去控制连接，停止点击。未上传版本 5、未写入生产地区或数据安全答卷、未送审。内测最后核实为 4；生产草稿读回与数据安全最终确认均仍为待办。

## 2026-11-07：Android 4 通过 Play 真机内测，iOS Build 10 已在 TestFlight 可用

- 用户已明确开放庄子商店及真机操作，替代下文仅本地工作的历史限制。候选摘要再次核对，无需重建。iPhone 实读为庄子 1.0.0(9)，Pixel 8 实读为 1.0.0(1) 且安装来源 `com.android.vending`，均非本次待验收构建。
- iOS 使用既有 Apple 团队及 `/tmp/zhuangzi-appstore-10-local.xcarchive` 正常分发上传。`/tmp/zhuangzi-appstore-10-upload.log` 于 10:35:33 本地时间明确 `Upload succeeded`／`EXPORT SUCCEEDED`、退出 0；Apple 返回包进入处理。上传由 Xcode 重新导出签名，不能将本地导出 IPA 摘要当成实际上传文件摘要。待回读 TestFlight 构建状态和测试组；未关联正式送审。
- Google Play 在庄子应用 `4975742349585866787` 的内部测试轨道 `4700913100543038830` 建立更新（Console release ID `2`，不是 Android versionCode 2）。Play 接收 `zhuangzi-1.0.0-4-70695844.aab` 并读回 `4 (1.0.0)`、ReTrace 映射已附、仅一条缺原生调试符号的非阻断警告。10:58 读回轨道有效、最新版 4、已面向内部测试人员发布、尚未审核；不等于公开上架或设备已更新。
- Google Play 英文默认商品详情已保存为草稿，刷新读回鲲鹏 `icon-512.png`、1024×500 置顶图、7 张 1080×1920 手机截图、说明文案及禁用的保存按钮。批量上传完成顺序不同于选档排序；仅解除错序图的商品详情关联，再从已有资源逐张按 3–7 追加，不删素材库、不重新上传。最终 1–7 顺序实读正确，未点下一步／正式送审。
- App Store Connect 专属标签刷新后跳到 Apple 登录页，原测试列表的缓存不代表 Build 10 的当前处理状态。用户回复已登录，但目前能绑定的旧标签或独立连接仍跳登录页，已请求将真实已登录的庄子标签置前或直接 @。Pixel 8 可连接、未锁屏，但庄子标签被关闭并回到另一应用内测页后停止手机点击，未改其他应用、未卸载、未触发购买。
- iPhone 后续 `devicectl` 实读 1.0.0(10)，真机 TestFlight「正在测试」的庄子行也显示 1.0.0(10)／打开，点击从 TestFlight 正常进入。早先的安装失败弹窗与当前已装状态并存，以实际 Build 身份与成功打开为准，不重复上传或重装。逍遥游英文正文朗读进度和文字高亮可见推进，暂停、原位恢复、切换 Reflection 后停止均已观察；未清缓存测试首次下载，也未测飞行模式。
- Build 10 Settings 已显示 `Full book unlocked`；未把已有权益当成此轮新购买。点击 Restore Purchases 触发 Apple 系统账户验证；用户选择先跳过恢复并稍后处理 iOS，未输入凭据、清理现有数据或发起真实支付。
- Pixel 8 空闲后从正确庄子内测链接原位更新，11:41:25 实读 `versionCode=4`、`versionName=1.0.0`、installer/initiating=`com.android.vending`、非调试，未卸载或清数据。Play 内打开正常、鲲鹏图标可见、三章试读与「US$5.99」实时商品和 Restore Purchases 均显示；选择逍遥游进入正文。首次 Listen 弹出约 175 MB 的下载同意，默认网络为 Wi‑Fi NOT_METERED；同意后 0% → 14% → 34% → 自动播放，无二次点击。设备 AudioTrack 实读庄子进程 `state:started`／`CONTENT_TYPE_SPEECH`／`mutedState:none`；进度、文字高亮、暂停、继续、停止后清高亮均观察。当前真机未强停重试或断网；16KB 模拟器的断网验收另记。
- Play 交易页实读正确商品 `Full Zhuangzi`、US$5.99、测试卡一律批准及「不会收取任何费用」。第一次取消后仍可购买、未解锁齐物论、剩余免费选择仍 2；第二次无扣费确认后，未消耗第二个免费名额即打开齐物论，设置实读 `Full book unlocked`／`Free chapters chosen: 1/3`。同安装 Restore Purchases 返回 `Restored` 并保留权益；当前控制器从 Play `queryPurchasesAsync(INAPP)` 核对相同商品的 `PURCHASED` 状态。这不是独立商家后台订单/acknowledgement 审计或清洁重装恢复。取消／恢复露出 `Store status: PurchaseCancelled`／`Restored` 枚举，定位 `FullBookReader.kt` 的 `FullBookPurchase` 状态文案；未为文案重建候选。
- 两平台均未提交正式审核。Android 隐私问卷、正式版发布配置／门禁尚未齐备；iOS 依用户安排暂缓网页与交易验收。保持首版使用统计关闭，不根据商店测试推断 SDK／CDN 无数据处理。

## NAS解锁后的依赖复核：第3轮无进展，目标标记blocked

- 前两轮均为同一条件无进展，本轮仍未收到恢复庄子商店／真机操作的明确答复。自动goal续推不是用户撤销只做本地工作的限制，也不等于异步授权问题已回答。
- 重新读取实际本地状态：store仍draft、manual、首发100、除CHN；Android4／iOS10 uploaded及submitted仍false，隐私未定稿。两件候选及7图ZIP的文件大小仍与已验证记录一致。没有访问远程后台、操作手机或刷新任何凭据，不能声称远程状态已更新。
- 自有模拟器、构建和测试均已终态，没有确认存活的上传任务可verified wait。授权范围内的关键本地准备、元数据修正、公开资料核对均已完成或穷尽；没有通过重建、猜填隐私或绕过store门禁代替渠道步骤。
- 已达到恢复后的连续3轮同一依赖且无安全关键路径替代的阈值，本轮将整个“上传，推进正式版发布”目标标记blocked，而非complete或paused。保留Android4／iOS10及全部素材／草稿；不重复发问题、不继续自动空转。恢复条件：用户明确允许庄子商店操作，先读回Connect／Play当前状态再上传；真机可另行开放，最终送审仍需渠道验收与隐私证据。

## NAS解锁后的依赖复核：第2轮无进展

- 上轮为第1次同一依赖无进展。本轮仍未收到恢复庄子商店／真机操作的明确答复；自动goal续推不撤销用户只做本地工作的限制，不重复发送授权问题。
- 读取最新listing仍为draft-partially-uploaded，Android4／iOS10的uploaded及submitted为false、隐私未定稿。AAB4（44,049,518 bytes）、IPA10（12,811,425 bytes）及截图ZIP（1,760,842 bytes）仍在；只是本地状态复核，未声称远程控制台已重新查验。
- 既有构建／测试／上传无确认存活的任务可等待，剩余实际动作仍需商店窗口、渠道设备及SDK／CDN权威数据依据；没有用重建／重复测试／猜填声明制造进展。此为第2轮无进展，目标保持active，未达到新的连续3轮blocked阈值；未上传或送审。

## NAS解锁后的依赖复核：第1轮无进展

- 上轮修正Google首发草稿／遗漏校验并通过14项产品测试，属于实际进展，本轮从新的无进展审计开始，不沿用旧blocked计数。
- 尚未收到恢复庄子Chrome／真机操作的明确答复；自动goal续推不是授权，已发的范围问题仍待答，不重复请求。只读回看：商店仍draft、manual、首发100、除CHN；Android4和iOS10的本地uploaded／submitted仍false，候选文件实际SHA与已验证记录相同。不是重新核实了远程后台。
- 依赖报告任务已终态成功，自有模拟器／测试／构建已在上轮结束，没有确认存活的上传或构建可以作为verified wait。Billing字段和CDN实际留存、渠道安装／购买／恢复仍未证实，不能靠再跑本地测试、猜填隐私表或改ready完成发布。
- 本轮没有新的安全关键路径可推进，未打开Chrome／手机、未上传、未创建新候选。此为第1轮同一依赖无进展，目标保持active，不标complete／paused／blocked；下一步仍是用户释放商店窗口后先读回既有远程状态，再上传最终候选。

## 2026-11-07 续推：修正不适用的 Google 首发灰度草稿，包保持冻结

- 上轮NAS恢复／独立16KB模拟器／发行包JNI修复与7张截图属于实质进展，旧blocked计数不沿用。本轮仍未收到恢复共享Chrome／真机操作的确认，不把自动goal续推视为撤销“先只做本地工作”。已发一次明确的可接管范围询问（商店和真机／仅商店／仍仅本地），等待实际回答；accepted不是授权。没有上传或启动浏览器／手机。
- 读取当前store.json发现仍写`googleInitialRolloutPercent:10`，既有校验器根本未校验此字段。Google当前官方6346149和9859348再次明确：百分比灰度仅适用于更新，首次生产发布覆盖选定地区的符合条件用户。新增两项回归先红（6个失败断言），修正庄子本地草稿为100，并在校验器拒绝10／50／0／101／布尔值；完整14项产品契约检查通过。100只表达已选地区的全部符合条件用户，不是在首发UI寻找百分比输入框。
- 保留既有手动发布草稿、全球除CHN、价格、Family Sharing关闭和store draft，没有扩大地区或改远程开关。Apple最后观察的automatic与本地manual仍需恢复控制台后对齐，未擅自改任一端。严格送审仍因store not ready拒绝；候选检查通过不是已送审。
- 本次仅商店发布元数据和校验器变动，不重建或重签已验证安装包。Android4 SHA仍`706958443d2bca24a8618ca4a1005238522aa989549708c7013394883663f00c`，iOS10仍`f7e052611ebefbff920d8fa148e9056c1a8a1e99748b772673a907a9096d6beb`。AAB4确实保留构建时Store/store.json旧draft（10）；它不是控制台发布动作，后续实际发布依据当前本地计划和控制台读回，不能据包内历史draft填写首发灰度。此前package-audit的源码一致性是构建／上一轮校验时快照，不冒称修改元数据后全目录仍逐字相同；IPA10未见store.json条目。
- 另将隐私依赖证据绑定最终AAB4：离线releaseRuntimeClasspath解析终态成功，实包billing.properties=9.1.0；14件base/root下properties与AAB2字节相同。只是版本元数据一致，不据此推断整个SDK字节／网络行为相同或不采集。Billing具体供应商数据披露与models域名实际留存仍未核实，未勾选完全不收集。
- 红／绿／严格门禁日志为`/tmp/zhuangzi-first-release-policy-{red,green,strict-gate}.log`，依赖与属性比较为`/tmp/zhuangzi-aab4-{privacy-dependencies,sdk-properties-compare}.log`。本轮修正实际发布计划及遗漏校验，属于进展，目标保持active；没有活上传或构建可等待，也不把目标标complete。

## 2026-11-07：用户授权恢复 NAS 镜像，本地模拟器验收恢复推进

- 用户明确允许从NAS恢复系统镜像、创建庄子专用模拟器，并继续本地测试和商店截图；随后将原goal重新设为active。本节取代下方历史blocked依赖状态，不扩大为Chrome／真机可接管窗口。
- NAS权威清单`ColdArchive-20261029-072558/manifests/android-api37-image.json`摘要`6e5fcd2c56bc91cbdf222475e40bd0996821d82c110ea3427c5bec6956977e00`。只恢复API37系统镜像33文件／3,096,814,536 bytes，全部逐文件SHA-256及大小一致；独占staging、校验后原子禁止覆盖rename至SDK原路径。未恢复常道／Lingather AVD、用户数据或任何其它归档，未重新下载镜像。
- 新建`Zhuangzi_API37_16K`，只绑定`emulator-5582`，独立userdata；实际boot_completed=1，`getconf PAGESIZE=16384`，1080×1920／420dpi截图视口。headless启动，不占用共享Chrome或物理手机；所有ADB都显式`-s emulator-5582`，不用全设备connectedAndroidTest。avdmanager缺少镜像devices.xml的警告保留，启动成功而非据警告重装镜像。
- Debug安装与5项内容／UI测试通过：全33篇／79故事，任意三篇免费、第四篇门禁及恢复入口、四音色选项、无模型/运营图、备份排除购买缓存。Native测试从公开模型域下载完整资源，实际合成／播放、暂停恢复／文字进度通过；另外四音色实际合成与预览替换阅读测试通过。日志`/tmp/zhuangzi-emulator-5582-assets-ui.log`、`-native.log`、`-four-voices.log`。这些均是本地Debug验证，不是Play购买／真机验收。
- 从不可变AAB2生成的本地验证APK实际安装（原R8，code2，非debuggable，仅Android Debug验证签名）。首次UI同意取消／再次同意、公开下载进度已观察；下载完成初始化引擎时真实SIGABRT。崩溃`JNI DETECTED ERROR … fid == null`，待处理异常为找不到`OfflineTtsModelConfig`类型，因`OfflineTtsConfig.model`及嵌套配置被R8改名；最终mapping证实model→a、ModelConfig→av0，不能把Debug原生通过当发行包通过。证据`/tmp/zhuangzi-aab2-release-native-crash.log`、`/tmp/zhuangzi-emulator-5582-release-ui-independent.log`及版本化2目录的`mapping-before-jni-fix.txt`。AAB2保留但不得上传。
- Debug AndroidJUnitRunner直接套R8包先遇到`kotlin.jvm.internal.Intrinsics`不存在，是测试工具依赖未经混淆类造成的启动失败，与后面的真实JNI故障分开记录。现新增纯Android平台API、自包含Java instrumentation，不依赖目标私有类／AndroidX／Kotlin，显式emulator opt-in才允许运行；不会注入权益或假UI。
- 原始截图同时发现深色阅读背景继承浅色Material角色、状态栏黑图标。对比度回归先红：未选导航仅1.917:1；改用完整深色角色和固定深色SystemBarStyle后8项JVM单测通过，按钮／导航4.5:1门槛通过。原布局和内容不变。
- 已加TTS专属JNI keep规则及最终R8 mapping门禁，保留应用压缩。门禁以真实旧mapping负例拒绝；R8未改名字段可不列identity行，已修正初版检查器的误判，不为满足检查器关闭压缩。3为中间修复候选，最终4又修正多行标题行距；4 AAB SHA-256 `706958443d2bca24a8618ca4a1005238522aa989549708c7013394883663f00c`，44,049,518 bytes，8项JVM／32项庄子Python通过，独立签名及包检查通过。
- 最终4的同AAB R8验证APK实际通过阅读／故事展开／智慧／书签／长许可、朗读暂停恢复及层切换停止。四种预览逐项由AudioManager确认实际播放后才停止；另关闭本模拟器Wi-Fi／流量，应用内确认无active default network后才开始朗读，离线流程通过并恢复网络。仅本地验证签名／arm64 16KB模拟器，不是Play签名、真实付款或其它ABI运行。
- 公共下载首用同意／取消／进度及首块8MiB哈希后跨进程中断恢复的实测绑定候选3；最终4沿用同一完整未改模型。分别记录，不将resume流程误写成再次首装。恢复过程及2的真实崩溃均保留证据，不以最后一次绿色覆盖失败历史。
- 采集最终4真实Android原图并用AppScreen独立headless项目排出7张1080×1920深绿／香槟金运营图。最终RGB无alpha，机械去闲置通道并逐像素比对相同；ZIP `artifacts/appscreen/zhuangzi-android-v4-en-rgb.zip`，SHA-256 `1a12b1ebff0f917afb14e24caa16345ff37d8d18b8e75c473225845c83b15c93`。逐张目视、尺寸／通道／ZIP检查通过；不是AI UI／iPhone改名图，也未上传Play。
- 完整结果和下个可执行动作见`zhuangzi-android-local-qa-2026-11-07.md`。本轮未访问共享Chrome或物理手机、未上传／送审，iOS候选10不变、store仍draft。下一步需要商店／真机可接管窗口，先读远程状态，再上传最终4并做渠道购买／恢复和剩余隐私资料。此轮有实质进展，不算旧blocked重复；不将整个发布目标标complete。
- 收尾已退出自有模拟器demo模式、恢复Wi-Fi／流量原值，并只关闭emulator-5582（终态0）；AVD／声音资源保留，无后台测试任务仍在运行。严格送审仍按预期拒绝store not ready，日志和最终包／截图摘要均已归档。

## 续推依赖复核：第3轮无进展，目标标记blocked

- 前两轮分别明确为第1／2次同一依赖无进展。本轮仍无恢复模拟器或重开商店／真机操作的用户确认，不将自动续推视为授权。读取最新本地状态后：store仍draft，iOS10／Android2的uploaded、runtimeVerified、submitted仍false，两件候选产物均存在；系统镜像原路径及庄子专用AVD仍不存在。
- 重新执行严格送审检查，日志/tmp/zhuangzi-blocked-third-gate.log明确拒绝`zhuangzi store spec is not ready`。这是预期的未完成证据，不改ready绕过。没有仍在运行的自有上传／归档任务可供verified wait；也没有新安全关键路径可以在现有限制下完成。
- 连续三轮同一外部／授权依赖且处于实际停滞，达到blocked审计阈值；本轮将整个“上传，推进正式版发布”目标标记blocked，而不是complete或擅自paused。保留原目标和全部构建／素材／商店草稿，不反复重建或请求同一确认，不声称已上传／已测／已送审。
- 恢复路径：用户允许从NAS恢复API37 16KB镜像并创建庄子专用AVD，可先继续本地运行／Android截图；或用户释放相应商店／真机操作窗口后先读回远程状态，再继续上传／渠道验收及最终送审。无论哪条路径，CDN／SDK数据边界及完整渠道验收都仍需完成。用户恢复目标后重新开始blocked审计，不沿用这三轮计数。

## 续推依赖复核：第2轮无进展

- 前一轮为第1次无进展，本轮仍未收到恢复镜像／新建专用模拟器或恢复商店／真机操作的用户确认。自动goal续推不撤销用户“先做本地工作”的限制，也不是归档恢复许可。
- 重新读取实际store／listing与文件状态：store仍draft；iOS10（12,811,425 bytes）与Android2（44,040,855 bytes）产物仍在，uploaded／runtimeVerified／submitted均false；系统镜像原路径和庄子AVD仍不存在。未触碰Chrome、手机、凭据刷新或NAS恢复，没有新构建／上传任务可以轮询。
- 当前缺项与上一轮相同，没有新的安全关键路径替代，不重复制作素材／改文案／运行旧测试充作进展，不重复发送待答授权问题。此为第二轮无进展，目标保持active，未达到连续三轮blocked阈值，未提交审核或标完成。

## 续推依赖复核：第1轮无进展（不是活任务等待）

- 上轮完成最终候选SDK／备份范围核对和专用模拟器替代路线查证，属于实际进展。本轮没有收到新的用户答复：先只做本地的要求仍有效，恢复API37系统镜像／新建庄子AVD的具体问题仍未获授权；没有把goal自动续推当作同意。
- 只读复核store仍draft，iOS10与Android2均localCandidateUploaded=false、runtimeVerified=false、submittedForReview=false；系统镜像原路径和庄子专用AVD仍不存在。本机已有构建、导出、依赖报告均已终态，没有可轮询的活上传或构建；未重跑构建来制造进展。
- 进一步穷尽独立于Chrome的CDN只读替代：连接工具没有对应Cloudflare模型bucket／日志配置接口；项目已有Wrangler链路，但仅检查本机标准OAuth配置的存在／期限／scope，未输出token、未刷新或重新登录。现缓存按本机时钟已过期，声明scope也未列HTTP日志管理；当前进程无Cloudflare API token环境变量。没有请求生产API、改CDN设置或读取日志内容；不能据此推断Cloudflare实际留存或模型服务故障。
- 现有权限下不能安全完成下一项关键路径：需要用户允许恢复专用模拟器以继续本地运行／Android截图，或释放商店与真机操作窗口以做渠道验收；CDN／SDK最终数据边界仍需权威配置／供应商依据。没有伪造截图、猜填不收集、跳过store门禁或介入其它会话。
- 本轮属第一次依赖不变且无完成项的复核，目标保持active；尚未到连续三轮blocked阈值，不标complete／paused，也不声称任务在后台仍运行。已发的恢复授权问题保留，不重复发送相同问题。

## 2026-11-07：隐私核对绑定正式候选，不再只用早期Debug包

- 上轮新增Play置顶图是实际进展。本轮按“先做本地工作”继续核对正式产物与公开官方材料；未访问Chrome／手机／已登录商店，没有上传或新建构建。
- 对当前Release runtime做离线Gradle解析，任务终态成功，记录/tmp/zhuangzi-aab2-privacy-dependencies.log。从签名AAB2重新dump manifest与此前候选manifest逐字一致；直接读取transport／encoders的六件properties核对版本，不将Debug依赖树作为最终包唯一依据。Billing9.1.0／DataTransport仍在，位置信息类库的依赖存在不证明已获取位置。
- 对同AAB生成的验证APK重新用aapt2读实际两件备份XML，云备份／设备迁移均排除zhuangzi-purchases.xml。明示该APK是本地验证签名，不是渠道购买或换机验收。最终manifest中没有定位／麦克风／联系人／广告ID权限；未由此推出SDK无网络请求或无IP处理。
- 顺实际ZhuangziApp入口复核GooglePlayPurchaseController：本地缓存布尔权益，购买token用于Billing确认，无银行卡输入／邮箱／obfuscatedAccountId／自建分析验单端点。候选IPA10与AAB2实包product.json统计均disabled，包摘要保持原值。没有因此声称所有SDK不采集数据。
- 重新核对Google Data safety当前设备内处理、SDK、短暂处理和支付服务条款：支付信息例外有明确边界，不推广成整个App完全不收集。SDK Index普通阅读器只见iframe；同一公开HTML可读到供应商／artifact身份，但没有取得具体Data safety声明，未执行私有接口或用其它App标签猜填。具体证据与待答项已更新zhuangzi-privacy-inventory-2026-11-06.md，并移除旧表仍写统计unconfigured的矛盾行。
- 尚需供应商具体数据边界及models域名实际日志留存／用途核对，然后才完成商店隐私表。真实渠道下载／播放／支付／恢复、Android截图、剩余后台资料和送审仍须允许操作商店／设备的窗口；无活构建或上传可等待。严格store仍draft，不标目标完成。本轮增加了最终产物范围的实际核对证据，目标保持active，不算无进展复述。
- 同步纠正zhuangzi-release-gates.md旧v1证据的路径歧义：非版本化Gradle输出已是AAB2（实际hash再次核对），首包路径只作历史；当前上传候选明确使用版本化2／10及各自摘要，避免下一轮误认上传版本。
- 为不占用真机／Chrome寻找本地替代：按用户归档规则先检查NAS，当前已挂载，API37 16KB arm64系统镜像清单SHA与索引一致（6e5fcd2c…）；33文件、3,096,814,536 bytes，约2.88GiB，原路径不存在、仅归档说明在，拟用Zhuangzi_API37_16K新名无冲突，本机模拟器程序仍在。这里只核对清单／位置，未复制／校验全部镜像内容或运行。
- 已具体请求允许恢复该系统镜像并创建庄子专用AVD；不复用／恢复常道或Lingather用户数据、不重下载镜像、不从SMB直接运行，也不替代真实Play交易。此刻尚未收到用户答复，工具accepted仅表示问题已送达，不是恢复授权。若获准，复制前重新检查源清单／目标冲突，逐文件摘要校验后才创建／启动；如不获准则继续保持手机／Chrome不动。

## 2026-11-07：本地补齐 Google Play 置顶图，未冒用 iPhone 截图

- 上轮是iOS10归档／本地发行签名导出的实际进展。本轮仍按用户“先做本地工作”，未打开Chrome、操作手机、安装、上传或送审。现有截图检索只找到明确来源的iPhone原图／运营图，未找到可确认来源的Android界面截图；没有把它们改名充数，也没有恢复NAS模拟器或重下载归档镜像。
- 按Google官方当前预览资源要求，补Play缺失的1024×500置顶图。采用内置imagegen，以已选B「鲲鹏化境」为风格参考，制作黑金／深墨绿的横幅，英文仅为已批准名称与subtitle；没有另造Logo、展示虚构UI、价格或排名。imagegen／huashu-gpt-image影响的是留白、书封式材质与实际规格检查，未沿用其默认中文图片文字。
- 最终文件Products/Zhuangzi/Store/Artwork/GooglePlay/feature-graphic-en-US-v1.png，SHA-256 250613f76e47445e350b1cead5405645fed8230995aa7f81a33d10641f12fbe8；源图／参考B原图／最终图的hash与元数据JSON一致。1794×876生成源图保留在Sources，sips按长边等比缩小并取整为1024×500。首次元数据检查误设源／目标整数比例必须完全一致而失败，已纠正为检验实际规范尺寸与等比取整高度；没有把失败隐藏成通过或重新生图碰运气。
- 最终PNG实际为24-bit RGB、无alpha，按最终尺寸目测文字无截断；本机Vision OCR严格读回Zhuangzi、Taoist Stories、Read & Listen to Chuang Tzu三行。完整提示词、工具路径和机械导出命令在GooglePlay/README.md，制作记录明确非App screenshot。没有使用付费CLI/API fallback。
- listing只新增本地置顶图路径／摘要及featureGraphicUploaded=false，不声称控制台已保存。既有AAB2和IPA10解包均无Artwork／feature-graphic／Concepts；未重建安装包，候选验证仍通过。未替换已上传的iOS商店截图或现有App图标，未部署官网。
- 当前还需真实Android截图、商店最终资料／隐私与CDN留存核对、双平台渠道下载／播放／交易恢复验收及最终送审。当前仅完成本地置顶素材，不将整个目标缩为素材交付或标complete；本轮有实际新增发布资产，目标保持active。

## 2026-11-07：iOS 隐私与许可补齐；Build10 发行签名 IPA 仅本地导出

- 沿用用户“暂时不能，先做本地工作”，没有打开Chrome、操作手机、安装、上传或提交审核。上轮Android2是实际进展，本轮继续解决发布关键材料，不沿用旧blocked计数。
- 检查Build9真实所有嵌入framework后确认：仅App有UserDefaults清单，Audio和ZhuangziExperience自身缺清单。对照源码闭包／二进制API与Apple当前官方规则，补Audio的CA92.1、C617.1、35F9.1、E174.1及Experience的CA92.1，并把Audio资源接到Tuist。没有为未使用的键盘、MDM、SDK wrapper等添加理由；3项新契约先红后绿。用途证据见隐私清单，不等于商店收集问卷已定稿。
- iOS专属通知补Kaldi、Kaldifst、OpenFst、KissFFT、sentencepiece、json、Eigen及iOS启用的hclust版权／许可。独立下载ORT1.26.0完整通知，摘要与Android1.27.0已存文件相同后才复用；没有把两平台引擎版本混写。许可页面改目录和按段惰性排版；没有修改已定稿书籍内容、价格或下载同意策略。
- Tuist生成后以build10完整Release归档成功，未允许ProvisioningUpdates，只用本机已有身份。首次本地manual导出因cached profile为Xcode managed被拒绝；automatic本地导出成功，仍不允许更新profile，未创建新证书／profile。日志/tmp/zhuangzi-appstore-10-archive.log、/tmp/zhuangzi-appstore-10-local-export-automatic.log分别终态成功，无仍运行的构建／上传任务。
- IPA在artifacts/zhuangzi/releases/1.0.0-10/ios-export/Zhuangzi.ipa，12,811,425 bytes，SHA-256 f7e052611ebefbff920d8fa148e9056c1a8a1e99748b772673a907a9096d6beb；这是真实导出IPA摘要，不是归档可执行文件。解包证实Apple Distribution签名、get-task-allow=false、Team79SHU6J92R、包名正确、1.0.0(10)且仅iPhone；B图标与Build9字节相同、无ONNX／私钥／开发StoreKit配置／运营图。IPA体积不是App Store最终分发大小。
- 最终IPA的三件PrivacyInfo与两件许可逐字匹配源码，统计仍disabled。43项Python发布／数据检查最终通过；codesign strict/deep通过。Release-artifact门禁通过，严格--release依旧明确拒绝store spec is not ready，没有篡改draft放行。Android2版本化产物再次摘要核对保持051f5fb6…，没有重复构建或上传。
- 按发布技能维护规则，将动态framework隐私声明边界和Xcode-managed profile本地导出经验补入既有L98；quick_validate通过。临时uv校验环境未改项目／全局Python依赖。
- 当前本地候选iOS10、Android2；远程最后观察仍Apple9 processing及Play内部v1，不将新候选写作已上传／TestFlight可用或已测。尚缺：商店隐私／CDN留存与SDK边界、剩余平台资料和Android真实截图、真实渠道下载／朗读／购买／恢复，以及最后送审。store保持draft，目标active；本轮有实际修复、归档和导出进展。

## 2026-11-07：按用户要求只做本地；独立原生库与 Android 签名候选2已生成

- 上轮为实际进展（iOS9上传和Play图标导入）。本轮重新列到两个Chrome扩展，标签页接口2仍超时；原生读到其它任务的付款窗口后未点击。询问是否可独占，用户明确“暂时不能，先做本地工作”，随后未再操作Chrome、手机或上传。不是登录失效，Apple9处理/Play草稿保存状态仍待后续真实回读。
- 沿既有语音库源码方案排除未使用espeak/Piper，不更换Melo模型/四音色或引入系统／云TTS。NAS已挂载，权威索引无NDK归档；本机原NDK不存在。通过已有SDK工具与已接受SDK许可安装Google官方NDK30.0.16248370，源码固定提交142807252687d81b40d6315f23470a1512a00de3，ORT ZIP官方asset digest核对一致。未恢复AVD或重下载已归档系统镜像。
- 原生构建脚本与防退化测试落地，先有缺函数/配置的红测试，接线后通过；初始patch的hunk计数和上下文错误已修正，git apply --check通过后才构建。四ABI实际JNI编译完成，未strip符号检查有Melo/TTS JNI、espeak定义0；全部8引擎库LOAD16KB，classes.jar与上游完全一致。私有AAR c3dd8c99…，只在庄子configuration替换，shared core与常道仍为原坐标/原二进制摘要。Release preBuild校验固定AAR证据，不能偷换原依赖。
- Android Settings新增专属支持/隐私、来源和离线原生/ORT许可入口；通知按段落惰性渲染。运行资源继续明确白名单，原生记录JSON和制作文件未随整个Legal目录入包。35项Python发布回归和4项故事数据检查通过；本轮确实执行庄子7项单测，shared购买7项/平台42项为缓存通过，instrumentation仅编译未执行。
- 独立上传key签名的1.0.0(2) AAB生成成功，44,040,855 bytes，SHA-256 051f5fb6bdd70398dff5a2d79ace14026b6859ce3950e54ed3c14582d23f83b8；版本化副本artifacts/zhuangzi/releases/1.0.0-2/zhuangzi-1.0.0-2-051f5fb6.aab。Manifest package/code/min26/target37、上传证书64:27:33:…:46:29:3A、B图标、无模型/私钥/运营图、资源/许可字节、统计disabled和模型host全部实包核对。16件原生库（8引擎+8AndroidX）LOAD均16384，8引擎hash与构建记录一致，bundle配置PAGE_ALIGNMENT_16K，bundletool validate通过。
- jarsigner报告JarFile签名已验证，同时保留自签证书/无时间戳/JarInputStream manifest顺序警告，未擅自重签/重排AAB；从同包生成本地验证APK，zipalign和apksigner通过。该APK为验证专用debug签名，未安装、不是发行证书或渠道验收；额外完整split集的对齐检查另记录，不替代16KB真机。JNI符号zip已生成，仅自建库有符号，不虚构ORT符号。
- 后续完整split集258件全部通过zipalign -c -P16 4。最终合并39项Python检查通过；发布技能新增原生许可与实际二进制边界经验，通过uv临时PyYAML环境的quick_validate，未改项目依赖或全局Python。普通系统Python缺PyYAML不再当作Skill结构错误；新经验只声明原生构建/静态已验收，不冒充手机或商店结果。
- 详细来源、复现命令、SHA与边界见zhuangzi-native-license-audit-2026-11-07.md、Products/Zhuangzi/Legal/android-native-build.json。Android2未上传，设备仍是此前Play1；Apple9未重新检查或关联正式版本。隐私实际日志边界、iOS原生传递许可复核、双平台商店资料、真实渠道音频/下载/购买/恢复与最终送审仍未完成。目标active，本轮有实质进展，不标complete或blocked。

## 2026-11-07：B图标进入iOS正式候选Build9；Play图标导入，保存结果待读回

- 沿用用户已选B，不再生成；双端资源与裁切沿用上一节验证结果。补iOS庄子专属支持、隐私链接和离线第三方许可入口，3项新发布契约测试先红后绿；联合图标、备份、产品与签名启动器共26项通过，git diff --check通过。未更改常道图标或用户其它产品功能。
- iOS构建号递增9，未设置本地模型注入变量，Tuist生成成功；使用Xcode27.1、明确Team79SHU6J92R完整Release archive成功。实际Info为com.rockhammerlabs.zhuangzi、1.0.0(9)、UIDeviceFamily仅1、非豁免加密false；codesign验证通过。未发现onnx／p12／p8／jks包文件，许可文本hash与源码相同。归档的AppIcon60x60@2x经pngcrush机械解码后目视确认为B，不以源码图片代替归档检查。
- 正常App Store导出上传成功，未用internal-only plist；日志/tmp/zhuangzi-appstore-9-upload.log终态EXPORT SUCCEEDED，Apple页面“构建版本上传”读回1.0.0(9)正在处理。未观察到处理完成、加入测试组、真机安装或关联正式版本；没有提交审核。归档主可执行文件hash见listing，upload目的地不保留独立IPA，不冒称该hash为上传IPA的hash。
- Apple仍为庄子1.0准备提交，支持/营销/隐私网址与自动发布选项读回保持原值。隐私问卷仅查看后取消：明确要求包括超过实时处理时长的第三方数据访问；CDN日志留存未核实，不草率填写完全不收集。store.status仍draft。
- Play正确开发者9084901857054452578／App4975742349585866787，默认en-US表填入已有批准文案；上传512px图标，实际资源库和图标区域显示黑金B、512x512、1/1。点击保存为草稿后先显示正在提交和缺置顶图／至少2截图的错误；随后Chrome被别的会话切到AffiliateFinder登录与Lingather，未看到最终保存回读。窗口菜单恢复也被“user changed app”保护拦截，停止点击。只记录资源已上传／表单已显示，不记录整个listing保存成功。
- Android当前仍是Play内测v1，没有新建或上传v2；Pixel8按用户“稍后再测”保持不动。新增原生许可风险核对：Android官方Sherpa1.13.4 AAR不是iOS noespeak构建，含espeak数据／初始化字符串，上游固定版本启用TTS会引入带GPLv3许可的espeak。库已strip，动态无匹配不构成不存在证明；详见zhuangzi-native-license-audit-2026-11-07.md。正式Android新包前优先做庄子独立espeak-free构建和真实合成回归，不能仅复用顶层Apache说明或默认关闭未用前端就放行。
- 本轮有实际归档／上传和资源进展，目标保持active。后续先读回Apple9处理与Play草稿，避免重复上传；然后完成隐私实际接收／日志边界、授权内容权利表、平台素材和真实渠道购买／恢复及下载续传。尚未公开发布，不将本轮标为complete或blocked。

## 2026-11-07：用户选定B「鲲鹏化境」，双端已替换本地资源

- 用户明确“用B「鲲鹏化境」”，不再继续争论A/B或重新生成。保留已选B的黑底金色流光与鱼鸟形态，替换iOS1024、Play512、Android五密度常规/圆形/adaptive/themed资源。旧蝴蝶和A仅保留为历史候选，README已更正选择状态。
- 导出脚本改以Concepts/b-kun-peng.png为唯一输入，iOS保持整幅构图；Android按可见金色的径向范围适配中央60dp安全圆，单色图由亮度转alpha避免主题图标显示为整块方形。方形、实际adaptive圆形裁切及32–120px预览已目测，未裁掉主要翼尾。
- 图标与备份规则8项通过；AndroidassembleDebug成功（/tmp/zhuangzi-kunpeng-android-build.log），iOS actool图标编译成功（/tmp/zhuangzi-kunpeng-icon-validation）。不是完整iOS归档验收。未占用手机、未覆盖Play内测版，未上传双平台或更新官网/商店远程图标。下一次分发构建须递增编号。

## 双平台统一Logo已接入本地，未覆盖商店安装包

- 用户要求设计统一Android/iOS Logo。确认Android manifest缺icon/roundIcon，而iOS原有复杂蓝金蝴蝶；新设计为深墨绿#122E2A底、暖哑金蝴蝶，保留庄周梦蝶意象并减少小尺寸细节。
- 内置imagegen生成透明源图并保存Products/Zhuangzi/Store/Artwork/Brand；机械导出脚本scripts/prepare_zhuangzi_icons.swift统一生成iOS1024、Play512及Android五密度常规/圆形/前景/单色图。补manifest、API26 adaptive和API33 themed XML；Android前景边界落在108dp画布中央60dp圆内，避免不同mask裁掉蝶翼。完整提示词和预览见同目录README。
- 图标测试先红（manifest无icon及资源缺失），落地后图标与备份规则7项全通过。AndroidassembleDebug成功，日志/tmp/zhuangzi-icon-android-build.log；iOS actool编译AppIcon与Assets.car成功，输出/tmp/zhuangzi-icon-asset-validation。肉眼检查方形/圆形及32到120px预览通过；非真机桌面截图或完整iOS应用编译。
- 未动手机、未上传或发布，新图标尚不在既有Play v1或TestFlight build8中。按用户“稍后再测”保留Play正式渠道安装状态，后续渠道上传需递增构建号，并更新Play商店独立512图标；未改其他应用和官网。

## Pixel8已完成Play内测安装；用户要求功能验收稍后进行

- 用户具体允许卸载庄子调试版并重装，ADB仅卸载com.rockhammerlabs.zhuangzi成功；未卸载其他应用，测试runner仍存在但不是业务包。随后从已加入内测的正确Play页面选择Google Pixel8重新安装，未ADB侧载替代。
- 实际读回versionName1.0.0/versionCode1，installerPackageName与initiatingPackageName均com.android.vending，DEBUGGABLE标志消失；splits为base/config.arm64_v8a/config.xxhdpi/config.zh，lastUpdateTime2026-11-06 22:23:47。Google Play渠道安装已核验，不只是网页成功提示。平台下发split的minSdk32不等于源AAB最低API被改为32。
- 打开手机首页看到庄子入口，但随后手机被切至Chrome并出现本会话未输入内容，暂停争用；具体询问独占窗口后用户回复“先只完成安装，稍后再测”。据此停止手机功能/购买/恢复操作，不将安装当阅读和支付验收。商店购买仍未测试，公开上架目标未完成。本轮不标整个目标complete。

## Google本人验证完成；同版本调试包导致Play未实际替换

- 用户确认Passkey完成，Chrome已回到Play，显示安装后的身份验证偏好提示；关闭提示，未修改账号购买认证设置。本人认证依赖已解除。
- 手机现包仍versionCode1/versionName1.0.0、DEBUGGABLE、installer=null、initiatingPackageName=com.android.shell，lastUpdateTime仍02:36:04。Play客户端本机日志显示正确包请求进入DOWNLOAD_PENDING后直接INSTALLED/status1144，随后No update discovered；未观察到下载替换。结论是已有同版本包被视为已安装，不是已证明签名冲突，更不是渠道安装验收通过。
- 已具体请求允许卸载仅庄子调试版以清理同包同版本，明确阅读记录/书签/设置/声音资源损失和其他应用不受影响；尚未收到确认，未卸载或清数据。下一步收到授权后通过手机正常卸载，再从已接受邀请的Play页面安装并读回实际来源与签名。

## 内测邀请接受成功；网页安装停在Google本人验证

- 用户明确“确认接受庄子内测邀请”后，CUA点击一次Accept invite，回读“You’re a tester for com.rockhammerlabs.zhuangzi (unreviewed)”和Download test app，加入已完成，不再重复请求该同意。
- 从实际Download test app链接打开正确包的Play详情，显示内部未审核测试构建。Install设备选择中明确选Google Pixel8（非两台Xiaomi）后提交，Google转至同一emohacker账号的“Verifying it’s you / Complete sign-in using your passkey”。已交接本人在Chrome完成系统授权；没有输入密码或代完成生物认证，没有将安装请求当安装完成。
- ADB只读仍显示庄子installer=null；未卸载、清数据或ADB覆盖包。待本人验证后核验远程安装最终结果，若签名冲突再请求卸载调试版的具体授权。此为本人认证新依赖，尚未提交正式审核，也未完成渠道购买验收。

## Pixel8渠道安装准备：账号与接管已授权，等待首次内测邀请同意

- 用户明确确认Pixel8 Play账号为emohacker.us@gmail.com，并授权现在安装庄子。ADB只读确认39230DLJH00574在线、keyguard showing=false/inputRestricted=false；当前庄子versionCode1/1.0.0仍DEBUGGABLE、initiatingPackageName=com.android.shell、installer=null，不能当Play安装证据。未删除应用或阅读数据。
- CUA整体inventory超时后改原生Chrome，独立新tab打开内测链接。实际页面显示正确包com.rockhammerlabs.zhuangzi (unreviewed)、正确账号、“You’re invited”与Accept invite。页面首次要求同意Google向开发者分享邮箱和应用使用情况，已在该步骤请求用户确认，尚未点击接受。不得重复声称测试资格已接受或渠道已安装。
- 为原生CUA控制手机，先尝试Homebrew scrcpy；非默认prefix触发依赖源码构建、CLT不支持macOS27，命令失败终态1，未修改xcode-select或删除CLT。Homebrew自动更新发生，未完成scrcpy安装。改从Genymobile官方v5.0.1便携包获取，并核对SHA25633611e51977a8289e2e124b220f727895181ef2eb9060e0987a4dc2db9cf0d6b与GitHub发布asset digest一致。
- 临时/tmp/ZhuangziPhone.app仅包装官方二进制软链接以供CUA识别，不是业务App包；首次shell scrcpy进程已结束，现GUI镜像正常显示Pixel8，使用CUA原生键鼠打开手机Play Store，未读取密码、未改变锁屏。Play首页已加载；尚未安装、购买、恢复或验收商品。用户需确认首次内测邀请后继续，若开发签名冲突再具体确认卸载及本地数据损失。

## 浏览器恢复：Android内测发布、商品启用、正式官网部署

- Apple庄子1.0版本已保存正式Support/Marketing URL及修正后的Giles1889来源审核说明；隐私页编辑保存后回读政策网址https://rockhammerlabs.com/zhuangzi/privacy/。仅网址已保存，不是隐私问卷已发布；App仍准备提交、未附正式构建、未添加审核。产品主页额外curl核实HTTP200。保留既有自动发布选择。
- 原生Chrome已稳定操作正确庄子App4975742349585866787，不再重试超时扩展。首AAB上传完成并保存说明；版本1/1.0.0身份及hash保持上述候选记录。内测轨道4700913100543038830已发布，UI显示“有效、已面向内部测试人员发布、尚未审核”，不是公开上架或生产送审。
- 独立建立Zhuangzi Internal Testers，仅当前开发者账号emohacker.us@gmail.com一人并保存到本轨道，未修改其他应用的测试列表。邀请链接https://play.google.com/apps/internaltest/4700913100543038830。尚待用户确认Pixel8的Play账号及可接管窗口，未以ADB安装冒充渠道验收。唯一剩余轨道警告为缺原生调试符号，不伪造符号文件。
- Play商品zhuangzi_full_access已成功创建，购买选项lifetime、购买非租赁、向后兼容、174地区、状态“有效”。以USD5.99批量转换地区价，美国行读回USD5.99；地区表未包含中国大陆。其他地区按Google换算和税费尾数定价，不宣称所有美元计价地区同为5.99。尚未实际Play测试订单/恢复。
- 官网在隔离worktree /tmp/rockhammerlabs-zhuangzi-publish-20261106以main基线8d5c6c6部署，仅纳入庄子页面和已准备素材，未发布原仓库其他隐私页用户改动。预览20ee032d经浏览器检查产品、隐私和支持FAQ；正式Pages部署c59b6878成功。https://rockhammerlabs.com/zhuangzi/support/ 与 /zhuangzi/privacy/ HTTP200且实际内容验证通过。生产部署日志/tmp/zhuangzi-website-production-deploy.log。隐私不再写测试草稿，披露Cloudflare资源请求、商店支付、仅本机诊断和无首版使用统计。商店隐私表仍未完成。
- 证据outputs/zhuangzi-launch/play-internal-1-published.png、website-privacy-preview-final.png、website-support-preview-final.png。最终移动排版未重新验收，不冒称完成。
- 最终正式包仍需修复：Android AAB1仅含Melo许可证，缺Sherpa/ONNXRuntime第三方完整通知；共享源有通知但标题为ChangDao，不能直接原样冒用。App内庄子专属支持/隐私链接也需补齐。最终Android需递增versionCode，iOS需非internal-only正式候选。内容定稿与统计暂缓已获批准，不重复当作待选项；Apple更新协议仍未代接受。未提交双平台正式审核，store.status保持draft。

## 指定截图tab仍超时；原生窗口切换被并发保护拦截

- 用户提供正确庄子app4975742349585866787信息中心截图，并允许复用/创建专用tab group。直接按精确URL绑定browser1仍30秒超时；没有继续循环重试该接口。
- 原生Chrome可读，但实际读到另一个仅含ChatGPT的窗口，不是截图庄子窗口。尝试通过原生Window菜单定位已有窗口，均被“用户改变应用”保护拦截；每次先重新取状态，没有对未知页面点击、打字或关闭窗口。
- 单独listBrowsers成功，确认目前只有一个Chrome extension连接（browser1），其余为本会话IAB/MCP Apps，不是新独立Chrome。因此没有声称新tab已独立连接，也没有新建无用重复分组。截图已有“庄子商店资料”分组，仅分组不能隔离原生全局输入。
- 首包/商店未变。可执行恢复方式是短时释放该Chrome的并发窗口级控制，再用原生路径在庄子分组完成上传；或者先恢复扩展标签页级控制。未误称登录失效、未重新构建或提交审核。

## 用户另激活Chrome标签页，标签页级连接仍未响应

- 用户告知新激活专用Chrome tab。仅尝试浏览器1标签清单及新连接inventory，二者均30秒超时并重置；没有取得新tab ID、URL或可用的独立控制句柄，不能把用户激活意图当连接已成功。
- 为避免再次与FindFace抢焦点，没有回退至窗口级点击或切换标签，也没有重传首包。已请用户可直接分享/@具体标签页以便精确绑定；不要求退出商店重登，因为当前证据是控制接口无响应，不是登录失效。
- AAB仍为上轮已核验候选，尚未上传/创建商品/送审；其他发布草稿和本地资源未变。本轮无新的发布状态进展，不继承早期旧阻塞计数。

## 恢复浏览器后：Build8可测试，首个Android签名AAB完成

- 用户确认Lingather操作结束后恢复。Apple实际登录已恢复至JIN LI/Rockhammer Labs LLC；庄子6803124457的TestFlight显示Build8内部正在测试、Internal Testers、邀请1/安装1/使用2。devicectl同一iPhone实际读到com.rockhammerlabs.zhuangzi 1.0.0(8)。不是完整功能或购买验收；Build8仍internal-only不能直接正式送审。Apple首页仍有更新开发者协议待账户持有人处理提示，未代接受。
- Play当前庄子一次性商品页明确提示：需要先上传带BILLING权限的包。由此证实本地“store必须ready才允许生成首包”的前置顺序形成循环；已拆分候选--release-artifact与原有送审--release检查。store.status保持draft，内容定稿/统计关闭/商业身份/下载同意检查不放宽；AndroidpreReleaseBuild固定依赖候选与独立签名校验，另留validateZhuangziSubmission严格任务。新增测试先红后绿，22项通过。详情见zhuangzi-release-gates.md。
- 首个Android AAB构建成功，`/tmp/zhuangzi-signed-aab-1-build.log`，exec64670终态0，约50MiB，多ABI。SHA-256 `24879f091414f01e6bbf7c60379a7c69720b0acd83e1077dc0ca906787b81c83`；签名、manifest、无模型/私钥、bundletool及12个64位ELF检查范围见上述文件。仍未上传，不是Play已接受或真机发行版本证据。Gradle缓存中的普通bundletool JAR无main，改用官方all JAR并校验官方digest，不据失败误判AAB坏包。
- 尝试Play内部测试入口时Chrome前台两次被切至FindFace（Play正式页/Cloud Webstore/Google Cloud页面），每次先读状态，未对错误App点击；第二次快速切换后停止浏览器操作，已请用户让并发会话释放Chrome。隔离扩展browser1的nameSession及直接claim各超时重置，未继续循环重试。此冲突是新的浏览器协调条件，不能反推Apple登录又失效。
- 没有新增或接受Play App Signing协议，没有上传AAB、创建商品或送审。首包准备已完成，下一步可直接在庄子内部测试轨道上传并核验，不要重复构建。正式网站/隐私、平台素材与真实商店购买恢复仍待完成。

## Play庄子应用创建成功

- 用户告知Chrome已切回商店，getState超时后没有重试失效扩展，改用CUA原生Chrome读回Play首页。当前账号developer9084901857054452578，列表尚无庄子；既有创建tab保留正确名称、包名com.rockhammerlabs.zhuangzi、en-US、App、免费，软件包名显示可用。
- 在当前创建表前具体请求两项开发者政策／美国出口声明确认，用户明确回复“确认两项声明，创建庄子应用”。据此勾选两项并提交一次，等待完成后实际进入庄子信息中心，URL含app4975742349585866787。未操作其他应用、未接受新的未询问协议。
- 本轮已解除Play创建依赖，listing记录真实AppID和草稿状态；商品未创建、AAB未上传、未送审、未公开。不能把创建成功当正式发布。后续继续iOS构建处理、Play商品和资料、隐私支持网站及真实渠道验收。
- 随后切至既有App Store Connect tab，实际URL为/login，Apple会话已过期。输入已提供的skankproxies账号并继续，实际进入密码字段；选择同账号已保存凭据时原生控制超时，再读AX/截图仍超时，未判断登录已完成、未读取密码。已请本人在Chrome完成系统授权／密码及可能的2FA，待回读实际团队和庄子App后继续。当前属于登录交接，尚未观察其最终结果，不提前给该CUA部分写completion_summary。

## 发行方已确认内容定稿及计划市场发行权

- 用户对明确范围的问题回复“确认现有内容定稿，并确认具有计划市场的发行权”。该依赖现已解除，不再重复请求相同确认；恢复后的阻塞审计应重新计数，不能沿用先前三轮。
- 内容manifest更新为publisher-approved-2026-11-06、publisher-approved、releaseReady=true，保留原有发布语言和全书结构。来源记录加入发行方原话、范围及5个运行内容文件SHA-256，不删除Giles底稿说明，也不冒称代理法律审核或商店版权表已保存。
- 更新测试：已审阅项目应ready；未审阅内容拒绝测试改为独立临时fixture明确置false，保留拒绝能力。先红1项，配置落地后20项Python检查通过。正式--release现在停在store spec is not ready，内容与统计缺项已解除，商店、正式隐私支持页面及渠道验收仍未完成。没有为构建把store草稿改ready。
- Build8仍为已上传的内部测试包，尚未核验Connect处理或安装；不为内容manifest状态变化再重复上传内部包。后续正式包需带入新manifest。浏览器切换尚未收到确认，本轮没有访问被禁止的当前URL，没有提交审核。

## 新目标阻塞复核：第3轮无进展，标记blocked

- 连续前两轮均为相同外部依赖的无进展复核。本轮Pixel8仍在其他应用Google认证；商店允许控制的页面切换及内容定稿/发行权确认仍未收到。正式release验证仍明确拒绝content not release-ready。
- Build8上传已成功终态，无可继续等待的活任务。已有本地编译、资源排除、统计关闭和内测上传工作不能代替渠道购买验收、正式网站隐私或发行确认；没有再造构建、绕过门禁或介入另一应用认证。
- 已达到新目标连续三轮同一阻塞且无安全关键路径替代的阈值，本轮将goal标记blocked而非complete/paused。保留全部产物和商店草稿。恢复条件：商店页切换、内容与发行权明确答复；Android UI工作须有空闲设备窗口。未提交审核。

## 新目标阻塞复核：第2轮无进展

- 前一轮为第1次无进展。本轮Pixel8仍停在其他应用GoogleSignInActivity，未锁但不是可接管的空闲状态；没有操作认证或覆盖安装。
- 未收到商店切换、内容定稿与发行权确认，未重新访问受限页面。Build8上传已终态，不能称正在轮询活任务或重复构建来规避关键依赖。
- 关键路径条件未变，目标保持active，尚未达到连续三轮blocked阈值；没有提交审核。

## 新目标阻塞复核：第1轮无进展

- 上轮是Build8成功上传的实际进展，本轮不能记成等待仍运行上传：上传已终态成功，当前没有已确认活着的构建或上传句柄。
- 只读复核Pixel8前台现为GoogleSignInActivity（Lingather任务），keyguard未锁。这是其他应用正在认证，非可安全接管的空闲窗口；未读取认证内容、切换应用或改锁屏。
- 尚未收到商店页面切换及内容定稿/发行权的答复。正式验证仍停在content not release-ready；不改ready标记绕过出版确认，不重复上传或制造附属测试代替真实渠道验收。
- 本轮属于相同外部依赖的第一次无进展复核，目标保持active；不沿用旧目标的阻塞计数，未提交审核。

## 续推：含统计关闭决定的 Build 8 上传成功

- 上轮分类为实际进展（Build7上传及统计决定落地），非无进展。当前仍未取得浏览器切回商店页面的新回复，不重复访问此前被安全限制的URL。
- 递增iOS构建号至8，未设置本地TTS变量重新generate。`/tmp/zhuangzi-model-free-internal-8.xcarchive`归档成功；实包读回com.rockhammerlabs.zhuangzi、build8，未发现ONNX。实包product.json的transport=disabled、enabledByDefault=false，任意3篇、5.99商品身份与下载同意策略保持不变。
- internal-only上传日志 `/tmp/zhuangzi-model-free-internal-8-upload.log`已明确Upload succeeded、Uploaded Zhuangzi、EXPORT SUCCEEDED；exec88198终态0，Apple开始处理。尚未检查Connect处理完成、组分配或TestFlight安装，不等于正式送审。
- ProductContracts在本机macOS执行14项测试，全通过、无跳过，包含新增disabled transport解码；结果 `/tmp/zhuangzi-product-contracts-disabled.xcresult`，日志 `/tmp/zhuangzi-product-contracts-disabled.log`。不是手机功能或沙盒验收。
- Android本机构建成功，`/tmp/zhuangzi-analytics-disabled-android-build.log`；APK SHA-256 `7e481550922c1cf0d1a738ce917ea7b4c81a709d8a760d60861e844a372e8d87`。直接解包assets/product.json确认统计关闭。两组单测共14项之前已通过，本轮Gradle显示UP-TO-DATE，不能称重新执行。未安装新APK、未打断Pixel8前台Lingather staging，设备未锁。
- 用户已经批准暂缓统计，不再把接收方缺失列为待选阻塞。内容定稿／发行权已集中向发行方请求确认；尚未收到答复。官网仍需最终数据披露、隔离用户其他未提交变更后发布；Play政策/出口声明需在实际表单前确认，真实渠道购买／恢复与双平台最终送审仍未完成。目标active，未达到complete或blocked条件。

## 新目标续推：无模型 Build 7 上传成功，首版统计明确暂缓

- 用户重新设定完整双平台送审发布目标。本轮沿用 mobile-app-launch 流程；上轮浏览器安全限制导致停止，没有发布状态变化。本轮不将旧 blocked 审计次数沿用到新目标。
- 当前 devicectl 确认 iPhone Sam connected；ADB 确认 Pixel 8 在线、keyguard showing=false/inputRestricted=false，但前台为 Lingather staging。因此未切换、覆盖或运行 Android instrumentation，也未改变锁屏策略。
- 以未设置本地 TTS 路径的环境重新 Tuist generate，生成工程不再引用本地模型。首次 archive 因未指定 development team 终态失败；明确传入已批准团队79SHU6J92R后归档成功。产物 `/tmp/zhuangzi-model-free-internal-7.xcarchive`，日志 `/tmp/zhuangzi-model-free-internal-7-archive.log`。实际 app 为 com.rockhammerlabs.zhuangzi、1.0.0(7)，约42 MiB解压体积；包内未发现 ONNX、p12、p8 或 StoreKit配置文件，codesign verify通过。此体积不是App Store最终下载大小。
- 使用现有 internal-only export plist（testFlightInternalTestingOnly=true）上传，`/tmp/zhuangzi-model-free-internal-7-upload.log`明确 Upload succeeded / Uploaded Zhuangzi / EXPORT SUCCEEDED；exec48173已终态0。Apple已开始处理，不等于处理完成、分组可用、安装或真实沙盒验收。没有把 internal draft 当正式审核包。
- 用户明确决定首版暂缓使用统计，仅保留本机诊断。产品 transport 改为 disabled、enabledByDefault=false；Swift解码增加disabled枚举，设置去掉无实际服务的统计开关，改为本机诊断说明。正式构建仍保留内容与商店门禁；不是将未配置分析偷偷当作已完成接入。
- 新增 disabled/enable冲突测试先红（2个子例失败），实现后20项Python检查通过：`/tmp/zhuangzi-analytics-disabled-red.log`、`/tmp/zhuangzi-analytics-disabled-green.log`。新增Swift解码用例尚未执行；新源码Release build成功，`/tmp/zhuangzi-analytics-disabled-ios-build.log`，不冒充Swift测试通过。Build7在该决定前已归档，最终提交须用后续含这次变更的构建。
- 官网隐私草稿已同步暂缓统计决定，仍未发布，仍需最终分发产物与SDK披露复核。审核说明修正了英文Text部分使用Giles1889底稿的事实，不再笼统称全书均原创改编；未将本地修正声称已保存到商店。
- 官网G production build通过；页面测试因旧的精确文案断言失败，更新为检查新的“首版不发送统计”与仍需最终产物复核的草稿披露后通过，noindex及sitemap排除检查继续保留。日志 `/tmp/zhuangzi-website-build-G.log`保留首次测试失败，不覆盖成全绿。归档主可执行文件SHA-256 `671697c698b24916b4e4ecbc51c0db2885fa60396306aa13ed599eed0b8bbd9a`，此hash不是重新分发签名后的IPA hash。
- 仍待：浏览器切回允许控制的商店页面、TestFlight处理与真实渠道验收、Play创建声明与商品配置、Android空闲窗口UI验收/截图/正式包、正式网站及商店隐私、内容发行权和内容最终确认。没有提交审核，完整目标保持active。

## Apple Distribution已创建并核验本机可用身份

- 用户再次明确要求由代理操作，沿用已批准的具体团队证书创建授权。使用CUA重新绑定Xcode bundle ID，先确认只有原两组证书、无创建中项，未重复生成。
- 创建菜单初次全disabled。基于当前窗口截图关闭菜单，以物理点击证书sheet标题区域使其实际前台，再点击加号菜单，选项变为enabled；按当前截图坐标选择Apple Distribution，正常返回新增条目（2026/11/6）。没有撤销、导出或替换旧证书。先前灰菜单不能归因于认证失效；AX Raise与实际前台点击并非总是等价。
- `security find-identity -v -p codesigning`现返回三项有效身份：旧Development、旧Developer ID以及新增`Apple Distribution: Rockhammer Labs LLC (79SHU6J92R)`。新增identity SHA-1 `4C88C452E20D494C1B4968E2C55D51EF3E8EB367`，证明本机证书与私钥配对可用于签名，而不只是下载了cer。
- 证书subject UID／OU均79SHU6J92R，issuer Apple WWDR G3；证书SHA-256 `9B:A2:E6:5A:A0:88:EB:EA:C5:32:45:CA:8D:55:C2:31:A3:AF:32:E2:1A:B4:60:F4:65:FA:C5:B4:5A:79:2E:08`。有效期北京时间2026-11-06 07:57:16至2027-11-06 07:57:15。没有输出或额外导出私钥。
- 此步骤解除iOS本机分发签名身份缺项，不等于归档／上传或审核完成。仍须内容与隐私定稿、正式网站、真实分发支付验收及Play声明／设备解锁；未放宽发布门禁，未提交审核。更正此前未完成记录：此次已成功创建，后续不再要求重建同一证书。

## 本人输入认证信息后：创建菜单可用，但控制中断，未取得分发身份

- 用户告知已输入Xcode认证信息。重新读取显示同一Apple账号与Rockhammer Labs LLC Admin，Manage Certificates仍仅Development／Developer ID两组。初次展开创建菜单全disabled，Escape后对证书sheet执行其公开Raise动作，再展开时Apple Distribution等全部可用。
- 更正上一条的因果边界：先前的菜单disabled不能单独证明是登录失效；认证完成后仍曾出现disabled，前台窗口状态也影响可操作性。不能凭灰菜单反复要求退出账号或变更团队权限。
- 在已获授权的Apple Distribution项执行点击，工具两次报告用户改变了Xcode；每次先重新读状态再尝试，未见新增证书或创建中状态。随后原生状态／重新选Xcode均超时，控制会话已结束，未换用未授权底层UI注入。
- 最后由钥匙串再次权威核查，仍只有Apple Development和Developer ID Application两项有效codesigning身份。无法证明Apple服务器是否受理了请求，不宣称远端绝未创建；目前本机确无可用Apple Distribution私钥身份，不重试生成重复证书。交接用户先看当前列表／进行中状态，若没有则手动选Apple Distribution，之后读回身份核验。
- 用户的具体创建授权仍有效，无需重复索取。未撤销或导出任何现有证书，未上传／提交审核。目标的既有blocked状态不在本轮擅自改为complete或paused；新窗口控制问题不是旧授权阻塞的延续计数。

## 用户已授权 Apple Distribution；当前需本人完成 Xcode 认证

- 用户明确回复允许创建Rockhammer Labs LLC（79SHU6J92R）Apple Distribution证书与本机私钥，原创建授权阻塞已解除。恢复后的阻塞审计从新条件重新开始，不能沿用之前连续三轮计数。
- Xcode Manage Certificates当前创建菜单所有项目均disabled；没有强点、撤销旧证书或改账户权限。返回Apple Accounts的同一账号页，点击Sign In重新认证，输入用户此前提供的Apple账号后进入Password字段。浏览器Connect登录不能证明Xcode会话可创建证书。
- 当前停在Xcode原生登录密码页，需本人输入密码／验证码。截图 `outputs/zhuangzi-launch/xcode-signin-required.png`。没有读取、存储或输出密码；未创建分发证书。登录恢复后应重新进入同一团队的Manage Certificates创建已获准的Apple Distribution，再用钥匙串可用签名身份核验，不重复索要相同授权。
- 此轮取得新的实际阻塞原因与认证窗口，是推进证据；未提交审核。Play声明、Pixel8锁屏和其余发布事项仍待完成。

## 发布关键路径阻塞审计：连续第3轮无进展，申请标记blocked

- 本轮再次读回同一Play创建表，两项政策／出口声明仍Value0；本机仍无Apple Distribution签名身份，Pixel8仍锁定。没有收到创建证书、接受声明、分析接收方或定稿的新决定。前三轮是相同外部依赖，不因换措辞重置计数。
- 所有既有后台下载／构建／测试已终态；不存在可继续轮询的活任务。本地基础功能与数据边界、完整公网模型校验、已授权Android签名、Apple可自主填的资料与运营图均已取得对应范围证据。不能用再跑本地测试、改ready标记、代勾声明或推断许可替代真实渠道和用户决定。
- 满足连续三轮同一阻塞且无可安全推进关键路径的条件，本轮请求将goal置blocked，非complete、非用户主动pause。保留全部代码／数据／商店草稿。恢复所需：Apple Distribution具体创建授权或已有身份、Play政策及出口声明确认、Pixel8解锁；产品分析接收方、内容发行确认及正式网站披露随后仍需闭合。未提交任何审核。

## 发布关键路径阻塞审计：连续第2轮无进展

- 前一轮已记为第1轮无进展。本轮原生Chrome重新读到同一个Play创建表：庄子名称与包名仍保留，两项政策／出口声明Value0，仍未创建App；没有代勾或重复创建。
- Pixel8仍keyguard showing=true/inputRestricted=true；证书授权及其余用户选择未答。没有运行中的发布或测试进程可等待，无可在现有权限内替代真实渠道闭环的动作。
- 这只是对相同权限／设备阻塞的再次核验，不记为新进展；目标保持active，尚未满足连续三轮blocked阈值。

## 发布关键路径阻塞审计：连续第1轮无进展

- 前一轮为实际进展（AI/AJ最新包回归），不能将早期等待次数拼接成连续三轮。
- 本轮重查：仍无可用Apple Distribution身份，Pixel8 keyguard showing=true/inputRestricted=true；未收到待办的证书创建、Play声明、分析接收方及内容定稿确认。无仍在运行的下载或测试可继续等待。
- 当前安全替代已执行至本地真机基础回归及公网全量下载；剩余所需权限／用户选择不能从“继续目标”推定。未重复测试、改门禁或代接受声明。本轮仅复核并记录阻塞，**不算新发布进展**。目标暂保持active，未达到连续三轮blocked阈值。

## 最新续轮：最新购买修复包的真机基础回归

- 上轮有效进展（增量购买回调边界修复）。本轮AI重新构建Debug／instrumentation及两组共14项Android单测通过；保留用户数据直接ADB安装，不经UTP清理。
- AJ在Pixel8对最新包执行FullBookAssetsTest三项与NativeNarrationTest两项，15.791秒，OK(5 tests)：`/tmp/zhuangzi-android-final-AJ-device.log`。确认完整33篇79则、备份规则、素材及模型排除、实际本地合成暂停恢复、试听替换与音色切换。当前APK SHA-256 `53fa2fcef8c01b19e3ae60ae1cb0c2bf2e9544662d58bd93445a3c13bcdaaa28`。仍是ADB开发安装，非Play沙盒或渠道证据。
- 手机再次确认keyguard showing=true/inputRestricted=true，因此不重跑注定没有可见界面的Compose测试，不采集冒充前台用户体验的运营图。当前没有仍运行的下载、安装或测试进程；AF和AJ均已终态，不写成等待后台任务。
- 现阶段外部关键依赖：Apple分发身份创建授权（已在具体菜单前请求，待答）；Apple新协议如仍存在须账户持有人处理；Play创建表政策／出口声明确认（尚未代勾）；Pixel8解锁供UI及真实截图；产品分析接收方／删除留存决策、出版版权最终确认和内容定稿、正式支持隐私页部署。随后仍必须上传实际分发包并验收真实商店商品、购买和恢复，不能仅靠放宽release标记跳到提交。
- 未创建Apple Distribution、未更改Play声明、未提交审核。后续若没有新用户授权或设备状态改变，不继续制造附属改动来替代这条发布关键路径；目标active，尚未满足完成条件。

## 最新续轮：区分购买增量回调与权威快照

- 上轮有效进展（公网全量校验及跨进程续传终态）。本轮检查庄子实际GooglePlayPurchaseController，发现它此前将queryPurchasesAsync完整结果与onPurchasesUpdated增量结果共用同一空结果撤权分支。后者若空、无关SKU或仅pending，会误将已有解锁缓存清除。属于源码可证的边界缺陷，未声称已经从Play线上订单复现。
- 提取纯PurchaseUpdatePolicy并在实际控制器接入：成功完整query标记authoritativeSnapshot=true；只有该快照可撤销旧缓存。增量已购买事件正常授权并确认，空／无关／待付款事件不撤销已持有权益。没有将pending当成新授权；现有restore查询失败分支保留缓存，未触发真实付费。
- AG新增测试先因策略缺失编译失败；实现后AH core:purchases七项与庄子七项单测、Debug APK构建通过。新增六项覆盖pending不解锁、pending保留旧权益、空增量保留旧权益、完整空查询撤权、待确认已购买授权、恢复及重复更新幂等。日志 `/tmp/zhuangzi-purchases-AH-green.log`。这是本地状态回归，不是Play沙盒购买／退款／恢复通过；取消与查询失败原控制器分支本轮未做真实SDK回调注入验收。
- Apple Distribution创建仍待用户确认，未点击菜单项或撤销现有证书。真实渠道安装、购买恢复、签名最终包、版权／隐私、分析接收方、官网部署、Android解锁UI与运营图及提交仍未完成。目标active。

## 最新续轮：公网全量模型与跨进程续传通过

- 上轮有效进展（首个公网分块持久化、AF运行）。本轮只轮询同一exec session48729及设备日志，未重启下载。确认AF终态为OK(1 test)，276.759秒，日志 `/tmp/zhuangzi-android-public-audit-AF-device.log`。该句柄现已结束，不再记为运行。
- 第二进程PID9044的首请求从offset8388608开始，第一进程PID8984已校验的首8MB没有重下。后续22个请求完成剩余model.onnx、lexicon.txt、tokens.txt，总175420465字节；正常RemoteModelStore进行分块及整文件摘要校验后发布ready=true。独立新Store扫描结果一致。实际设备audit releases目录三文件大小170604201／4814824／1440已读回。
- 这是手机经公开正式域名、真实客户端和持久化代码的全量下载＋正常进程结束后重启续传证据，不是USB暂存。测试使用独立audit目录，不替换阅读器现有ready模型。不能扩张成WorkManager后台、断网／强杀中断时的完整UI或Play渠道验收；这几项仍待完成。独立audit副本保留供下一步核查，最终可清理本轮测试目录，不能误删主模型。
- 内容来源新增 `zhuangzi-content-rights-evidence.md`：核实英文scaffold为Giles1889，Gutenberg条目标示仅美国公版，来源致谢链接不等于品牌背书。没有将美国条目擅自变成全球发行权保证或代填版权声明。未发送外部询问，未改文稿或供应范围。
- 本地19项回归再次通过。Apple Distribution创建仍等待用户对具体团队和用途的明确确认，不将Android授权推及Apple。商店支付、正式构建、版权／隐私、分析接收方、网站部署、Android解锁UI与运营图及最终提交仍未完成；目标active。

## 最新续轮：iOS 分发身份确认与真实公网断点下载

- 上轮分类有效进展（年龄分级保存）。本轮钥匙串重查仍只有 Apple Development 和 macOS Developer ID Application，Xcode Manage Certificates 的 Rockhammer Labs LLC 也没有本机可用 Apple Distribution。已展开创建菜单，停在 Apple Distribution 选择之前，请求用户明确批准新证书及私钥；不撤销现有证书、不将 Android 密钥授权扩大到 Apple。确认图 `outputs/zhuangzi-launch/apple-distribution-certificate-confirmation.png`。此时尚未创建证书。
- 新增显式 opt-in 的 `PublicVoiceDownloadAuditTest`，默认普通回归跳过公网流量；只在Wi-Fi下使用正式 RemoteModelDownloadStep／HTTP客户端和manifest，在独立 `no_backup/launch-public-voice-audit` 目录写入分块，不影响现有已ready的阅读模型。AD instrumentation编译通过。
- AE 首进程公网下载 offset0至8388607真实分块，SHA-256验证并持久化8388608字节；13.751秒、OK(1 test)，`/tmp/zhuangzi-android-public-audit-AE-device.log`。不是USB暂存、不伪造ready。
- AF 第二独立instrumentation进程启动，minimumVerifiedBytes=8388608，要求读回上次已验证分块后继续完成其余文件。当前 exec session48729，日志 `/tmp/zhuangzi-android-public-audit-AF-device.log`；后续必须轮询同句柄并核查终态，不因观察超时重启下载。完成前不将其写成全量下载通过。此测试验证传输与磁盘恢复，不等于WorkManager后台／进程被强杀时的完整用户交互闭环。
- Apple证书确认、真实渠道购买与恢复、最终产物、分析与正式隐私支持页面、Android亮屏UI及运营图和商店提交仍待完成。目标active。

## 最新续轮：按实际内容保存 Apple 年龄分级

- 上轮为有效进展（原生 Chrome 保存下载价、市场与审核图）。本轮继续通过同一 CUA 原生窗口完成 App 6803124457 年龄问卷。查读实际33篇内容与79则故事中的酒宴、醉者、裸身画师、舐痔、骷髅、刖足、人肝和自杀等上下文，避免经典阅读器一律填无，也避免把「食豕如食人」「淫文章」字面误判。
- 保存并刷新读回全球16+、巴西18、韩国15+；低于26的旧OS全球17+，有地区例外。没有选Kids、没有覆盖至更高年龄。问卷答案与来源定位见 `zhuangzi-age-rating-review.md`，截图 `outputs/zhuangzi-launch/apple-age-rating-saved.png`。列表173个国家或地区是分级分组，不等于App供应174市场被改成173。
- 定义核对来自Apple当前官方分级说明，严重暴力简短提及与长时间详细冲突区分。原文和后续漫画均应纳入分级；新增内容时重审。此轮无内容删改，未提交审核。listing草稿新增已保存分级观测值。
- Pixel8重新只读确认keyguard showing=true/inputRestricted=true且Dozing，不能当单纯熄屏；未绕过锁屏。商店真实支付／渠道安装、最终构建、版权确认、隐私与分析接收方、网站正式部署及完整下载续传仍未完成，目标active。

## 最新续轮：通过原生 Chrome 完成 App Store 草稿保存

- 上轮为有效进展（独立签名身份与 SDK 数据核对）。本轮不继续循环失败的扩展标签页接口；通过同一 CUA 的 Google Chrome 原生窗口获取 AX，确认用户既有 Play 创建表及 Apple 的 Rockhammer Labs LLC／庄子 App 6803124457。未切换登录身份。
- 完成原先未结束的 App 初始定价向导：美国 USD 0.00，确认后点击父页面保存，看到已保存。重新打开当前价格列表读到美国 $0.00。保留 Mac／Vision 提供开关关闭；这是下载价，不是5.99内购定价。
- App 本身供应设置：特定地区 → 全部175 → 单独取消中国大陆 → 下一步 → 确认。读回供应情况174个国家或地区，发布时供应；不存在正在公开销售的误报。截图 `outputs/zhuangzi-launch/apple-availability-174-saved.png`、`apple-free-price-saved.png`。
- IAP 6831237164 的审核图片旧页面仍显示 processing；保存后变为 SOURCE 缩略图。刷新页面仍有真实付费入口截图和完整审核说明，目视已正常显示。证据 `outputs/zhuangzi-launch/apple-iap-review-saved.png`。没有重新上传、删除或点击添加审核，开发截图不作为沙盒支付证据。
- 版本1.0重读：文案已保存；App预览和截屏标签5/10，五张深色运营图全部正常可见，文件顺序正确。证据 `outputs/zhuangzi-launch/apple-screenshots-readback.png`。没有关联构建，技术支持与营销网址仍空，隐私与内容分级待完成，未提交审核。当前控制台自动发布被选中；本地 store.json仍manual，记录差异，未在本轮更改发布策略。
- Pixel8目前 Dozing 且 keyguard showing=true / inputRestricted=true，不是单纯熄屏；未尝试绕过或弱化锁屏，不运行必败UI。Play表政策与出口声明仍未勾选，待用户确认。后续可继续使用原生 Chrome，不再把扩展超时等同必须重新登录。
- 本轮已更新 listing草稿观测字段与运营图核验记录；目标 active。真实分发安装、支付恢复、最终包、完整声音下载／续传、分析接收方及网站正式披露仍待完成。

## 最新续轮：独立上传身份获准创建与 SDK 数据边界

- 上轮浏览器检查取得了新的连接故障证据，但未改变商店状态；本轮在连接待恢复时继续发布技能要求的实际依赖核查。Gradle debugRuntimeClasspath 解析完成：`/tmp/zhuangzi-android-runtime-AB.log`，确认 Billing 9.1.0 实际带入 DataTransport、Firebase encoders 和 Play services；不能将 encoders 当作已启用 Analytics，也不能将无 Analytics 推为无 SDK 数据行为。详细版本、Manifest 初始化项、权限和待核实项已落盘 `zhuangzi-privacy-inventory-2026-11-06.md`，没有填写最终数据安全表。
- 用户明确批准本机生成庄子独立上传密钥并将口令保存在 macOS 钥匙串。已创建仓库外 PKCS12，RSA2048，文件0600／目录0700。keytool 校验 PrivateKeyEntry 成功；Gradle validateZhuangziReleaseSigning 与 release signingReport 均成功，同一 SHA-256 `64:27:33:E4:29:D7:A5:F2:40:D4:1A:23:48:95:EF:26:68:71:3E:BD:82:6E:0E:02:85:28:5D:59:52:46:29:3A`。日志 `/tmp/zhuangzi-android-signing-AC.log`。没有打印口令，未通过 shell 参数传入，未创建另一产品的权限或复用其密钥。
- 新增 `scripts/zhuangzi_android_release.py`，只从已有钥匙串项读取并临时注入四个产品作用域签名变量。默认仅执行签名接线检查，不生成新密钥、不开发布门禁。三项启动器回归加既有检查共19项通过，`git diff --check` 通过。独立加密备份待用户安排，不将本机唯一密钥当已备份。
- 正常 `validate_product_specs.py --release` 仍明确拒绝 content not release-ready。本轮不翻旗标、不以签名接线通过冒充最终 AAB 或渠道安装。分析 transport 未配置、真实商店购买／恢复、最终包／权限隐私、完整公网声音下载／续传、Android UI与运营图及审核提交仍未完成。
- 商店浏览器仍待用户断开重连；未在本轮改存价格、地域或提交状态。目标 active。SDK 解析经验沿用技能已有实际版本／传递依赖核查原则，不重复增添同义经验。

## 最新续轮：购买缓存的系统备份边界

- 上轮为有效进展（四音色入口与真实模型试听）。本轮检查到庄子实际使用 `SharedPreferencesPurchaseEntitlementStore` 的 `zhuangzi-purchases.xml`，不是 shared platform 中已位于 no-backup 的另一套 EntitlementRepository。原 Manifest allowBackup=true 且没有排除规则，存在缓存随备份恢复的风险；未声称已在实际换机复现错误解锁。
- TDD 三项备份规则测试先失败，新增 legacy fullBackupContent 与 Android 12+ dataExtractionRules，云备份与设备迁移均只排除购买缓存。书签、已选免费篇章和阅读偏好不被整体禁用备份。保留 Play 正常恢复购买查询，不改变现有合法用户离线缓存，也不清理用户数据。
- 备份／内容／产品 16 项 Python 检查通过。第一次从 android 目录调用 Python 模块因 cwd 不正确失败；从仓库根执行后通过，不混入产品故障。Y Debug 与 instrumentation 构建通过，Z 新增实际资源检查的 instrumentation 构建通过。
- 用 AAPT2 读取实际 APK Manifest，确认 fullBackupContent / dataExtractionRules 均已引用资源。ADB 保留数据安装后，AA `FullBookAssetsTest` 三项全部通过（0.271 秒），覆盖包中两代规则、33 篇79则和不混入运营图／模型本体：`/tmp/zhuangzi-android-backup-AA-device.log`。仅证明配置打包生效，不代表 OS 云恢复／设备迁移端到端或 Play 购买恢复已通过。
- 最新开发 APK SHA-256 `9a4e05a44c144c68236d391a5eb696bcd79422002a6da7796ad7bdf8aa51c8e7`。Android 官方依据：https://developer.android.com/identity/data/autobackup 。经验已记录到上线技能 L113。
- `git diff --check` 通过；技能 quick_validate 仍因当前 Python 缺 PyYAML 未运行成功，不记为技能结构校验通过。商店连接恢复、协议／声明、签名、隐私接收方、真实商店支付及完整下载验收仍待完成；未提交审核，目标 active。

## 最新续轮：Android 音色入口及原生试听验收

- 上轮分类：有效进展（故事基线检查与防退化测试）。本轮先尝试恢复商店工作；原 Chrome 8 调用超时，重新查询明确返回浏览器不可用，当前浏览器清单中也不再存在 8。没有改用其他登录身份、没有重新提交或重传。已请求用户恢复正确 Chrome 连接。
- 上一商店轮记录的 1.0 文案、书籍分类、副标题及五张 1206×2622 运营图已保存；其证据和源文件见 `Products/Zhuangzi/Store/Artwork/ios-campaign-v1.md`。本轮未能重新读回。内购审核图／说明、App 免费下载定价向导和 App 自身地域在断连前尚未完成最终保存验证，不能当作完成；内购 5.99 定价不等于 App 免费下载定价。
- 发现 Android 当前 FullBookHome Settings 未接入引擎已有的四种音色，补上选择、短句试听、选择持久化和停止试听。中文设置不显示英文试听；未准备资源时仍先明确征求约 175 MB 下载同意，拒绝不发声，切换页面停止旧试听。原文阅读的选音色入口仍未增加，不声称功能与 iOS 完全一致。
- V 构建 debug、instrumentation APK 和庄子 7 项单测通过：`/tmp/zhuangzi-android-voice-V-build.log`。新增原生测试后 W instrumentation 构建通过：`/tmp/zhuangzi-android-voice-W-build.log`。U 首轮因访问引擎 private companion 常量编译失败，修正为当前公开 state 中的模式值后通过；不是引擎故障。
- ADB 保留数据安装后，X 原生测试在 Pixel 8 上 `OK (1 test)`，7.107 秒：正文朗读由试听替换，英式／澳式两次真实模型生成、选中 ID、Preview 模式与句子隔离正确；停止后段落清空，无效音色被拒绝。日志 `/tmp/zhuangzi-android-voice-X-device.log`。没有重新下载模型，使用此前校验的本机资源；不是商店安装或付费验收。
- 最新开发 APK SHA-256 `69951bb68ade4310e203e6cd2577242004306eedf7aa028781bedd34551459a7`。新增 Compose 四音色选择测试已编译，但手机确认为 Dozing，本轮未执行它，不把原生测试当作设置页点击通过。`git diff --check` 通过。
- 仍须真实渠道商品／购买／恢复、独立签名和最终包检查、完整下载与续传验收、网站部署与隐私／内容分级、Android 实际界面与运营图、商店草稿读回和最终提交。Apple 新协议、Play 声明及分析接收方仍待用户响应。目标保持 active。

## 最新续轮：官网入口与数据披露草稿

- 上轮分类：有效进展（Android 实际资源排除回归、独立签名和价格 schema）。本轮在官网仓库新增庄子产品页、支持页、测试版隐私草稿，首页及 Products 列表均接入，未改道德经已有用户修改。未 push、未部署，不把本地路由称为线上支持链接。
- 页面沿用公司品牌，design-taste-frontend 保留式设计，真实 iPhone 阅读／故事截图与既有生成梦蝶母图；不放伪造下载按钮。Astro Image + Sharp 生成四张 WebP，合计约 184 KB，原始约 7 MB；只优化网页传输，不修改故事或设备界面。
- 官网 26 路由 build 及生成 HTML 回归检查通过。桌面真实浏览器图片、FAQ 展开和产品导航通过；最初 390px PNG 版无横向溢出。最终压缩版 desktop 通过，但后来 viewport override 没生效、仍 1920px，不将它误报为最终手机验收。已恢复 viewport。详细记录：官网 `docs/zhuangzi-prelaunch-2026-11-06.md`。
- 隐私页明确 test-build draft，noindex 且从 sitemap 排除。代码确认为分析偏好开关未接 transport；iOS 本地 MetricKit 报告无上传。已询问用户是否有既有统计项目，不能以无登录或本地 TTS 推出没有其它第三方数据行为。正式政策／数据安全表仍待最终 SDK、接收方、留存和删除审计。
- 网站本地预览进程 session 80486；URL `http://127.0.0.1:4321/zhuangzi`。截图 `outputs/zhuangzi-launch/website-desktop.jpg`、支持页手机基线 `website-support-mobile.jpg`。误用 mobile 文件名的后续 1920px 截图已改名为 `website-desktop-viewport-attempt.jpg`。
- 仍未创建 Play App（政策／出口声明待用户确认）、未解决 Apple 协议／Distribution 签名、未取得真实商店支付／恢复及最终分发安装证据。未提交审核；目标 active。

## 最新续轮：实际包资源瘦身与发布接线

- 上轮分类为有效进展（原生暂停修复和真机通过）。本轮发现产品目录整体作为 assets，会把 iOS 运营图、README 和制作说明一起打入 Android APK；新增实际安装资源排除测试 O 先红，按运行白名单生成 assets 后 Q 转绿。实际包 33 篇／79 则内容、资源排除与本地朗读共 3 项通过，`/tmp/zhuangzi-android-assets-Q-green.log`。
- 新 APK SHA-256：`afc5983791b37604050d7363d37c71dd676d1d6844a5b5241e78eb922ec3a437`。运行 assets 12 个，1512615 字节，不含运营图或模型本体，保留声音交付清单与许可证。arm64 六个原生库 ELF LOAD p_align 均 16384；尚不能当最终 AAB 的完整 16 KB 兼容性结论。
- 独立 `ZHUANGZI_ANDROID_*` 上传签名变量已接线，不继承 Chang Dao 凭据。S Debug 构建通过；T 独立签名检查在缺凭据时按预期拒绝。没有创建密钥、没有生成签名 AAB。详见 `zhuangzi-android-release-contract.md`。
- 共享 store.schema 仍仅允许 2.99 的旧约束已修正为支持两种产品价格；业务验证器仍要求庄子恰为 5.99，新增错误低价拒绝回归。英文商店文案／审核说明草稿已落盘 `Products/Zhuangzi/Store/listing.en-US.json`，humanizer 精简措辞，未上传；各平台字段长度和价格／故事回归共 12 项通过。
- 手机再次只读确认为 Dozing；未循环重跑 UI、未清数据或更改系统安全设置。Play 政策／出口声明、Apple 协议／分发签名仍待用户处理。官网庄子专用支持与隐私页面尚不存在，不能填入假链接或复用不匹配的道德经隐私声明。
- 尚未提交任何审核。本轮发布技能促使检查实际 APK 而非只检查源码配置，新增 L112 记录这次素材泄漏经验。完整目标保持 active。

## 最新续轮：Android 真实合成与暂停修复

- 上轮分类：有效进展；本轮继续改变产品代码并取得新的真机证据，不将状态复述算作发布完成。
- 更正下方旧进程记录：Android E 已终态超时，非继续运行。下载保留了约 8 MB 已校验分块；之后 JobScheduler 未见活动下载任务，不能因为 App 进程存在就称仍在下载。
- 同手机真实 Range 探针 I：256 KB、HTTP 206、Content-Range 和字节数正确，用时 9660 ms；`/tmp/zhuangzi-android-transport-probe-I.log` 为 `OK (1 test)`。Mac 同域名 1 MB 约 0.99 秒；只证明手机该次路径慢，不确定归因 Wi-Fi、代理、系统或 CDN。
- 为隔离下载与引擎，使用已有且三文件摘要均与公开 manifest 一致的 Melo 资源，经 USB 放入本 App staging 区。未写 ready 标记；正常模型管理器自行校验 175420465 字节并发布 ready。此操作只用于原生播放验收，**不能算公网全量下载或续传验收**。
- J 真机复现暂停后状态从 Paused 回到 Playing。K 将 model/progress 的 StateFlow 更新改为原子更新并隔离旧播放代次后，进一步复现暂停中 Error：AudioTrack 阻塞写被暂停打断会返回 0。保留写入偏移、暂停时等待恢复，不将该返回判为合成失败。
- L 真机原生朗读完整通过（7.957 秒）：`/tmp/zhuangzi-android-native-pause-L.log`。M 增强了首次文字进度、暂停中状态持续保持及文字进度冻结断言；同轮原生朗读和实际包双语 33 篇／79 则内容通过。M 三项中 UI 门槛一项失败，不能写整轮通过：`/tmp/zhuangzi-android-native-final-M.log`。手机 `dumpsys power` 为 Dozing，独立 N 门槛复测仍无 Compose hierarchy，已请求用户解锁亮屏；未清数据或改整机锁屏设置。
- 本地 shared platform 42 项及庄子 7 项单元测试通过：`/tmp/zhuangzi-android-pause-M-build.log`。开发安装不等于 Play 分发安装或沙盒支付。
- 本轮实际开发 APK SHA-256：`20ecb713af05ad136a9c122e759013be46cc33083ec229cde896493a0966eb30`。钥匙串仍只有 Apple Development 和 macOS Developer ID 身份，没有可用 Apple Distribution；Connect 网页登录不等于可签名上传。`git diff --check` 通过；上线技能 L111 已补充暂停竞态经验，quick_validate 因系统 Python 缺 PyYAML 未执行成功，不宣称结构校验通过。
- iOS 五张 Forest & Champagne 英文运营图已导出 ZIP、逐张目视核验及尺寸／ZIP 校验，尚未上传。来源、文案与摘要见 `Products/Zhuangzi/Store/Artwork/ios-campaign-v1.md`。仍需朗读画面及 Android 原生素材。
- Chrome 当前确认：Apple 庄子 IAP 已保存，仍准备提交且审核截图空；Play 创建表已填 en-US、免费 App（内购解锁）、包名可用，政策与美国出口声明待用户审阅确认，尚未创建。截图：`outputs/zhuangzi-launch/play-create-declarations.jpg`；保留原 tab 交接，不代勾声明。
- 仍须完成：下载断点与后台恢复全量验收、亮屏 UI、真实商店支付／恢复、分发签名与渠道安装、隐私和 App 地域、最终运营图上传及审核提交。内容／商店 release 门禁仍 draft，不通过改旗标冒充完成。目标 active。

## 最新续轮：商店配置与真机门槛验收

- 上一轮为有效进展：全书中文审阅稿与资源一致性测试，以及 iPhone 已读 UI 回归完成。iPhone hosted 六项、阅读层与逐故事两项 UI 均通过：`/tmp/zhuangzi-story-readmarks-review-C.xcresult`。另有三章选择／第四章门槛 UI 通过：`/tmp/zhuangzi-ios-paywall-ui-A.xcresult`。开发安装，不是新 TestFlight。
- Apple 实际非消耗型商品已创建：`com.rockhammerlabs.zhuangzi.fullaccess`，Apple IAP ID `6831237164`，App ID `6803124457`。当前美国基准价 $5.99 已保存；其他地区使用 Apple 换算。销售范围已保存为 174/175，唯一取消中国大陆；Family Sharing 未开启。显示名 `Full Zhuangzi`，描述 `Unlock all chapters, stories and narration.` 已读回。配置证据：`outputs/zhuangzi-launch/apple-iap-configured.jpg`。未点添加以供审核，仍缺审核截图、真实商品加载与购买／恢复验收。IAP 地域不等同 App 本身地域完成。
- Android B 轮已确认终态：12m14s，三项中内容一项通过、两项失败。门槛为旧 Espresso 对 API37 的反射不兼容；原生朗读测试为下载超过 720 秒，未走到播放。UTP 失败清理后 `run-as` 已显示 unknown package，不能把这轮当断点续传成功。
- 使用已编译的新 APK（显式 Espresso 3.7.0）重新安装后，直接执行单项 instrumentation，不经 UTP 清理。Pixel 8 的 `chooseThreeThenFourthLocksButChosenStillOpens` 已返回 `OK (1 test)`：`/tmp/zhuangzi-android-gate-direct-D.log`。这覆盖开发包门槛，不是 Play 支付。
- 原生朗读直接测试 E 正在执行：session `46960`，`/tmp/zhuangzi-android-native-direct-E.log`。后续轮询同一进程；若超时，保留应用和下载分块，等待 worker 并再次核对，不再重新下载或用空目录冒充 ready。
- 已将 UTP 清理大模型下载现场及 Espresso API37 兼容经验写入上线技能 L110；quick_validate 因当前 Python 缺 PyYAML 未能执行，不能记为技能结构校验通过。项目 `git diff --check` 通过。
- 仍须完成 Android 真正本地合成／播放、两平台分发安装与沙盒支付、App 自身地域／隐私／元数据、最终商店运营图、签名上传及审核提交。目标 active。账户持有人接受 Apple 新协议的步骤仍不能代行。

目标：iOS / Android，英文设备端模型朗读，中文不提供朗读；任意三章免费选择，5.99 USD 一次解锁全书。沿用全球暂不含中国大陆的市场范围。

## 本轮确证

- 先前一轮为内容、已读功能的推进，属于有效进展，不是已经完成商店上线。
- iOS 阅读入口已接入独立的三章选择状态及 StoreKit 商品，章节下的所有语言、层与故事共用同一个选择名额。选过仍可重读，不因阅读完毕释放额度。不从书签或朗读进度推导已选名额。
- 第四个未选择章节显示解锁界面；未耗尽前也能购买或恢复。售价只展示 StoreKit 返回的本地价格，不拿占位价冒充可购买商品。
- 商品 ID：iOS `com.rockhammerlabs.zhuangzi.fullaccess`；Android `zhuangzi_full_access`。本地 StoreKit 和商店规格为 5.99；尚未核实两平台控制台售价或可售状态。
- 产品规格已由固定五个免费 grant 改为 reader-choice / limit 3；原 grant 内容仅保留为旧内容元数据，未声明为当前免费权益。
- 六项 iPhone hosted 测试通过（包括任选三章持久化、第四章拒绝、购买放行、真实模型朗读），0 跳过。记录：`/tmp/zhuangzi-launch-trial-A.xcresult`。
- 十七项 Python 项目检查通过。此前九项阅读 UI 测试是在尚未加付费门槛前完成，不能作为本轮付费 UI 验收；需更新选择章节步骤并重跑。

## 仍须完成，不能提交替代

1. iOS 付费门槛 UI 完整测试；Settings 常驻购买／恢复入口；真实商店商品、取消、pending、恢复及退款验收。核对 Release 无审阅绕过。
2. Android 全书阅读与三章选择已接入（见下方续轮记录），英文设备端朗读、进度高亮与完整 UI 验收仍未完成；不可上传不完整版本。
3. 核实两平台账号、App ID、商品 5.99、地域、隐私与内容披露、最终签名构建和安装来源。
4. 从真实完整版本采集各平台截图，再制作质感运营图；用户提供的两张参考图尚未在本轮审阅。不可用生成画面代替未实现功能。
5. 分发测试渠道、购买验收、正式商店资料、审核提交仍未完成；未改商店状态。

保持目标 active。下一步先补 iOS 购买 UI 验收，同时完成 Android 的全书阅读与朗读迁移；不能把本地构建成功等同提交审核或上架成功。

## 续轮：Android 完整内容与权益入口

- 上轮分类：有效进展。此次直接接入共享 Resources，不复制或重新生成审定文稿。目录改为完整 33 篇，提供中英语切换、原文／白话（中文）／解读／逐则故事、书签、上下篇与三章任选门槛。
- Android 三章政策按稳定章节 ID 管理，不按故事、语言或每次进入扣名额；单元测试通过。Google Billing 继续用独立 zhuangzi 商品，显示价格只在目录可用时展示；缺商品不伪装为可购买的占位价。
- Pixel 8（设备 39230DLJH00574）运行 installedPackageContainsBothCompleteEditions 通过，检查实际 APK 内 33 篇与 79 则中英内容，不只是检查源文件。
- 日志：/tmp/zhuangzi-android-fullbook-A.log；/tmp/zhuangzi-android-fullbook-device-B.log。首次 offline instrumentation 缺 UTP 依赖，正常联网解析后测试成功，不是产品失败。
- 最终 debug APK SHA-256：59ac92a128cb136d94b4b45fe34d823112521177467bca0fea867c6366c93191，已通过 ADB 安装并发送启动指令。不是 Play 安装，也未验证支付。
- iOS Settings 现在常驻购买与恢复入口，构建通过：/tmp/zhuangzi-ios-settings-commerce-A.log。尚须付费 UI 回归。
- Chrome 8 已确认 App Store Connect 登录；庄子 App ID 6803124457，iOS 1.0 准备提交。页面显示 Developer Program 更新协议待账户持有人查阅／接受。已告知用户；未代接受，未更改商店状态。
- 两张用户附件已审阅：都是登录控制台截图，不是设计参考图。运营图应重新以实际功能截图设计。
- 仍未完成：Android Melo 模型播放／准备流程／高亮、Android UI 验收、两平台沙盒支付与最终签名分发验收、商店售价配置、运营图、审核提交。目标保持 active。

## 续轮：Android 原生朗读接线与运营素材

- FullBookReader 已接入 core:platform 的 MeloSpeechController（不使用 AndroidSpeechController 系统语音），英文显示 Listen／准备进度／Pause／Resume／Stop；中文无朗读入口。篇章、故事、阅读层及语言切换会停止旧播放。准备资源需先明确同意约 175 MB 的下载，并提示可能用流量。后台下载就绪不在非前台发声。
- NarrationHighlight 依据分句布局定位到当前段落，保留已读前缀，不把重复句子染到另一段。新增两项高亮单测；Android 七项单测通过，编译通过，尚不能代替真实音频验收。
- 原生真机 A 轮：/tmp/zhuangzi-android-native-device-A.log。安装包内容检查成功，下载超过 240 秒测试上限失败，未到朗读阶段，不能标记通过。
- B 轮在 Pixel 8 运行中：exec session 63324，日志 /tmp/zhuangzi-android-native-device-B.log，测试上限改为 720 秒。必须先轮询这个句柄／日志确认终态，不重新启动下载。Gradle UTP 在重装后数据目录曾由百 MB 降回小于 2 MB，因此不能声称跨这次重装保留了已下载数据；以后单独 rerun instrumentation 用 adb 保留数据方式，不再无谓使用清数据的整套 connected task。
- B 轮 ChapterGateUiTest 在 Espresso 的 InputManager.getInstance 反射处失败，是测试框架 API 37 兼容问题，非门槛断言失败。项目已显式加入 androidx.test.espresso.core（catalog 3.7.0），避免 Compose 传递旧版。官方修复说明：https://developer.android.com/jetpack/androidx/releases/test#espresso-3.7.0。修正后待重新验收，不可把旧失败当成功。
- C 构建（不安装、不干扰当前下载）：exec session 80420，/tmp/zhuangzi-android-narration-final-C.log。包含上述 Espresso 依赖与最新前后台处理。
- 新增 ChapterGateUiTest（独立 SharedPreferences，不消耗用户三章名额）检查前三篇选择、第四篇无 Listen 且有购买和恢复、第一篇重开。尚待兼容修正后的真机通过。
- 内置 imagegen 已生成并目视验收无字运营背景母图：Products/Zhuangzi/Store/Artwork/dream-butterfly-portrait-v1.png，1024×1536。深墨绿／香槟金梦蝶，为真实截图排版留白，不含虚构 UI；提示词见同目录 README。不是最终商店截图，未上传。
- 目标仍 active。协议仍需持有人接受；商店定价、真实沙盒支付、签名分发、最终运营图与提交审核未完成。
