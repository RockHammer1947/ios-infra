# 庄子原生朗读依赖核对（2026-11-07）

## 后续实测更正：当前 Android 候选4，2不可上传

授权恢复NAS后，已建立独立16KB模拟器。Debug模型／四音色测试通过，但候选2的R8包首次初始化复现真实JNI SIGABRT：配置类型及字段被改名。不是espeak移除失败或16KB加载失败。庄子专属keep规则／实际mapping门禁修复后，最终4同AAB验证APK已通过实际初始化、朗读、四音色和离线播放；原生16件库与2逐字节相同，未重建／更换原生依赖或许可文本。候选3仅中间产物。

最终AAB4：`artifacts/zhuangzi/releases/1.0.0-4/zhuangzi-1.0.0-4-70695844.aab`，SHA-256 `706958443d2bca24a8618ca4a1005238522aa989549708c7013394883663f00c`。这是本地验证签名APK在arm64模拟器上的运行证据，不是Play正式签名／交易验收；iOS10及其它ABI仍未完成渠道运行。实际模型下载／中断恢复范围、截图及日志见`zhuangzi-android-local-qa-2026-11-07.md`。下方候选2“未运行”是当时历史记录，已被本节取代；2／3不得上传。

## iOS 候选 Build10：补齐传递许可与各动态 framework 隐私资源，仅本地导出

- 未更换 iOS 引擎、模型或音色。实际 vendor device sherpa archive SHA-256 `6f30458655466502d1a73174627e7285554abbd9f6ca07d37d2a56b5d27f08d1`，ORT device archive `b1c7838f83ec3519952e17d7a2474bdf076836d5d8a232f127188cffdef61f6e`。版本印记／二进制字符串分别为1.13.3-noespeak／1.26.0；不是 Android 的1.13.4-noespeak1／1.27.0。
- 为许可证核对读取 sherpa v1.13.3 固定 tag checkout，HEAD `330609dab49be6ee8b30702918ca7abbbad1286a`。原 iOS recipe 的 kaldi-native-fbank、kaldi-decoder、simple-sentencepiece、json 锁定文件与本轮 Android 来源逐字相同；Kaldi 传递 Kaldifst／OpenFst／KissFFT／Eigen3.4.0 继续沿用对应许可。没有将 root 中未实际选中的另一 Eigen 版本径直当作链接版本。
- iOS 默认启用 diarization，与 Android 本轮关闭该能力不同。实际 vendor 定义符号含 fastclustercpp::hclust_fast，故额外附上锁定 hclust-cpp 2026-02-25 的完整 BSD 许可及版权；官方原始许可 SHA-256 `e361d842da1d290351860ad6dcce2673a1e42e4f873a3ae1ff4eb92c6adaa882`（原文件带BOM，通知正文仅去BOM，不改条款）。本轮只是补通知，不声称所有组件都用于产品业务，也未重新构建原 iOS 库。
- iOS专属 `THIRD_PARTY_NOTICES.txt` 现在含原生传递许可和 Eigen 源码获取说明，SHA-256 `1d4a343fa1a2844f7bbf7e7ceca7fdc81e33bb55df86207303901a351a66208a`。独立从 Microsoft **v1.26.0** 取得完整 ThirdPartyNotices，与 v1.27.0 已存文本的 SHA-256 均为 `0e07b95f3a8d6230037707c5c4a2b554d12c4cb67369669ac255635528ffcee2`；在独立核对相同后复用同一资源文件，未凭跨平台版本相近猜测。上游通用清单列出的可选库不等于本机全部编入。
- 设置中的许可目录分为原生库／模型与ORT两页，段落 LazyVStack 按需排版。许可契约原2项失败后修正通过；与隐私、图标、备份、签名、原生、产品和故事数据共43项本地检查通过。iOS Release 编译成功，不冒称该新页面已被真机审阅。
- `Audio.framework` 新增自身 PrivacyInfo（UserDefaults、文件元数据、合成事件计时、下载前容量判断），`ZhuangziExperience.framework` 新增 UserDefaults；App原清单保留。实际 archive 与最终 IPA 的三件清单和两件许可均逐字匹配源码。用途和 Apple 当前原因依据见隐私清单文档；未据此完成 Cloudflare 日志或商店收集问卷。
- 归档 `/tmp/zhuangzi-appstore-10-local.xcarchive`，日志 `/tmp/zhuangzi-appstore-10-archive.log` 明确 ARCHIVE SUCCEEDED。未传 allowProvisioningUpdates，使用已有 Development 身份归档；本地导出使用已有 Distribution 证书和 Xcode-managed App Store profile。首次指定manual被Xcode明确拒绝（managed profile不适用）；改automatic但仍不允许创建／更新profile后 EXPORT SUCCEEDED，日志 `/tmp/zhuangzi-appstore-10-local-export-automatic.log`。没有生成新证书或 profile、没有上传。
- 真实发行签名 IPA：`artifacts/zhuangzi/releases/1.0.0-10/ios-export/Zhuangzi.ipa`，SHA-256 `f7e052611ebefbff920d8fa148e9056c1a8a1e99748b772673a907a9096d6beb`。导出后解包的签名验证通过，Authority为批准团队Apple Distribution，get-task-allow=false；bundle/build/仅iPhone正确，原B图标字节与Build9相同，统计仍disabled，无ONNX／私钥／StoreKit开发配置／运营素材。归档可执行文件另为 `5aab1508248dda1e7392ab4a8dceb92ac69b18cebb4837202151899ffe5888df`，不混作IPA摘要。

