# 庄子候选包与送审检查

## 研发交接补充（2026-12-11）

下方商店与候选状态是历史证据，本轮未登录控制台重查。接手先读
[双端研发交接](../DEVELOPMENT_HANDOFF.zh-CN.md)，不要从“等待审核”推断今天的线上状态。

合并后 main `3c9c7a9` 的实际生成设置读回庄子为 `1.0.1 (11)`：
`MARKETING_VERSION` 继承共享的道德经 `1.0.1`，庄子只单独指定构建号 11。
这与下方历史发行的 `1.0.0 (11)` 不同。已定位配置来源，但本轮只做交接，未改版本接线、
归档或上传；下次发布前先按产品独立确定版本并核对最终产物，不复用历史版本身份。

## 当前候选与远程边界（2026-11-08）

| 平台 | 当前本地产物 | 实际SHA-256 | 目前达到的状态 |
| --- | --- | --- | --- |
| iOS 1.0.0(11) | `artifacts/zhuangzi/releases/1.0.0-11/ios-export/Zhuangzi.ipa` | `5d44a458bcf44273f3311379d06079b64cd55f067cb67422c622f05a124f93e1` | 本地回归、TestFlight 真机阅读及朗读通过；11:57 与原 Full Zhuangzi 一起送审，两项等待审核；通过后自动发布，尚未公开 |
| iOS 1.0.0(10)，历史基线 | `artifacts/zhuangzi/releases/1.0.0-10/ios-export/Zhuangzi.ipa` | `f7e052611ebefbff920d8fa148e9056c1a8a1e99748b772673a907a9096d6beb` | 11 月 8 日旧联合审核单已按授权取消，两项均已移除，未公开。发行方曾报告 TestFlight 恢复成功 |
| Android 1.0.0(5) | `artifacts/zhuangzi/releases/1.0.0-5/zhuangzi-1.0.0-5-ecc91be3.aab` | `ecc91be32369f8ab1571cc7acdcb143c83030a0359d3ab12a737050d6cc8f9f1` | 18 项单测、Release lint、R8、签名与 16 KB 包检查通过；Pixel 8 Play 原位升级、冷启动和恢复已核验；正式版已送审，未公开发布 |
| Android 1.0.0(4)，历史内测基线 | `artifacts/zhuangzi/releases/1.0.0-4/zhuangzi-1.0.0-4-70695844.aab` | `706958443d2bca24a8618ca4a1005238522aa989549708c7013394883663f00c` | Play 内测真实更新；Pixel 8 首次下载同意、自动朗读和系统语音输出、US$5.99 零扣费取消／购买／同安装恢复已核验 |

用户已开放庄子商店和真机操作。Apple Build 10 已从 iPhone TestFlight 打开；发行方在系统验证后报告恢复成功，未取得新测试订单。Play 轨道 `4700913100543038830` 的版本 4（Console release ID `2`）是先前支付／朗读证据，当前 Pixel 8 实读 `com.android.vending` 安装的版本 5。Android2在发行包实测中复现JNI崩溃，3为修复中间候选，**2／3均不可再作为上传候选**；不要误用非版本化Gradle输出。

2026-11-08，发行方确认取消 iOS 1.0（Build 10）和 Full Zhuangzi 的原审核单以先打磨 UI。已实读两项「已移除」；未改内容版权、隐私标签或地区。按新版本实际状态重新核对发布选项、构建和首个内购。详见 `zhuangzi-app-store-production-2026-11-07.md`。

上一轮 Android：Play 已接收唯一候选 `ecc91be3`，生产 release `1` 回读版本 5、ReTrace 映射及 176 个单列市场加「其他国家/地区」，唯一未定位为中国大陆。不要重复上传或上传同版中间产物 `7be71525`。数据安全、审核全书访问、内容分级、目标受众和交易者均保存。内测 release `3` 的同一个 AAB5 已通过本版 Play 安装和同安装恢复；Android 送审门禁通过，17:58（UTC+8）正式版读回审核中。发行方已确认首发审核通过后自动上线。详见 `zhuangzi-google-play-production-2026-11-07.md`。

本地实测、真实Android截图7张、候选身份与限制见`zhuangzi-android-local-qa-2026-11-07.md`。专用AVD保留供复用，不复用其他产品用户数据。恢复商店操作后先读回既有远程状态，避免重复提交。

详情与本地隐私证据见最新 `zhuangzi-launch-progress-2026-11-06.md`、`zhuangzi-native-license-audit-2026-11-07.md` 和 `zhuangzi-privacy-inventory-2026-11-06.md`。Play 英文商品详情含图标、置顶大图、7 张手机截图及文案，已保存并刷新读回；Play 同安装恢复成功不等于重装恢复，iOS 新购买和恢复未验收，SDK／CDN 数据边界、商店隐私及正式配置仍未全部完成，store.status 保留 draft。

