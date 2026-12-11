# 《道德经》iOS：法语先发

这次只新增法国法语（`fr-FR`），保留已发布的美式英文（`en-US`）。不把德语、西语、意语或两种葡语的书稿、朗读目录和商店资料一并上线。现有 App ID、永久解锁商品、试读规则及地区配置沿用，不创建新商品。Android 等 iPhone 体验验收后再对齐。

## 法语文稿与试听

- [定稿与音色核听页](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/release-decision-listening-v1/index.html)：包含 18 秒的 Aiden 样本、两套识别器同时提示的三段，以及第 38 章标题和上下文；均按原 WAV 帧截取，没有重合成。页面链接到同一版全书稿。是否采用音色、口音是否通过和文稿是否定稿分别记录。
- [全书 81 章法语审读稿](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261110-editorial-batch-17-confirmed-v1/whole-book-review/fr-FR.html)：当前版，不含未通过的口播改稿。先看第 1、8、38 章；定稿决定仍需绑定全书版本。
- 第 1 章 Aiden 同音色样本：[原文](/Volumes/local/agents/changdao-multilingual-20261105/qa/private-listening-qa-20261109-v1/v1/fr-FR/ch01-original/audio.m4a)（约 40 秒）、[解读](/Volumes/local/agents/changdao-multilingual-20261105/qa/private-listening-qa-20261109-v1/v1/fr-FR/ch01-interpretation/audio.m4a)（约 10 分钟）。原文最早由普通配置合成；[短段保护配置的对照复跑](/Volumes/local/agents/changdao-multilingual-20261105/qa/fr-ch01-guarded-text-20261112-v1/readback.json)产生逐字节相同的 WAV，解读用的是短段保护配置。两段独立 ASR 与稿件约有 95% 的词一致。这个读数用于筛查漏读，不能判定口音或高亮合格。
- [同一段音频的时间轴 A/B](/Volumes/local/agents/changdao-multilingual-20261105/qa/private-qa-pause-ab-20261109-v1/fr-FR-ch01-original/index.html)：原文约 0:34 的 `Mystère`，只比较高亮是否抢在声音前面，不涉及换录音。约 0:09 与 0:15 的 `nommons` 仍有识别器分歧，暂不判误读。
- [第 1 章解读高亮 A/B](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/ch01-reflection-pause-ab-v1/index.html)：共六处，建议先跳听 **5:34 `Cette`**、**6:47 `Mystère`**。A 是原 QA 时间轴；B 只延后对应词开头，同一录音。三档低声检测和原 WAV 支持这六处候选；本机原生解码及高亮校验通过，尚未决定听感或更新线上资源。
- [第 8 章原文高亮 A/B](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/ch08-text-pause-ab-v1/index.html)：约 **0:24 `dans`**。虽然这一轨通过了 93 个词的严格词序校验，但第一个高亮字符比低声区结束早约 207 ms。B 只调整这一个词；原生解码和高亮对照通过，其余五处未达到本轮 180 ms 复核阈值，不代表已通过听感验收。未更换现有 App 或 R2 时间轴。
- [第 38 章原文核听](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/ch38-text-listening-v1/index.html)：录音与当前口播稿对应，严格词序检查只在末段（**1:01.86 起**）有差异，先核听 `d’avance est la fleur` 和 `au fruit`，未确认误读。原 WAV 和 QA AAC 的 10 个可测窗口偏移都是 0，另两处声音太轻未计。高亮单独看：三个 `quand` 若只后移起点，会只剩 79–111 ms；另一个 `Celui` 的低声边界不够稳定。没有换时间轴。
- [原 WAV 和压缩音频的时钟复核](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/chapter-01-pcm-clock.json)：原文 4/4、解读 46/48 个段落有至少两个高相关窗口，所有高相关窗口的采样偏移都是 0。另两段各只有一个强匹配，未给出同等覆盖结论。没有证据表明 AAC 编码导致整体高亮提前。
- [162 条朗读逐轨技术账本](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/report-six-tracks-cardinal-v4.json)：156 条没有当前诊断输入；5 条逐词对齐待复核；第 8 章原文通过词序检查，但另有听感待验。第 8 章解读的 `Sept` / `7` 现单独记录为写法差异，其他七处仍待核，不改原稿、录音或时间轴。诊断音频不算正式成品。[法语全书分批工作表](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/french-render-worklist-v2.json) 仅保留排期，不是正式批准。
- 第 8、38 章解读已在本地独立队列完成。两章首次盲转写一致率为 98.58% 和 97.06%；第二套本地引擎把第 8 章「Pourquoi l’eau ?」放回上下文后逐词对上，49 词长句也对全。第 38 章「Le fruit plutôt que la fleur」仍需核听，未确认误读。原 WAV 留群晖，未重录或上传。[两章盲复核明细](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/guarded-followup-v1/comparison.json)
- [盲转写归档复核](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/timed-asr-intake-replay-v2/report.json)：重新核对两章全部 72 个 WAV 片段、原始识别结果与合并时间点。严格逐词对齐仍未通过。清单只给疑点排序，不会把断词、同音写法或人名转写改进稿件，也不会自动重录。
- 第 8、38 章解读高亮 A/B：[第 8 章](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/guarded-reflection-clock-v2/fr-ch08-reflection/index.html)、[第 38 章](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/guarded-reflection-clock-v2/fr-ch38-reflection/index.html)。三档波形结果一致且留下至少 120 ms 时，才只延后词起点；28 + 18 处通过同一 WAV 的原生时钟回放，其余 35 + 43 处保留待核验。两条时间轴仍基于诊断估算，不能进正式目录。
- [第 8、38 章解读的 AAC 时钟复测](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/delivery-aac-clock-v1/report.json)：沿用打包编码器，72 段均有可比较音频，191 个高相关窗口偏移为 0；原生解码时长也一致。第 38 章约 5:12 的 `Laozi` 是低声阈值敏感点，不是整章音频错位；保留核听，未改变时间轴。
- 第 1 章解读第二套盲 ASR 两个对照均通过。32 段里一段支持原稿，28 段结果不同或不确定，三个双引擎一致的可疑位置优先听：6:54.70、7:53.34、9:16.64。[试听八段](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/ch01-reflection-priority-listen-v1/index.html) · [双引擎记录](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/ch01-reflection-second-asr-v1/comparison.json)。用波形核听确认后才决定重录；没有把转写分歧直接算成误读。
- 当前法语文稿摘要为 `33e561d7faf5705cafa2666f22c36697a2bec0e25599770b9c1e550ed3752f07`；重新核对 [Aiden 本地候选及模型闭包](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/current-qwen-runtime-candidates-v2/report.json) 的 16 个模型文件和 24 GiB 保护。旧运行时引用的执行器已变化，新记录不得沿用旧审批。仍需该版文稿定稿及对应音色的听感、法语口音证据；正式合成门禁没有被绕过。
- [现有录音复用核查](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/historical-render-lineage-v1.json)：独立队列里有 15 次已完成的法语 WAV；去掉短试听、两次旧口播稿及一个非 Aiden 音色，余下 8 次对应当前 6 条轨。第 1 章原文及第 1、8、38 章解读的命令、种子和已留存输入指纹均匹配短段保护配置；四条的 24 kHz PCM、段间 220 ms 留白和语速记录通过机械复核。第 1 章解读的口播逐字相同，但它使用的是较早的稿件文件；第 8、38 章原文只找到普通配置的整轨。其余 156 条没有匹配的队列 WAV。已留存的配置指纹不能证明历史模型文件逐字节相同，也没有正式合成回执；这 6 条仅供 QA，不计入正式交付。

