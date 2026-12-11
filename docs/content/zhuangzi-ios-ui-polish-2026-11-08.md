# 庄子 iOS 1.0 · Build 11 界面与朗读验收

Build 10 与首次内购所在的审核单已按发行方授权撤回，原审核两项均实读「已移除」。Android 未改动。

- 首页改为墨绿、暖纸色和金色的阅读入口，沿用批准的鲲鹏素材；目录补齐英文筛选和搜索反馈。正文切换条只保留轻选中动效，故事正文在列表重新排版后淡入，保持单则已读标记；减少动态效果开启时不用额外位移。
- 朗读准备、播放和暂停分状态展示。首装仅浏览正文不发起语音下载：旧入口调用预热会让共享播放器启动下载，虽有下载确认组件，原版没有把它接入入口。朗读／音色试听现在经明确授权；已验证的安装只扫描本地，不重新下载。自动播放绑定到当前篇、标签和故事，退出或切换时取消，不取消已同意的背景下载。
- 新装 iPhone 16 Pro 模拟器完成实际 175.4 MB 资源下载，拒绝后未开始，允许后自动播放，实读文字高亮、暂停／继续、切到 Reflection 后停止。4 项界面测试通过；19 项语音资源运行／续传测试与 20 项产品契约／隐私检查通过。真实蜂窝网络与真机 TestFlight 恢复未在此证据中验证。截图在 `artifacts/zhuangzi/ui-polish-2026-11-08/`，均为实际界面，不是生成样图。
- 发行归档已核验 iPhone、iOS 17 最低版本、`com.rockhammerlabs.zhuangzi`、`1.0.0 (11)`、现有签名及隐私清单。归档不含 ONNX、StoreKit 测试配置或签名密钥。独立导出的 [本地 IPA](../../artifacts/zhuangzi/releases/1.0.0-11/ios-export/Zhuangzi.ipa) 13,185,249 bytes，SHA-256 `5d44a458bcf44273f3311379d06079b64cd55f067cb67422c622f05a124f93e1`。该摘要仅对应本地发行导出，Xcode 上传另行导出。
- 01:01（UTC+8），Xcode 收到 `Upload succeeded` 与 `Uploaded package is processing`；不是已送审。iPhone 系统在 01:00 实读仍为 Build 10，镜像需要本机解锁，未覆盖旧安装。
- 01:23，App Store Connect 已读回构建上传「完成」，Build 11 已列在 Internal Testers。1.0 正式版本保存并重新读回 Build 11，自动发布保持选中。新联合审核草稿读回「准备提交项目 (2)」，包括 iOS 1.0 Build 11 和原 Full Zhuangzi；未按最终送审按钮，待本版真机验收。没有修改定价、销售地区、商店素材、隐私标签或 Android。
- 10:33，iPhone 的 TestFlight 已显示 `1.0.0 (11)` 可打开，CoreDevice 独立读回实际安装同一 bundle 和构建。从 TestFlight 打开后确认新首页、逍遥游正文朗读及高亮推进、暂停／继续、切换 Reflection 后停止，故事可单独展开与朗读，收起后停止；此前已读标记仍在。设置显示 `Full book unlocked`，原位更新未清数据或重新购买。点击 `Restore Purchases` 触发 Apple 账户验证，交接本人，暂未观察到本次恢复结果。
- 发行方随后确认完成 Apple 账户验证，并明确授权将 Build 11 与原内购重新送审、通过后自动发布。镜像已重新锁定，未重复触发恢复、独立复读验证后的结果或产生新订单。
- 11:57，App Store Connect 已接收 Build 11 和原 Full Zhuangzi 内购两项；[本次审核单](https://appstoreconnect.apple.com/apps/6803124457/distribution/reviewsubmissions/details/bd19e93c-c636-4501-9c99-042b9548703c) 及两项均为「等待审核」。提交前实读「自动发布此版本」已选中。未改内购价格、销售地区或 Android；尚未通过审核或公开上架。
