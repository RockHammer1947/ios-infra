# 庄子 Android：NAS 恢复、本地发行包验收与截图

状态：本地工作已完成。**不是 Play 安装、真机支付验收、上传或送审完成。** 本轮没有控制 Chrome、Pixel 8 或 iPhone。

## 镜像和专用设备

- 按用户明确授权，从 NAS 权威清单恢复 API37 系统镜像至 `/Users/sam/Library/Android/sdk/system-images/android-37.0`；33 文件、3,096,814,536 bytes，逐文件大小与 SHA-256 全部一致。清单 SHA-256：`6e5fcd2c56bc91cbdf222475e40bd0996821d82c110ea3427c5bec6956977e00`。
- 独占 staging 校验后，使用 Darwin 禁止覆盖的原子 rename；未覆盖新文件、重下载镜像、恢复旧 AVD 或其它产品用户数据。恢复日志 `/tmp/zhuangzi-image-restore-20261107.log`。
- 新 AVD `Zhuangzi_API37_16K`，只使用 `emulator-5582`。实际 `getconf PAGESIZE=16384`、`boot_completed=1`；1080×1920／420dpi 视口，4 GB RAM，独立用户数据。不是 Pixel 8 物理屏幕规格的声明。
- `avdmanager` 报镜像缺 `devices.xml`，但创建／启动成功；保留该警告，未据此伪造文件或重新下载。headless 运行，不占共享浏览器／手机。
- 测试结束已退出此AVD的SystemUI demo模式，并仅关闭`emulator-5582`，模拟器进程终态0；AVD磁盘／已下载声音资源保留，下次可冷启动复用。Wi-Fi／流量均已恢复原值1，未停止ADB server或其它设备。

## 最终本地候选

| 项目 | 实际值 |
| --- | --- |
| 应用／包名 | Zhuangzi: Taoist Stories／`com.rockhammerlabs.zhuangzi` |
| 版本 | `1.0.0`，versionCode **4** |
| 不可变 AAB | `artifacts/zhuangzi/releases/1.0.0-4/zhuangzi-1.0.0-4-70695844.aab` |
| AAB SHA-256／大小 | `706958443d2bca24a8618ca4a1005238522aa989549708c7013394883663f00c`／44,049,518 bytes |
| 上传签名 | 庄子独立 key，SHA-256 `64:27:33:E4:29:D7:A5:F2:40:D4:1A:23:48:95:EF:26:68:71:3E:BD:82:6E:0E:02:85:28:5D:59:52:46:29:3A` |
| 本地验证 APK | 从该 AAB 经 bundletool1.18.3 生成的 universal，R8／资源压缩保留，非 debuggable |
| APK SHA-256 | `acec3ecbb6dd25686332fbcf0cafc5935913c8fbd452d6a2ee6240319cf5d8c3` |
| APK 验证签名 | 标准 Android Debug key，SHA-256 `27b735f4b7fc407141ac454c180d3ccdf69d5969fbde5ff197b3d7b522a14041`；**不是正式分发签名** |
| 安装方式 | 显式 `adb -s emulator-5582 install`，不是 Play 安装 |
| 远程最后观察 | Play 内测 v1；Apple Build9 processing。未在本轮重新读回，iOS 本地候选10不变 |

构建／Release lint／最终 R8 名称门禁通过，`/tmp/zhuangzi-signed-aab-4-build.log`。bundletool validate、APK 签名和官方 `zipalign -c -P 16 4` 通过。JAR 的 `jar verified` 仍伴随自签证书、无时间戳及 JarInputStream manifest 排序警告，未隐去或改签。

`package-audit.json` 位于上述4目录：最终16件原生库与此前完整 ELF 检查的候选2逐字节相同；runtime assets 对源码逐件校验，无模型、私钥、运营图，统计 transport 仍 disabled。4的 universal ZIP 对齐已重新检查；**没有声称重新生成／验证了4的全部 split 或 Google Play 最终分包**。

## 发现并修复的实际问题

1. **R8 发行包首次朗读 SIGABRT**。候选2下载完成后，`OfflineTts.newFromFile` 报 `fid == null`；待处理异常明确缺 `OfflineTtsModelConfig` 类型，最终 mapping 中 ModelConfig→av0、Config.model→a。Debug 测试通过不覆盖此问题。对庄子 TTS／GeneratedAudio JNI 边界加 keep，不关闭全应用 R8。以旧 mapping 作负例，新增最终 R8 输出门禁；候选3及最终4实际初始化／生成／播放通过。
2. **深色背景继承浅色角色**。未选导航对比度仅1.917:1；回归先红，改完整 darkColorScheme 和固定深色 SystemBarStyle 后通过4.5:1检查。按钮、导航及状态栏可见；未改内容或阅读布局。
3. **多行标题行距重叠**。32sp标题曾继承24sp行高；为章名、目录及故事名显式设置匹配行高，最终4实拍检查通过。

