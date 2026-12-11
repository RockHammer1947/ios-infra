# 2026-12-11 main 整理合并记录

## 纳入范围

- `codex/zhuangzi-v1`：庄子中英文内容、生僻词、阅读与朗读体验，以及 iOS / Android 开发和发布准备。整理快照：`c959709`。
- `codex/changdao-1.0.1-hotfix`：道德经 Today 首页播放修复。原提交：`d72acdd`；保留版本号 `1.0.1 (6)`。
- `codex/changdao-multilingual`：道德经多语言、预制朗读下载与播放、法语制作/校验及发布工具。整理快照：`eb66e63`。

三条分支保留原有历史；未删除其他工作树或分支。未提交到 Git 的改动先在各自分支形成快照，再合并到 main。

## 冲突处理

- 共用 Audio 模块同时保留庄子单个故事的 `passageID`、独立缓存/续播点，以及道德经预制语音会话、下载授权和系统音频中断处理。
- 合并 Wi-Fi / 蜂窝网络限制与不共享 Cookie / 凭证的资产请求策略；补齐三处测试下载驱动接口。
- 保留 Today 使用当前版本正文朗读的热修复；扩展到非中文版本，并保留中文白话朗读。
- 隐私声明合并为四项实际使用的 required-reason API 类别，避免重复。
- 对齐 `SharedContent/manifest.json` 与现有 `en-v1` 清单的内容版本和实际文件 SHA-256；不修改正文以迎合校验值。
- 去重 `.gitignore`，补充 `.local/` 与证书临时序列文件忽略规则。

## 验证结果

测试环境：Xcode 27.2，iOS 27.2 iPhone 17e 模拟器。

| 检查 | 结果 |
| --- | --- |
| Tuist 生成工作区 | 通过 |
| DaodejingReader / Zhuangzi，generic iOS，无签名 Debug 编译 | 两者通过 |
| Audio | 175 项通过 |
| ReaderFeature | 27 项通过 |
| ZhuangziExperience | 30 项通过 |
| ProductContracts / ModelDelivery | 14 / 7 项通过 |
| DaodejingContent / Library / Purchases | 10 / 3 / 9 项通过 |
| `scripts/tests` | 58 项通过 |
| `scripts/narration` | 394 项，392 通过、2 跳过 |
| `scripts/store` Python / Ruby | 54 / 8 项通过 |
| 产品 JSON Schema、产品契约、共享内容校验 | 通过 |
| 无内置模型检查、商店文案长度校验 | 通过；文案检查只校验草稿 |
| Gitleaks 合并差异扫描 | 未发现泄漏 |

增加了一项故事待播请求的回归测试，覆盖模型就绪后仍保持故事身份、独立续播位置，以及停止后的身份清理。

## 未通过或未覆盖的检查

- `swiftlint lint --strict` 尚未通过。合并后的结果有 250 条风格诊断；独立多语言分支在合并前也有 211 条。未通过禁用规则或大范围改写来掩盖这些问题，后续应单独清理。
- macOS Audio 测试构建失败：既有 `SpeechPipelineTests` 引用了仅 iOS 编译的神经语音类型；本次改用实际目标平台 iOS 完成 Audio 测试。
- Android `testDebugUnitTest --offline` 在配置阶段因 AGP / Kotlin 依赖未缓存而停止，未执行 Android 测试，也未下载新依赖。不能据此宣称 Android 构建通过。
- 未执行真机听审、所有 UI 测试、签名 Archive 或商店升级验收。原始第三方许可文本和审阅用补丁中的空白保留，不作为 Swift 源码风格通过的证据。

详细本地日志位于 `.git/integration-backups/20261211/`，测试结果位于 `.local/integration-*.xcresult`，均不入库。

## 发布与存储边界

- 合并不代表法语文稿、音色、整书音频或高亮时间轴已验收。现有制作和发布门禁仍生效。
- 不启动或重复入队 TTS / ASR，不上传 R2，不改线上目录，不向 TestFlight 或商店提交版本。
- 不包含模型权重、原始 WAV、私有队列、凭证、证书、构建产物或本机 QA 媒体；它们继续留在原有本机 / 群晖位置。
- 本次仅合并到本地 main；未推送远端，未创建发布标签。

## 后续同步（2026-12-11）

发行方随后明确要求推送，13 个提交已正常同步到 GitHub main，远端与本地
`3c9c7a9` 一致；未强制推送、未创建发布标签。上文“未推送”是合并完成当时的记录。

新电脑接手与后续工作见 [研发交接](DEVELOPMENT_HANDOFF.zh-CN.md)。