2026-11-07后续仅修正发布元数据：本地Google首发计划从不适用的10改为100，表示选定地区全部符合条件用户；[Google官方](https://support.google.com/googleplay/android-developer/answer/6346149?hl=en)不支持首次发布百分比灰度。手动发布／除CHN范围不变，未改控制台。Android4包内Store/store.json仍是构建时10的历史draft，包摘要和已验证可执行内容保持冻结；不得把该历史值当作远程实际发布方式，原package-audit源码相等结论限于其生成时快照。iOS10未包含store.json。此元数据更正不构成新包上传或渠道验收。

## 顺序

1. `--release-artifact`检查内容已定稿、产品身份、资源下载同意与预算、统计状态和商业配置；Android另执行独立签名检查。通过只允许生成候选包，不代表批准发布。
2. 候选包上传内部测试。首次Play商品页明确要求先上传带BILLING权限的包，否则不能创建一次性商品。候选包允许store.json仍为draft，以免产生“先配置商品才能构建、先上传才能配置商品”的循环。
3. 完成两端商店资料、隐私政策与支持页、平台截图及真实渠道安装/购买/恢复验收；核对最终构建与上传的候选包身份。
4. Android 独立提交前执行 `python3 scripts/validate_product_specs.py --spec Products/Zhuangzi/product.json --release --release-platform google-play`，Gradle 的 `:apps:zhuangzi:validateZhuangziSubmission` 使用同一门禁。要求匹配最终 AAB 的摘要、地区与自动上线授权、全量政策声明、审核访问和实际 Play 渠道安装/恢复证据；只改文案的后续候选仍需本版渠道安装和恢复才能复用原购买／取消测试。双平台不带 `--release-platform` 的 `--release` 仍要求 `store.status=ready`，不会因 Play 单端进展而把 iOS 草稿改成 ready。

## 接线

- Android preReleaseBuild依赖validateZhuangziReleaseProduct及validateZhuangziReleaseSigning，不依赖入口任务名是否含Release。因此bundleRelease与更上层聚合构建均不能漏过检查。
- Android bundleRelease／assembleRelease另依赖最终R8输出的validateZhuangziNativeMapping，拒绝TTS JNI类型／字段改名；不把identity字段行的缺失当删除。此门禁不代替实际安装后的模型初始化／生成。
- 庄子首发的googleInitialRolloutPercent契约只允许100（代表所有已选地区符合条件用户，不要求Console存在首发百分比控件），草稿／候选验证均检查；不限制日后更新通过单独发布计划分阶段推进。
- iOS正常Release归档运行--release-artifact。历史ALLOW_DRAFT_TESTFLIGHT仅供显式内部测试，内部导出必须testFlightInternalTestingOnly=true；不能用它证明正式包通过。
- 内部测试专用Build8不可直接关联App Store正式送审；正式包需另递增构建号、正常候选检查并导出非internal-only包。
- 没有自动执行网页送审的本地脚本。人工/代理操作最终提交时仍须核对完整清单；CLI产品契约检查本身不证明交易、网站或商店审核已完成。

## 初次候选验证的历史证据（不代表当前包）

- 新增两个阶段边界测试先失败，实施后22项Python检查通过：`/tmp/zhuangzi-artifact-gate-red.log`、`/tmp/zhuangzi-artifact-gate-green.log`。
- 首个AAB生成时位于`android/apps/zhuangzi/build/outputs/bundle/release/zhuangzi-release.aab`，versionCode1/versionName1.0.0，SHA-256 `24879f091414f01e6bbf7c60379a7c69720b0acd83e1077dc0ca906787b81c83`。**该非版本化输出路径已被后续候选2覆盖，不可再据文件名将其当v1上传／核验**；上传时用上表版本化产物及实际摘要。
- JAR签名验证通过，证书SHA-256为庄子独立上传密钥`64:27:33:E4:29:D7:A5:F2:40:D4:1A:23:48:95:EF:26:68:71:3E:BD:82:6E:0E:02:85:28:5D:59:52:46:29:3A`。自签名/无时间戳的JAR警告不等于签名验证失败，也不等于Google Play已接受。
- 官方bundletool1.18.3 all JAR来源为google/bundletool release，下载摘要与GitHub公布的`a099cfa1543f55593bc2ed16a70a7c67fe54b1747bb7301f37fdfd6d91028e29`一致。validate退出0，dump config显示PAGE_ALIGNMENT_16K。AAB内12个arm64/x86_64 ELF的LOAD均16384对齐且文件偏移/虚拟地址同余。尚非Play生成APK的ZIP对齐或16KB运行时验收。
- 最终AAB Manifest已见BILLING、INTERNET与下载所需权限，无debuggable=true；assets未含ONNX或签名私钥。targetSdk37/minSdk26，备份规则引用存在。完整隐私声明仍须据实际SDK/网络处理填写。

[Google官方16KB检查方法](https://developer.android.com/guide/practices/page-sizes)区分bundle配置、ELF与生成APK的检查；不将其中一项冒充全部通过。