**法语离线试听 QA Build 13（已装真机）**：仅英文和法语，内置法语第 1 章两条试听及时间轴。iPhone 12 Pro（iOS 26.7.1）已验证两轨免下载进入播放、显隐高亮。真机续播另测：解读到 6% 后不点暂停或停止，退到后台并终止，重启从第 10/122 段恢复到 6% 后继续；原文不串用解读进度。[真机续播结果](../.local/french-b13-physical-resume-v4-20261115.xcresult)仅覆盖内置样本，不替代 R2 下载、真实交易、听感和 TestFlight 验收。商店版仍是 1.0.1 (6)。

| 项目 | 当前已核验证据 |
|---|---|
| 商店与范围 | iOS / App Store ID 6801332005 / `com.rockhammerlabs.daodejing`；本次只新增法国法语，英文及既有地区继续保留；本机商店 App 仍为 1.0.1 (6) |
| 调试包 | `com.rockhammerlabs.daodejing.listeningqa` / 1.0.0 (13) / 开发签名 / [真机自动化结果](../.local/french-b13-physical-20261115.xcresult)。不是正式构建 |
| 法语正式构建与交付 | 尚无签名归档或 TestFlight 构建；也未创建正式 R2 目录。先取得检查清单中的证据 |
| 内购与权限 | 沿用 `com.rockhammerlabs.daodejing.fullaccess`；此轮未修改商店商品、价格、地区或测试员。正式构建须复测 Sandbox 恢复及英文权益 |

