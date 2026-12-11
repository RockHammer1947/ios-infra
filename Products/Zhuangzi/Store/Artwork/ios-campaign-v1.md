# iOS 英文运营图：Forest & Champagne v1

状态：6.9 英寸候选仍保留；另有适配当前必填尺寸组的 6.3 英寸版，五张已上传并刷新读回。不是审核或公开发布完成证明。

来源：连接的 iPhone 12 Pro 上，`testEnglishLaunchScreenshots` 驱动真实三章选择入口与阅读界面；不使用解锁绕过或模拟朗读。原图 1170×2532，保存在本机 `outputs/zhuangzi-launch/ios-raw/`，附件清单用于对应截图名称。

导出：AppScreen 1.0.2；项目 `project_1793897811686`；5 张 PNG，均为 1320×2868。设备画面保持原图比例，外加展示框与文案；不能将这组 iPhone 图直接作为 Android 图。

| 顺序 | 真实页面 | 标题 | 副标题 |
| --- | --- | --- | --- |
| 1 | Text | A different way / to see your life. | Read Zhuangzi in clear, thoughtful English. |
| 2 | Reflection | Stay with / the question. | Reflections grounded in the classical text. |
| 3 | Stories 列表 | Strange stories. / Familiar lives. | 79 retellings, with the wisdom behind each. |
| 4 | Chapters | All 33 chapters. / Your own path. | Choose any 3 free. One purchase unlocks the book. |
| 5 | Explore | Wander beyond / the useful. | Taoist stories for an unhurried moment. |

颜色：底色 `#0D2522`；标题 `#E9DFC5`；副标题 `#B7C3B5`。第 1、5 张使用已生成的梦蝶纹理母图，加深绿罩层。标题 Georgia 100，副标题 38；画面 scale 72%、x 50%、y 66%，cornerRadius 58，展示框宽 10。文案不将寓言称为实录，不声称权威译本或已通过学术认证。

本机 ZIP：`artifacts/appscreen/zhuangzi-ios-forest-en-v1.zip`。

SHA-256：`87db8587d05f313aa9de918fb5e6117074e909793e1f65c39172dee056e6af45`。

`unzip -t` 检查 5 项全部通过；逐张尺寸检查通过。旧 ZIP 工具请求 `g23:374` 本轮读回已终态：工具在 300 秒超时，但上述文件完整。没有为了超时覆盖这份 ZIP。

## 当前必填 6.3 英寸版本

2026-11-06，庄子 App 的媒体管理将「带灵动岛的 iPhone（中等显示屏）」列为必填，明确接受 1206×2622；原 1320×2868 所属大屏组为选填。以当前页面为准，不把历史 6.9 英寸规则套用到此 App。

从原 AppScreen 项目复制为 `project_1793900598735`，custom 1206×2622，重新渲染五张，无拉伸原屏幕画面。文件 `artifacts/appscreen/zhuangzi-ios-6.3-en-{1..5}.png`。本轮逐张目视验收、sips 尺寸校验，按 1 至 5 顺序上传；刷新后媒体管理仍为 5/10，文件名顺序一致。实际成图为纯深绿底，不能据旧背景配置说明声称五张都有可见梦蝶纹理。

| 文件 | SHA-256 |
| --- | --- |
| zhuangzi-ios-6.3-en-1.png | 11edbe1f918597068c6fd33fea67a8cf3f8d43bfa74b7bc2cddcc480d91f084d |
| zhuangzi-ios-6.3-en-2.png | 4a437ea2d1b63060655335526a1700cd71b28d495ee9de4bf7b76ffb60f22be6 |
| zhuangzi-ios-6.3-en-3.png | 905d6369d7a5a709788424294e4b67a6cf88f4948ebec7a45970f541d93c1896 |
| zhuangzi-ios-6.3-en-4.png | 15adac26c59f4da8e6cf86c0a5273f96e1cce07835560cb3e29a35b739417e0b |
| zhuangzi-ios-6.3-en-5.png | 8277729771e4d7d7d9b0f51f52044ccb53b2dbf6bc532155ca3fef292c1947b6 |

2026-11-06 后续通过 Chrome 原生窗口再读版本 1.0，五张缩略图均正常显示，顺序正确；证据 `outputs/zhuangzi-launch/apple-screenshots-readback.png`。界面仍准备提交、没有关联构建版本，不把素材就绪当作审核提交。

尚须补充：实际离线朗读及高亮画面（当前未将静止按钮冒称正在播放）、Android 原生界面和最终构建关联。运行截图中的系统时钟和电量保持真实，没有修饰为其它设备或付款状态。