[Android 官方 JNI／R8 说明](https://developer.android.com/topic/performance/app-optimization/keep-rule-examples)区分默认 native 下行方法保留与原生按名称访问的类型／成员。R8 可省略未改名字段的 identity 行，不能把 mapping 未列字段直接判成删除；门禁拒绝改名／缺关键类型，最终存在性和可用性仍靠实际发行包 JNI 执行证明。

测试工具另有两处误判，未据此修改产品：Debug AndroidJUnitRunner 依赖未混淆 Kotlin，套 R8 APK 会先报 Intrinsics 缺失；改用纯平台 Java instrumentation。Compose 大展开项的无障碍缓存可能陈旧，读取前清缓存并在必要时使用真实触摸滚动；不是“智慧内容不存在”。切回目录可能保持滚动位置，测试先向顶部滚动再断言页头，不把页头暂不在视口当导航失败。

## 实测范围与证据

| 场景 | 观察结果／范围 |
| --- | --- |
| 内容／门禁／资产 | Debug instrumentation 5项通过：33篇中英、79故事、任选3篇／第四篇锁定、恢复入口、四音色选项、无模型及备份购买缓存排除 |
| 纯逻辑／构建 | 8项JVM单测、32项庄子Python检查通过；保留对比度红灯及旧mapping负例 |
| 原生基线 | Debug真实公开下载、实际合成／播放、暂停／恢复／文字进度；4种真实音色预览替换阅读均通过，不是系统TTS回退 |
| 首次同意 | 发布候选3通过“Not now”不朗读、再确认下载并显示进度。不是在候选4重新清空后做的首装 |
| 跨进程续传 | 候选3在首块8,388,608 bytes的SHA-256匹配且未完成时停止；仅force-stop本模拟器庄子，再次启动验证已存首块摘要一致、继续准备并自动播放。3→4升级沿用同一未改模型缓存 |
| 最终4阅读／播放 | 独立黑盒流程通过原文、解读、故事列表／展开／智慧、书签、长许可、朗读／暂停恢复／换阅读层停止；没有权益注入 |
| 最终4四音色 | British／Indian／Australian／American逐一实际预览；各次 AudioManager 确认媒体播放、停止后不再活动，不只检查“Stop preview”按钮 |
| 最终4离线 | 关闭本模拟器Wi-Fi及移动数据；**应用内确认 active default network不存在后**才点Listen，播放／暂停恢复／换层停止通过；结束恢复原先网络开关 |
| 未验证 | Play商品价格加载、购买、取消、退款、恢复、真机耗电／音质、其它ABI运行、iOS10渠道验收、最终商店隐私声明 |

主要原始日志（归档副本见4目录`local-qa/`）：

- `/tmp/zhuangzi-emulator-5582-assets-ui.log`、`-native.log`、`-four-voices.log`
- `/tmp/zhuangzi-aab2-release-native-crash.log`；候选2目录`mapping-before-jni-fix.txt`
- `/tmp/zhuangzi-emulator-5582-release3-prepare.log`、`-release3-resume.log`（后者早期截图工具滚动断言失败，**不算整个流程通过**；原生播放／层切换已观察）
- `/tmp/zhuangzi-emulator-5582-release4-ui-audio-confirmed.log`，终态 `OK (release black-box phase: resume)`
- `/tmp/zhuangzi-emulator-5582-release4-offline-verified.log`，有 `OFFLINE_PRECONDITION`，终态 `OK`

## 商店截图

原图 `outputs/zhuangzi-launch/android-raw/v4/`，实际上述4包及独立模拟器，1080×1920；非iPhone改名、非AI假UI，未注入解锁／价格。系统时钟／电量使用此模拟器的 SystemUI demo 模式，仅视觉归一化，不更改支付或朗读状态。

AppScreen自有headless profile项目 `project_1794006264254`，未打开用户Chrome；深绿`#0D2522`、香槟字`#E9DFC5`、副字`#B7C3B5`，Georgia82／Arial32，offsetY7、行高110，2D展示框scale74／x50／y78。先导出发现副标题与设备重叠，已下移设备并重新导出全部7张，非保留首版。

最终 **24-bit RGB、无alpha** 文件和SHA清单：`Products/Zhuangzi/Store/Artwork/GooglePlay/Screenshots/en-US/v4/manifest.json`。AppScreen原PNG虽完全不透明但仍有RGBA通道；使用 `scripts/export_zhuangzi_android_screenshots.swift` 机械去除闲置alpha，并逐像素核对解码后画面不变。

可上传素材ZIP：`artifacts/appscreen/zhuangzi-android-v4-en-rgb.zip`，SHA-256 `1a12b1ebff0f917afb14e24caa16345ff37d8d18b8e75c473225845c83b15c93`；7项ZIP校验通过。已目视检查全部7张，尚未上传／读回Play。

| 顺序 | 页面 | 主标题 |
| --- | --- | --- |
| 1 | Text | A different way / to see your life. |
| 2 | Reflection | Stay with / the question. |
| 3 | 故事列表 | Strange stories. / Familiar lives. |
| 4 | 智慧 | Look beyond / the surface. |
| 5 | 实际朗读高亮 | Read. Listen. / Follow along. |
| 6 | 目录 | All 33 chapters. / Your own path. |
| 7 | 音色 | Four voices. / Your own pace. |

## 后续

保持store draft。等用户释放相应商店／真机窗口后，先读回远程既有状态，再上传最终4（**不得上传已复现崩溃的2或中间候选3**），以及iOS10；完成渠道安装／交易／恢复、CDN／SDK数据边界和平台资料后才送审。本地通过不解除这些门禁，不改远程发布状态。

最后严格`--release`检查仍以`zhuangzi store spec is not ready`拒绝（证据归档在4的`local-qa/zhuangzi-local4-strict-submission-gate.log`），不是把资料草稿改ready。项目记录和上线Skill已补入本次R8/JNI／测试工具边界经验；Skill结构校验通过，未改变发布授权。
