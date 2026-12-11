# 庄子 Android 发布构建约定

包名 `com.rockhammerlabs.zhuangzi`；当前 versionCode 1、versionName 1.0.0。Debug 直装不属于 Google Play 分发验收。

## 运行资源

`stageZhuangziAssets` 是 Sync 任务，每次按白名单生成运行资源，不递归打包整个产品目录。保留产品规格、Content JSON、Store/store.json、六份完整内容 JSON，以及声音交付清单和许可证。Store/Artwork、商店文案、制作说明与 ONNX 模型本体不属于运行资源。

`FullBookAssetsTest` 在实际安装的 APK 上遍历资源，并检查 33 篇、79 则中英内容及排除条件。增加运营素材后需要重新执行此检查；源码路径正确不能代替最终 APK 检查。

## 购买缓存与系统恢复

App 保留普通阅读数据的系统备份，但 `zhuangzi-purchases.xml` 同时由 legacy `backup_rules.xml` 和新制 `data_extraction_rules.xml` 排除（云备份／设备迁移）。不要将 SharedPreferences 本地 full-access 缓存的备份当成 Play 恢复购买。当前模型文件已在 no-backup 目录；不要为修复缓存而删除合法用户已有数据。

2026-11-06：源码三项规则检查和实际安装 APK 的规则／完整内容／资源排除三项通过，日志 `/tmp/zhuangzi-android-backup-AA-device.log`。未执行真实云备份还原或换机，Play 查询与沙盒支付恢复须单独验收。

## 上传签名配置

庄子不隐式读取道德经的签名配置。构建进程需要以下四项临时环境变量：

- `ZHUANGZI_ANDROID_KEYSTORE_PATH`
- `ZHUANGZI_ANDROID_KEYSTORE_PASSWORD`
- `ZHUANGZI_ANDROID_KEY_ALIAS`
- `ZHUANGZI_ANDROID_KEY_PASSWORD`

密钥文件留在仓库外，口令通过受限本机存储临时注入，不写入此文档、shell 命令参数、Gradle 属性文件或 Git。2026-11-06 用户明确批准后生成庄子独立上传身份：`~/.local/share/rockhammerlabs/signing/zhuangzi-upload/upload.p12`，alias `zhuangzi-upload`。PKCS12、RSA 2048，文件 0600、目录 0700；口令在 macOS Keychain service `com.rockhammerlabs.zhuangzi.android-upload` / account `zhuangzi-upload`。未复用道德经密钥。独立备份尚待所有者安排。

上传证书 SHA-256：`64:27:33:E4:29:D7:A5:F2:40:D4:1A:23:48:95:EF:26:68:71:3E:BD:82:6E:0E:02:85:28:5D:59:52:46:29:3A`。keytool 与 Gradle release signingReport 一致；日志 `/tmp/zhuangzi-android-signing-AC.log`。此证书是上传身份，不是尚未由 Play 核实的 App Signing 证书。

`python3 scripts/zhuangzi_android_release.py` 默认仅校验接线；可显式传 Gradle 任务。启动器从钥匙串读取口令，捕获后只传给 Gradle 子进程环境，不生成密钥、不打印口令、不绕过产品发布门禁。19 项本地回归通过，包括签名启动器缺项拒绝和口令不进入命令参数。当前正常 `--release` 产品校验仍因内容未 release-ready 而拒绝，未生成或上传签名 AAB。

`validateZhuangziReleaseSigning` 可独立做无口令输出的缺项检查，Release preBuild 依赖它。正常 Release 还必须通过产品发布门禁；签名配置存在不能替代内容、统计隐私及商店准备条件。最终 AAB 要检查 SHA-256、jarsigner 验证和实际上传证书指纹，Google Play App Signing 证书另行读回。

## 2026-11-06 证据

- AE／AF：显式opt-in的独立公网下载audit，首进程完成8388608字节，第二进程从该偏移继续，最终175420465字节全部通过正常分块／整文件校验并发布ready。AF为OK(1 test)、276.759秒，`/tmp/zhuangzi-android-public-audit-AF-device.log`。正式HTTP客户端和store，独立no-backup audit目录，不影响用户现有模型，不是WorkManager强杀／前后台UI验收。

- O：实际旧安装包包含 Store/Artwork，新增排除测试按预期失败。
- Q：资源白名单修正后，实际安装包两项内容／资源检查及真实本地朗读一项共三项通过，`/tmp/zhuangzi-android-assets-Q-green.log`，9.723 秒。模型先前经 USB 暂存再由正常管理器校验；此项不覆盖公网全量下载。
- Q APK SHA-256：`afc5983791b37604050d7363d37c71dd676d1d6844a5b5241e78eb922ec3a437`。12 个运行 assets，共 1512615 未压缩字节，不含 ONNX 或 Artwork。修正前仅梦蝶运营背景就多占 2164042 字节，不用这个数代替商店压缩下载大小。
- 对该 APK 六个 arm64 原生库逐个读取 ELF PT_LOAD，p_align 均为 16384。这只检查 ELF 段，不代表最终 AAB、ZIP 页对齐或 Play 兼容性验收全部完成。
- S：独立签名接线后的 Debug 构建和单元测试任务成功。T：没有四项签名变量时，独立签名检查按预期拒绝，不产生分发包。
- 手机当前 Dozing，UI 门槛重验待亮屏；真实 Play 支付、恢复、下载断点和最终 AAB 尚未验收。未上传、未提交审核。
