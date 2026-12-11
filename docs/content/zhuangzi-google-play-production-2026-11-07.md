# 庄子 Google Play 首发记录（2026-11-07）

Android 1.0.0（5）已提交 Google Play 正式审核。2026-11-07 17:58（UTC+8）从庄子[发布概览](https://play.google.com/console/u/0/developers/9084901857054452578/app/4975742349585866787/publishing)读回「正在审核中的更改」，生产轨道版本 5 列在其中。**未获批准或公开发布**；iOS 未操作。

## 本轮最新控制台读回

- **生产版本**：正式版轨道 `4698348711543669355` 的 release `1`，发布概览列出 `5 (1.0.0)`「开始全面发布」。预览无阻断错误；仅有未上传原生调试符号提醒，ReTrace 映射已附。核对后通过「提交 12 项更改以供审核」及确认框送审，已在审核中列表读回该版本。地区复核「已定位 (177 个)」，包含港澳台和其他地区，唯一未定位为中国大陆。发行方已明确批准首发审核通过后自动上线，自管式发布保持关闭。
- **支持信息**：图书与工具书分类不变。商店联系资料的第一次「保存并发布」只打开确认框，背后页面会先显示输入内容；确认框内再次保存后才显示「已发布更改」，信息中心随后解锁生产任务。公开支持邮箱 `hello@rockhammerlabs.com`，支持页 `https://rockhammerlabs.com/zhuangzi/support/`，未填可选电话号码。
- **审核访问**：`zhuangzi_full_access` / `lifetime` 保持原价。促销 `131681103` 含三个一次性审核码，07:06 UTC 起、2027-02-07 00:00 UTC 止，生效后读回可暂停。Google 拒绝表单预填的过往 GMT 起始时间，修正后才创建一次。三个码只写入 Play 私有「登录详细信息」并保存，提供通过 Play 兑换及应用内 Restore Purchases 打开全书的步骤。没有兑换任何一码、改变售价、公开发码或用试读充当全书访问。
- **声明**：App content 实读 11 项已处理、无待办。IARC 保存摘要：北美 ESRB Teen、PEGI 12、巴西 14、德国 USK 6、IARC 通用 12、韩国及俄罗斯 12。文本确有寓言暴力、非性裸身、轻度语言、酒精和讽喻，未按互动赌博或图像血腥申报。目标受众 18+，未勾选额外限制 Play 判定未成年用户；应用级交易者身份继承账号，可选服务条款 URL 留空。
- **数据安全**：最终预览及已处理状态已核对。交易记录为收集、可选、非临时，用于应用功能（用户发起的 Play 购买与恢复，无卡号或自建验单端）；诊断为收集及分享、非临时、不可关闭，用于技术诊断（Play 分类「分析」）；其他个人信息为可选语音下载的连接 IP 等，收集用途为资源交付及安全，分享用途为 Cloudflare 网络安全，未声称只在内存中处理。全部传输加密，不提供应用账号；未声明第三方交易记录或诊断可由本应用删除。不是开启产品使用统计，不包含阅读内容、书签、生成音频、广告 ID 或物理定位数据。
- **Cloudflare 只读**：模型域启用，桶 `changdao-models-production` 的 Data Access Logs 为 Disabled；账号级 Logpush 无任务；`rockhammerlabs.com` 域级未启用 Logpush。未更改设置或查阅原始日志。没有开发者配置的上述日志出口，不意味着 Cloudflare 不处理或不保留网络安全数据；[Cloudflare 隐私说明](https://www.cloudflare.com/privacypolicy/) 区分 Customer Logs 与其网络安全数据，按 [Play 数据安全口径](https://support.google.com/googleplay/android-developer/answer/10787469) 申报。
- **真机验收**：既有内测轨道 `4700913100543038830` 的 release `3` 引用相同 AAB5。用户从 Pixel 8 上的 Play 商店点更新，17:51（UTC+8）原位升级为 `com.rockhammerlabs.zhuangzi`、`versionName=1.0.0`、`versionCode=5`、安装来源 `com.android.vending`；保留原首次安装时间。冷启动正常，第四篇可用，设置内 Restore Purchases 返回 `Purchase restored. The full book is unlocked.`，已有全书权益及 `Free chapters chosen: 1/3` 不变。没有卸载、清数据、新购或兑换审核码。首次语音下载和新测试购买／取消的已验收证据仍属 4；未把同安装恢复记为重装恢复。
- **送审校验**：4 与 5 的本地 AAB 摘要分别匹配对应产物；按各自 R8 映射还原 Billing 控制器及两个回调类后，规范化的 560 行 DEX 指令／字段摘要一致（SHA-256 `4ac199c98e644733c1dd0ea8bd40c83b1aa3afd6ca3dae4e7284c8f07c5f4c09`）。结合文案改动记录，复用 4 的购买／取消证据，另有 5 的 Play 安装和恢复实证。`--release --release-platform google-play` 及 17 项产品契约测试通过。未重建、重签、重传，也未改 iOS 商店状态。

以下为此前准备和草稿证据；其中待办和未提交状态均为历史快照，以上述读回为准。

## 正式候选与发布配置

- 庄子：`com.rockhammerlabs.zhuangzi`；Play App `4975742349585866787`；内部测试轨道 `4700913100543038830`。内测版 4 的真机朗读、取消、零扣费测试购买和同安装恢复已验收，不等于 5 已验收。
- 唯一已上传的 1.0.0 (5)：`artifacts/zhuangzi/releases/1.0.0-5/zhuangzi-1.0.0-5-ecc91be3.aab`，44,051,718 bytes，SHA-256 `ecc91be32369f8ab1571cc7acdcb143c83030a0359d3ab12a737050d6cc8f9f1`。生产轨道 `4698348711543669355` 的草稿 `1` 重开已读回 5、ReTrace 映射、SDK 26/37、四 ABI 和英文说明。Play 预估新安装 11.7 MB；不是包上传体积或另行下载的声音资源。中间同版 `7be71525` 不可上传。
- 免费安装，`zhuangzi_full_access` / `lifetime` 一次性解锁，美国基准价 US$5.99；不是订阅。任意三篇试读；无应用账号。英文默认商店资料（图标、置顶图、7 张截图）已保存，现有素材仍符合本次实际功能。
- [生产国家／地区](https://play.google.com/console/u/0/developers/9084901857054452578/app/4975742349585866787/tracks/production?tab=countryAvailability)：176 个单列国家/地区加「其他国家/地区」，控制台合计已定位 177 个；未定位 1 个，实际为中国（大陆）。香港、澳门、台湾逐条已定位。内测与商品可购买地区不是生产分发地区。首发不设置百分比灰度，参见 [Play 国家和地区](https://support.google.com/googleplay/android-developer/answer/7550024) 与 [首发流程](https://support.google.com/googleplay/android-developer/answer/9859348)。
- [发布概览](https://play.google.com/console/u/0/developers/9084901857054452578/app/4975742349585866787/publishing) 显示尚未送审。Play 实际拒绝首次开启自管式发布；[官方说明](https://support.google.com/googleplay/android-developer/answer/9859654)确认首发不适用。现为关闭，审核批准后会自动上线；现有本地手动发布计划不代表 Play 允许。送审前需发行方确认这一后果，且全部门禁完成。
- 隐私政策、广告、广告 ID、政府、金融、健康六项已保存；图书与工具书分类和 `hello@rockhammerlabs.com`／[庄子支持页](https://rockhammerlabs.com/zhuangzi/support/) 已保存。默认英文商品详情由草稿转为发布概览待送审，未改正文与七张截图；按 [Play AI 素材声明](https://support.google.com/googleplay/android-developer/answer/17262077) 仅标注已确认由 imagegen 生成的应用图标与置顶大图。生产预览原有「缺少完整说明」错误已消失，只剩完成信息中心设置的阻断和缺原生调试符号的非阻断警告。

正式版说明（en-US）：

> Read Zhuangzi’s 33 chapters with reflections and 79 stories. Choose any three chapters to try free. Listen in English offline after a one-time voice download. A single purchase unlocks the full book.

审核访问说明草稿（[Play App content](https://support.google.com/googleplay/android-developer/answer/9859455)）：

> No app sign-in is required. In Wander, open any chapter and tap Choose this chapter; up to three distinct chapters are free, including their text, reflections and stories. Full-book access is an optional, one-time Google Play purchase. The unlock and Restore Purchases controls are available in Settings. For English narration, open a chapter and tap Listen. Accept the voice download (about 175 MB; Wi-Fi recommended). When it finishes, the chapter starts playing; subsequent narration runs on-device and can work offline. Chinese text is available, but narration is English only.

实际「登录详细信息」明确要求审核员能访问全部内容，不会新建账号、自费购买或靠试用版审核。没有登录不代表全书无限制；不要将上述普通试读说明当作已提供完整审核访问。Play 促销入口要求接受 [促销代码条款](https://play.google/promo-code-developer-terms/)，条款明确允许早期审核用途。待发行方确认后，仅为 `zhuangzi_full_access` 创建小批一次性审核码，验证可兑换条件及恢复路径，再将其放入 Google 私有审核说明；不记入 Git、日志或公开文案，不修改 SKU 定价或付费开关。以实际 Console 可用性为准。

App content 实读仍待：登录详细信息、内容分级、目标受众、数据安全、应用级交易者身份。目标受众表单以已完成登录详细信息为前置，按已确认成人定位填写，不等于官方内容分级。IARC 页要求 [接受条款](https://web.iarcservices.com/terms)，尚未接受。实际 AAB 中有文本／朗读可涉及的历史暴力、饮酒、文字裸身、一次掷骰赌博及自杀叙述，不能把没有互动游戏、图片或鼓励行为误答为文本完全没有这些主题；按实际 IARC 题项核对上下文，不预猜分级。账号已声明交易者，应用默认继承；应用级保存待发行方确认，可选服务条款网址不能用未核实适用的其他产品条款代替。

## 数据安全填表依据

| 字段 | 可据实填写或当前证据 | 未确认的边界 |
| --- | --- | --- |
| 账号／广告 | 无庄子账号注册、无广告，Google Play 自有账户用于购买。应用不接触银行卡号码或银行账户 | 不将支付服务例外外推到 Billing SDK 的诊断或购买数据 |
| 阅读、书签、收听与 TTS | 阅读、书签、生成语音本机处理；没有开发者使用统计传输。用户可以不下载模型仍阅读 | 不据此选「不收集任何数据」 |
| Billing 诊断 | AAB5 内 `billing.properties=9.1.0`。实际 AAR 的 `zzdt` 创建 `PLAY_BILLING_LIBRARY` CCT 传输并调用 `Transport.send`，该标识及 CCT 后端保留在最终 R8 包。CCT 添加 API/设备型号、系统构建、网络类型、系统 locale 国家/语言、SIM 运营商和应用 build，属于运营诊断证据 | 系统 locale 不是设备物理位置，OS build fingerprint 不是广告 ID；不能仅凭字段名断言唯一 ID 或把购单 token 当成 CCT 日志字段。SDK Index 未提供版本对应逐项数据表，需继续核实用途、共享与保留范围 |
| 模型下载 | 只下载固定资源，不上传阅读正文、生成音频、购买状态或书签。Cloudflare 只读证实 `models.rockhammerlabs.com` 是 `changdao-models-production` 的启用自定义域，TLS 最低 1.2。请求会暴露连接 IP 和时间，官网已披露 | 尚未读取桶的 Data Access Logs、域及账户级 Logpush 实际设置。Cloudflare 文档所列七天是该桶日志功能开启后的留存，不可套作实际配置或推断完全不留存。Google 要按 IP 的实际使用分类，不自动当作定位 |
| 隐私政策 | [庄子隐私政策](https://rockhammerlabs.com/zhuangzi/privacy/) 实际可访问，区分 Cloudflare、商店支付、使用统计关闭。候选 5 设置页明确阅读与收听不用于统计，Google Play 可能收集购买诊断 | 不承诺删除第三方商店记录或未经核实的 CDN 日志；不要把无应用账号当成所有数据都可从应用删除 |

Play 第 4 步已保存**草稿**：存在应披露数据、传输加密、无应用账号创建／外部账号登录；可选删除机制未作未经支持的声明。数据类型列入交易记录与诊断；交易记录已按收集、非临时、可选、应用功能完成草稿。支付确认与恢复只经 Google Play，无自建验单端；未把用户直接发起的支付当作广告共享或银行卡采集。诊断的具体共享／用途和 CDN 类型未定稿。实际 CCT 主／兼容目标均为 HTTPS Google 域；R2 资源 HTTPS，TLS 1.2。没有观察真实用户载荷。

Google [Data safety 定义](https://support.google.com/googleplay/android-developer/answer/10787469) 区分设备内处理、设备外临时处理、收集和共享；SDK 设备外传输也适用。Cloudflare [R2 Data Access Logs](https://developers.cloudflare.com/r2/buckets/data-access-logs/) 和 [Logpush 范围](https://developers.cloudflare.com/logs/logpush/logpush-job/api-configuration/) 是配置依据，不是该账户设置证据。本轮使用 Wrangler 官方现有认证做 `GET`，R2 桶元数据 200 无日志配置字段，账户和域 Logpush 都是 403；Cloudflare 网页需登录。未提高权限、未读取原始请求或修改日志设置。待只读核对设置并确认 Billing 使用范围后完成问卷，未提交最终答卷。
