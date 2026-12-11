# 《道德经》六语校对，第 2 批：第 8、38 章

这是初稿，保留供对照。请以[第 2 批复审稿](/Users/sam/coding/ios-infra-changdao-multilingual/docs/changdao-editorial-batch-02-revised.md)和对应的新版审阅页确认取舍。

这批对照的是当前中文母稿和六个地区的 12 份稿件。以下是定稿建议，尚未替换当前稿件。

## 第 8 章「上善若水」

六语正文都把水写成「近道」而非「就是道」；七个「善」齐全，结句都回到不争。解读没有承诺「不争就永远不会受指责」。这些建议保留。三种语言的白话已把「言善信」说成守信用，但正文词义偏泛，建议让正文和解读引用也说清楚：

| 条目 | 正文现稿 | 建议 |
|---|---|---|
| W1 西班牙语 | `en la palabra, la confianza` | `al hablar, cumplir lo dicho`：说了就做到。 |
| W2 法语 | `dans la parole, la fidélité` | `dans la parole, le respect des engagements`：对说过的话负责，避免泛指忠诚。 |
| W3 巴西葡语 | `nas palavras, a confiança` | `ao falar, cumprir a palavra`：说话算数。 |

德语、意大利语和葡萄牙葡语的正文已有「可信／守诺」的表达，不改。

## 第 38 章「上德不德」

保留已确认的版本选择：正文仍按「下德无为而有以为」读；「下德为之而有以为」留在解读作异文。六语稿件均有说明。这批不改该句，不改中文或英文。

| 条目 | 发现 | 建议 |
|---|---|---|
| V1 西班牙语白话 | 末段说了「炫耀预见」，漏掉「愚之始」。 | 补 `Ahí empieza la necedad.` |
| V2 意大利语白话 | 同上。 | 补 `Da qui comincia la stoltezza.` |
| V3 葡萄牙葡语白话 | 同上。 | 补 `É aí que começa a insensatez.` |
| V4 巴西葡语白话 | 同上。 | 补 `É aí que começa a insensatez.` |
| V5 法语正文 | `Celui qui est pleinement humain` 容易读成「真正是个人」，不是本章用 `humanité` 表达的「仁」。 | 改为 `La plus haute humanité agit sans calcul.`，与后文同一术语。 |
| V6 巴西葡语解读小标题 | `Não contar a própria virtude como crédito` 像把德行记作账上信用，读起来生硬。 | 改为 `Sem contar os próprios méritos`，保留「不计自己的功劳」。 |

德语和法语白话已经明说「愚之始」，不补。六语都保留了仁、义、礼的递进，礼无人响应便强拉人从，以及末尾「厚薄、果花」的对照；不把老子这段话改写成对一切规则或有用预判的否定。

## 对朗读的影响

V1–V4 仅改白话，白话不在本版预制朗读范围，这四项不会改变口播。W1–W3 和 V5 改正文及解读里的同句引用，两种朗读稿都会变；V6 只改变解读朗读稿。

已用 App 的 Swift 分段器导出并复核 16 份**草稿朗读稿**。若全采纳，9 条口播会变，其中 5 条已在手机 QA 包中；其余试听仍可用于现有稿的同步核验。确认后按具体条目锁稿，不能给旧录音换上新哈希。正式生产前仍需各地区的整书验收。

新增的[朗读返工范围](/Volumes/local/agents/changdao-multilingual-20261105/qa/editorial-batch-02-narration-work-scope-20261109-v3.json)列出了实际会改的 Swift 朗读段落。若采纳全部 5 条口播相关提案，每条受影响朗读都只改一个局部段落。已对照当前手机包的 5 条群晖原始录音：巴西葡语第 8 章 Reflection、法语第 38 章 Text 的历史切块比目前的短块配置更长，不能按新配置的索引剪旧音频。任何局部重做之后，仍要从头复核整条朗读与高亮。

V1–V4 是漏译补齐，建议优先采纳。其余是词义和措辞收紧。如果同意，可以回复「第 2 批通过」；如只采用一部分，报条目编号即可。

[12 份稿件的版本与影响](</Volumes/local/agents/changdao-multilingual-20261105/qa/editorial-batch-02-proposals-20261109-v1/review.json>) · [Swift 草稿导出复核](</Volumes/local/agents/changdao-multilingual-20261105/qa/editorial-batch-02-proposals-20261109-v1/swift-draft-readback.json>)