## 提交前的证据

法语 R2 上传前会从 AAC 解码，逐段抽查是否与批准用来做时间轴的 WAV 一致；同格式、同时长的错轨会被拦下。[群晖复核记录](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/delivery-pcm-preflight-readback-v1.json)涵盖第 8 章原文以及第 8、38 章解读的诊断音频。这不能代替逐词高亮和听感验收。

1. 法语稿和拟用音色通过当前版本验收后，用 `french_wave_handoff.py --pilot --wave 1 --stage render` 先准备首章两轨；匹配正式回执后，用相同范围的 `--stage asr` 准备盲转写，不带第 8、38 章。首章验收后去掉 `--pilot`，按已核验的法语全书排期逐批处理，一批最多 20 轨。只计划缺少正式回执的录音；回执、稿、音频和 220 ms 段间留白匹配后才可生成独立的本地盲转写请求。两个阶段都只写未提交文件，不碰队列。逐轨验收后，仅上传压缩音频和时间轴，核对 R2 Standard 324 个对象及 HTTPS Range 读回。先验证 iPhone 到正式交付域名的可达性，不能用 Safari 首页或模拟器代替。
2. 用 `stage_changdao_release.py prepare --scope french-first` 固化资源。Fastlane 默认 `CHANGDAO_RELEASE_SCOPE=french-first`，归档前、导出后都校验实际资源；英文正文和英文模型清单必须与已发布版本逐字节相同。没有 162 条正式朗读和配套证据时不得上传候选。
3. 用同一 TestFlight build 跑真机：法语原文和解读的线上首播、高亮、暂停／锁屏、断网续播、Wi-Fi-only、蜂窝确认、失败重试；同时验证英文回归、共用试读进度、原有内购与恢复购买。单独核对商店隐私披露、法语截图和上架地区。**模拟器上的法语第 1 章已通过断源续播，但不是这一步的真机通过。**

   法语首发配置的模拟器补测已通过：语言菜单只有英文和法语，不支持的系统语言回退到英文；在英文打开第 1 章后切到法语不会再扣额度，第 2 章仍需试读；下载提示按试读 1 章和全本 81 章正确区分，取消后没有下载记录。已有购买的界面使用 Debug 模拟解锁，**未验证实际 Apple 交易或恢复**。正式提交仍需同一候选包的 TestFlight 真机证据。

4. 选中通过真机验收的版本，App Store Connect 提交审核；通过后核对商店公开版本和实际下载。直到公开可下载才算上线。

## App Store 更新说明草稿

法语商店图已出[深色预览](/Users/sam/coding/ios-infra-changdao-multilingual/.local/french-store-artwork-v2/preview.png)和[六图清单](/Users/sam/coding/ios-infra-changdao-multilingual/.local/french-store-artwork-v2/review.json)。画面来自 iPhone 17 Pro Max 模拟器，包含法语正文、跟读高亮、解读、断源后缓存续播、书签、目录。未使用显示测试价格的试读页。图稿仅供复核，正式 TestFlight 构建验收后核对实际界面再上传，已发布英文图不替换。

只用于法语正式音频通过之后；未写入 App Store Connect。原多语草稿不能直接使用。使用[英法商店独立草案](../store/drafts/changdao-french-first-v1.json)及[审核员测试步骤草稿](../store/review-drafts/changdao-french-first-ios.en-US.txt)。用 `python3 scripts/store/validate_metadata.py --scope french-first --input store/drafts/changdao-french-first-v1.json` 检查字段和语言范围；通过不代表商店名称可用、截图完成或获准上传。现有 IAP 商品和价格不由本草稿修改。

**Français**

Les 81 chapitres du Tao Te King sont maintenant disponibles en français, avec leurs commentaires. Écoutez le texte ou son commentaire et suivez les mots surlignés. Une lecture téléchargée reste disponible hors connexion. Si vous avez déjà acheté le livre complet, votre achat donne aussi accès à l’édition française.

**English (US)**

Chang Dao now includes a French edition of all 81 chapters, with commentary and downloadable narration for both the text and commentary. Follow the highlighted words as you listen, or download a reading for offline playback. Your existing full-book purchase includes the French edition.
