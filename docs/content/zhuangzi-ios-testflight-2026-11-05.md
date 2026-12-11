# 庄子 iOS 内测 1.0.0（6）

2026-11-05，Rockhammer Labs LLC，iPhone。Bundle ID 为 `com.rockhammerlabs.zhuangzi`，Apple App ID 为 `6803124457`。

- 内容覆盖第 1 至 33 篇。每篇各有一则成人中文故事和英文改写，各自单列智慧总结。每篇的原文定位句都已在对应篇章中验证。
- 读者从章节页点「故事提炼」或「Story」进入。英文沿标题、故事、智慧标题及总结的顺序朗读和高亮。整本英文故事共 582 个朗读片段。
- 此内测包附带经过模型清单三项 SHA-256 验证的英文声音，大小 175,420,465 字节。归档使用 `ALLOW_DRAFT_TESTFLIGHT=YES`，导出与上传均使用 `testFlightInternalTestingOnly=true`。
- 已核实签名归档内的双语内容和本地导出的 IPA 内的 33 组故事。故事 JSON 的 SHA-256 为 `2275f59da4237d178e064abb7fb31577372169210a92f8da16b1215b692d7bdd`。本地导出的 IPA 为 175,509,301 字节，SHA-256 为 `bde5ac471fceb29a58d2e555295b74ea94adc5276cbcca4c4f56676e0a1958e1`。
- Apple 在北京时间 19:02 回执上传成功，delivery UUID 为 `e465ce1e-0d51-47d2-90b0-b261fd42e91d`。分发范围为内部 TestFlight。
- 真机直连安装已从 1.0.0（2）更新至 1.0.0（6），经 iPhone 12 Pro 的设备记录读回。直连安装与 TestFlight 安装分开验收。
- 15 项工程校验通过。Swift 按实际归档逐篇解码检查了中英文显示行与英文朗读分段顺序。设备 UI 测试在启动前被 iPhone 锁屏阻挡，未产生通过记录。提交后的管理页要求重新登录，内部测试组的安装可见性仍待核对。