Build10没有上传、没有进入TestFlight或真机；远程最后已观察构建仍为Build9 processing，Apple正式版本也未关联新包。Android候选2保持原摘要，未重建或上传。上述补充是工程材料与本地包校验，不是法律意见、商店已通过或真实渠道验收。

## 已核实的 iOS 候选 Build 9

- 仍使用项目既有 sherpa-onnx `1.13.3-noespeak`，没有在本轮换引擎。
- 从实际 vendored device 静态库以 `llvm-nm --defined-only` 核对：`espeak` 函数定义 0，`SherpaOnnxOfflineTtsGenerateWithConfig` 定义 1。此项只证明该库的符号检查，不是全应用法律合规认证。
- 设置新增庄子专属支持、隐私链接，以及可离线阅读的第三方许可说明。原有 Sherpa Apache-2.0、MeloTTS MIT、ONNX Runtime MIT 文本带入 app；实际归档内文件与源码 SHA-256 相同：`ccb6bddad53ed31ac91c81986fbc3234e807a28f14cf46a131b14a634a1c4a20`。
- 正式候选归档 `/tmp/zhuangzi-appstore-9.xcarchive`，不是 internal-only 导出。上传成功日志 `/tmp/zhuangzi-appstore-9-upload.log`。归档主可执行文件 SHA-256 `92e12d4f4fdbda7082fa478ae60051e86b5f83b9589b3bc3e0bd35adc3ed1ae3`，**不是上传 IPA 的 hash**；upload destination 没有保留独立 IPA 输出。

## Android 候选 2：已完成 espeak 排除及静态包核对，运行验收待完成

已从 sherpa-onnx 固定提交 `142807252687d81b40d6315f23470a1512a00de3` 构建庄子独立 AAR：`com.rockhammerlabs.native:sherpa-onnx-zhuangzi:1.13.4-noespeak1`。源码删除 espeak/Piper 的下载和链接，三个未使用前端沿用项目自有 stub，补 Android AssetManager 模板实例化。Melo 前端保留，Java API 的 classes.jar 与官方 AAR 完全一致。没有修改常道的原 AAR 或 shared core 依赖坐标；依赖替换仅在庄子 app 的 configuration 生效，实际 dependencyInsight 已读回。

- NDK r30 `30.0.16248370`，四 ABI：arm64-v8a、armeabi-v7a、x86、x86_64。每个未 strip JNI 库检查保留 TTS JNI/Melo 符号、没有 espeak 函数定义；打包库再检查实现标记与 ELF LOAD >=16384。
- ONNX Runtime 仍是原上游 AAR 使用的 1.27.0 库，四 ABI 的字节摘要与旧 AAR 一致，不是更换模型或新增云服务。独立 AAR SHA-256 `c3dd8c99b56aa0e9d3e8606a46116fc690408e024668f79236518a6738d70589`。
- 原生来源、各 ABI 库摘要、patch 摘要和范围记录在 `Products/Zhuangzi/Legal/android-native-build.json`；Release preBuild 校验实际 AAR 与记录，缺失或改动会拒绝继续。
- Android 设置补专属支持/隐私、Giles 来源、可离线阅读的第三方通知；包含原生传递依赖的许可及未修改 Eigen 3.4.0 源码地址，另打包 ORT 官方完整 ThirdPartyNotices，SHA-256 `0e07b95f3a8d6230037707c5c4a2b554d12c4cb67369669ac255635528ffcee2`。该上游通用通知也列出可选组件，不把所有列举组件都认定为本 App 已编译或使用。界面按段落惰性渲染，避免一次布局超长通知全文。
- 新签名候选 `1.0.0 (2)`，AAB SHA-256 `051f5fb6bdd70398dff5a2d79ace14026b6859ce3950e54ed3c14582d23f83b8`，44,040,855 bytes。版本化副本：`artifacts/zhuangzi/releases/1.0.0-2/zhuangzi-1.0.0-2-051f5fb6.aab`。日志 `/tmp/zhuangzi-android-noespeak-aab2-build.log`，完整构建、Release lint、庄子7项单测、instrumentation 编译通过；共享购买7项和平台42项在本轮为 UP-TO-DATE，不能称重新执行。
- 从实际 AAB 读回包名、code2、min26/target37、非debug、原上传证书指纹64:27:33:…:46:29:3A；bundletool validate 与 jarsigner verify 通过。语音8库摘要匹配原生记录，另外8件AndroidX库一并检查，全部 LOAD16384，BundleConfig为 PAGE_ALIGNMENT_16K。初次检查器把8件引擎库误当全包库总数，已按实际16件完整枚举修正，不改产品库来满足错误计数。
- 模型/私钥/运营图未入包，所有书籍资源及许可与源码字节相同，统计 transport=disabled、资源域名不变；从AAB提取图标目视为B。35项Python回归通过，另故事数据4项通过。最终原生运行、四音色、16 KB设备、Play真实商品/测试购买/恢复和完整下载续传均未在本轮执行。
- jarsigner 的 JarFile 校验为 jar verified，但同时提示自签上传证书、无时间戳及 manifest 排序造成 JarInputStream 无法逐流验证；没有悄悄重排/重签AAB或隐去警告。bundletool 已从该AAB生成验证专用 universal APK，APK签名与16 KB ZIP对齐通过；此APK使用既有 Android Debug 测试key，不是正式签名/渠道安装证据。候选2的Play服务器处理仍未核实。
- 四ABI的未strip JNI符号包已保存 `artifacts/zhuangzi/releases/1.0.0-2/zhuangzi-jni-native-symbols.zip`，SHA-256 `b73c128be45fb64cdd936061d2a4aa7e9f0e68f467732963ebf8f9802e3142aa`。仅覆盖本次自建JNI，不宣称包含供应商ORT的未strip符号。
- 从同一签名AAB生成的完整258件split APK全部通过官方 `zipalign -c -P 16 4`；临时产物 `/tmp/zhuangzi-aab2-all-splits.apks`。这只覆盖生成分包的ZIP对齐，不替代Google Play最终签名/分发或16KB设备运行。Universal的apksigner首次因工具子进程缺JAVA_HOME未启动，显式使用已有JDK21后通过；未因此更换JDK或调整产品签名。

