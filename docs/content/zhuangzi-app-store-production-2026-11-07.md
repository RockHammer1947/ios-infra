# 庄子 iOS 首发：App Store Connect 记录

**2026-11-08 11:57（UTC+8）：** 按发行方授权，iOS 1.0 Build 11 与原 Full Zhuangzi [重新送审](https://appstoreconnect.apple.com/apps/6803124457/distribution/reviewsubmissions/details/bd19e93c-c636-4501-9c99-042b9548703c)。Apple 回执「已提交 2 个项目」，审核单及两项均实读「等待审核」。提交前重新核对自动发布已选中；价格与销售范围未改。iPhone 已通过本版阅读与朗读实测，发行方确认完成恢复入口的账户验证；未发起新购买。

**2026-11-08 01:23（UTC+8）：** UI 新版 [Build 11](https://appstoreconnect.apple.com/apps/6803124457/testflight/ios/253a7ee1-e1b0-486d-9037-c69319288acb) 已处理并分入内部测试。1.0 已保存 Build 11，仍为自动发布；新联合审核草稿含版本与原内购两项，尚未提交。等新版 TestFlight 真机验收，详见 [Build 11 验收](zhuangzi-ios-ui-polish-2026-11-08.md)。

**2026-11-08 00:28（UTC+8）：** 发行方明确确认取消 Build 10 审核，完成 UI 打磨后用新构建重新送审。旧单详情与其中的 iOS 1.0、Full Zhuangzi 均实读「已移除」。旧版不再排队或等待自动发布；未删除构建或商品，未改动 Android。下文保留 11 月 7 日历史记录。

截至 2026-11-07 23:13（UTC+8），《庄子》iOS 1.0（Build 10）与首次内购 Full Zhuangzi 已在同一 [Apple 审核单](https://appstoreconnect.apple.com/apps/6803124457/distribution/reviewsubmissions/details/f3c09682-80f0-4f60-a225-86cf47487c33) 提交，两个项目均为「等待审核」。按发行方明确授权改为审核通过后自动发布，当前未公开。没有改动 Android。

## 已读回

- Rockhammer Labs LLC、App ID `6803124457`、bundle `com.rockhammerlabs.zhuangzi`。从 [iOS 1.0 版本](https://appstoreconnect.apple.com/apps/6803124457/distribution/ios/version/inflight) 读回 `1.0.0 (10)`，将原「手动发布此版本」改为「自动发布此版本」，保存并跨页面重新核对。未选延后日期。本地发行 IPA 为 `artifacts/zhuangzi/releases/1.0.0-10/ios-export/Zhuangzi.ipa`，12,811,425 bytes，SHA-256 `f7e052611ebefbff920d8fa148e9056c1a8a1e99748b772673a907a9096d6beb`；Xcode 上传曾重新导出，不能把本地摘要当成上传字节摘要。
- App 免费下载；正式销售范围 174/175，唯一未供应为中国大陆，香港、澳门、台湾在可用列表。五张截图、美国英语元数据、支持网址、审核说明已经保存；年龄分级读回全球 16+（旧系统 17+，有地区例外）。根据发行方已确认的定稿和发行权，将内容版权保存为包含有权使用的第三方内容；英文 Text 的 Giles 1889 来源说明保留。
- [内购](https://appstoreconnect.apple.com/apps/6803124457/distribution/iaps/6831237164) 显示名 Full Zhuangzi，内部参考名 Zhuangzi Full Access，商品 ID `com.rockhammerlabs.zhuangzi.fullaccess`，非消耗型，美国基价 $5.99，家人共享未开启，174 个市场，已附审核截图和说明。[Apple 要求](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/submit-an-in-app-purchase/) 首次内购与 App 版本同单提交。22:18 草稿仅包含该内购；隐私标签发布后，版本加入该草稿，读回「准备提交项目 (2)」。最终提交收到「已提交 2 个项目」，详情中的 iOS App 1.0 和 Zhuangzi Full Access 各为「等待审核」。
- [App 隐私](https://appstoreconnect.apple.com/apps/6803124457/distribution/privacy) 保留隐私政策 URL 和单一「其他数据」：仅用于 App 功能、不用于追踪，按网络安全数据可能涉及可关联 IP 的保守口径设置关联。保存答复后 Apple 仍阻止版本加入草稿；发行方明确确认后完成独立「发布」及确认框，回读数据仍在、发布按钮消失，版本随即能加入审核草稿。此动作不发布 App。填写依据见 [隐私核对](zhuangzi-privacy-inventory-2026-11-06.md)。
- 对公开隐私政策和支持页重新发起 HTTPS 请求，两页均返回 HTTP 200，TLS 验证通过；不需要更改网站。

## TestFlight 实机验收

- 本轮重新从 iPhone 系统读取庄子 `1.0.0 (10)`；先前已由 TestFlight 打开同一版本，观察到阅读、英文朗读进度、文字高亮、暂停/续播及切换正文与 Reflection 时停止。已有全书权益不算此轮新购。
- Restore Purchases 曾触发 Apple 系统验证，发行方随后明确回报「恢复成功」。这是用户在 TestFlight 的恢复结果，不是本轮独立订单或重装恢复核验。未操作其他应用或替用户输入凭据，未注销账户、重装、清缓存或发起新交易。
- 本轮没有复测 iOS 沙盒新购和取消，首次下载中断续传、断网朗读也未在此 iPhone 上复测。Android 验收和本地发行校验不替代这些 iOS 渠道结果。17 项产品契约测试和 `--release-artifact` 通过，仅为本地证据。

## 下一步

1. 等 Apple 审核 Build 11 和首次内购。审核通过后自动发布，届时再从公开商店页确认可下载和深链；旧 Build 10 审核不会继续。
2. 继续通过独立 TestFlight 沙盒账户补测新购和取消，不重置现有购买历史。产品通用 `store.json` 的手动默认值保持原样，本次是发行方明确指定的 iOS 1.0 版本级自动发布。