这些证据解决的是原生组件排除和包来源核对，不是整部 App 的法律合规认证或真实渠道验收。按用户“暂时不能，先做本地工作”，本轮没有访问商店、上传候选2或触碰手机；安装仍为之前Play v1。下一步在浏览器与手机允许操作时，先核实商店当前状态，再上传候选并做渠道运行验收。

复现方式（受控 checkout 和输入文件保留在本机；不要覆盖其它源码树）：

```sh
python3 scripts/sherpa-onnx-espeak-free/android-build.py \
  --source /tmp/zhuangzi-sherpa-android-noespeak-v1.13.4 \
  --work /Users/sam/Library/Caches/ios-infra/zhuangzi-native/noespeak1 \
  --ndk /Users/sam/Library/Android/sdk/ndk/30.0.16248370 \
  --ort-zip /Users/sam/Library/Caches/ios-infra/zhuangzi-native/onnxruntime-android-1.27.0.zip
```

新机器先取得固定提交及 `a78f303a26b5e75c84c8b2a97fa2ddb400b2d1b5e069bec19aa229ccd3597fdb` 的 ORT Android ZIP；脚本拒绝不同提交或二进制输入。重建产物若摘要变化，重新核对真实构建证据后更新来源记录，不自动跳过校验。该脚本不上传、不安装、不改常道坐标。

## Android 上游 AAR：首次核对的风险证据（旧 v1，保留历史）

当前 `com.k2fsa:sherpa-onnx:1.13.4` 来自官方预构建 AAR，SHA-256 `03f9c4df965f21c71269365a7951a7f23b5696fddd093fa318c80d65550ab780` 与 fetch 脚本一致。不是 iOS 的 noespeak 构建，不能把 iOS 结论套用到 Android。

实际 `jni/arm64-v8a/libsherpa-onnx-jni.so` 中有 `ESPEAK_DATA_PATH`、`Wrong version of espeak-ng-data`、`Failed to initialize espeak-ng` 等字符串。该库已 strip，普通 `nm` 无完整符号；动态符号未匹配不证明静态实现不存在。

上游固定版本的构建文件在启用 TTS 时会引入 espeak-ng 和 piper-phonemize；其锁定 espeak-ng 源码包含 GPLv3 许可。因此现有“仅 Sherpa 顶层 Apache + Melo/ORT MIT”的清单不足以放行这个 AAR。这是工程发布风险，不在此作整部 App 的法律定性。

官方固定版本证据：

- [sherpa-onnx v1.13.4 CMakeLists](https://github.com/k2-fsa/sherpa-onnx/blob/v1.13.4/CMakeLists.txt)（启用 TTS 时的依赖）
- [espeak 下载及锁定提交](https://github.com/k2-fsa/sherpa-onnx/blob/v1.13.4/cmake/espeak-ng-for-piper.cmake)
- [被锁定 espeak-ng 提交的 COPYING](https://github.com/csukuangfj/espeak-ng/blob/ed530aa113046142eb5115cf2fc9157854d0ffe1/COPYING)

首次核对时尚未重建 Android。当前后续构建与核对结果以上一节候选2为准；没有撤回用户设备已安装的旧内测v1。不以去掉许可文本当作去掉组件，也不把“未调用”当作“未分发”。
