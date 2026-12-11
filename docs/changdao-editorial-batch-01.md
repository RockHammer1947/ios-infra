# 《道德经》六语校对，第 1 批：第 1 章

**已确认并落稿（2026-11-09）：F1 采纳，其余保留。** 范围是第 1 章的六个地区版本；不含朗读音色、高亮或其他 80 章的正式验收。只更新本地编辑底稿，未发布。

## 共用底本：建议保留三项

| 条目 | 核对结果 | 建议 |
|---|---|---|
| A1 · 道、名与常 | Text 保留了道与名的两句对照。六语 Reflection 都说明「道」在开头兼有名词和动词用法；「常」说的是恒常，不是寻常。 | 保留。帛书「恒」与避讳关系继续写作传统解释，不说成已经证实的唯一原因。 |
| A2 · 无名／无、名；无欲／无、欲 | 六语 Text 都跟随中文母稿，从「无」看幽微，从「有」看显现的边际。另一种句读保留在 Reflection，没有混入正文。德语保留已校正的 `Darum`、`stets` 和意向表达。 | 保留现有句读与异读说明。 |
| A3 · 同出而异名 | 文稿把「无／有」和「幽微／边际」分开说，Reflection 交代两组是彼此对应的，并非两种独立源头。 | 保留术语和解读结构；法语白话有一处措辞建议微调，见 F1。 |

## 六个版本逐项结果

| 地区 | 建议 | 本批重点 |
|---|---|---|
| 德语（德国） | D1 · 保留 | `der beständige Weg`、`Nichtsein / Sein` 贯穿正文和解读。WAV 中术语与专名的疑点留在音频 QA，不为贴合识别结果改正文。 |
| 西班牙语（西班牙） | E1 · 保留 | `Camino permanente`、`no ser / ser` 连贯；`contornos de lo visible` 交代了「徼」所指的边际。 |
| 法语（法国） | F1 · 改一处白话 | 第四段现在是 `Seuls leurs noms les séparent.`，容易读成名字把二者分开。建议改为 **`Leurs noms seuls les distinguent.`**，即「只是名字不同」，与本章 Reflection 的硬币比喻一致。Text 和 Reflection 不改。 |
| 意大利语（意大利） | I1 · 保留 | `Via costante`、`non essere / essere` 一致。「命名会切开事物」是 Reflection 对语言的阐释，不与正文的同源之说冲突。 |
| 葡萄牙语（葡萄牙） | P1 · 保留 | 保留 `exprimir`、`subtil`、`aspetos` 和 `distinguem-nos`。不把巴西版用词套进来。 |
| 葡萄牙语（巴西） | B1 · 保留 | 保留 `expresso`、`sutil`、`aspectos` 和 `distinguí-los`。`Na vida de todo dia` 是口语化的小标题，无须与葡萄牙版统一。 |

F1 只改 Meaning（白话）。落稿时仍要重新导出法语 App 稿件和朗读稿，并核对两条朗读稿的**口播内容哈希**保持不变后才可复用音频；文稿文件本身的哈希会变。

本批已用中文底本对读四段 Text、四段 Meaning、关键术语与 Reflection 的两种句读和结论；沿用现有逐章来源审校，并在措辞检查中优先保留明确的动作和对照，不加新论断。本报告是内部编辑建议，不是假定六地母语者已签字。

已重新导出法语第 1 章 Text 和 Reflection，核对两条的朗读哈希与分段逐项一致；现有试听不用重合成。后续批次仍可用原审阅页导出，不必再选 F1。

## 版本依据

- [确认后的编辑映射](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261109-editorial-batch-01-confirmed-v1/core-file-map.json)；[确认回执](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261109-editorial-batch-01-confirmed-v1/confirmed-batch.json)。
- 中文底本：`chapters.zh-Hans.json`，SHA-256 `9fbaca2be8c76550bcefe389a16ac55d87964a371d33dbed125b12446fb7e3f7`。
- 六语稿件：[当前内容映射](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261108-ch17-editorial-v1/core-file-map.json)，SHA-256 `f91de586a29044876663b298d64f0c08d1d11016a9327599a778b3d2df5f988d`。取各地区的 `manuscripts/<locale>/chapter-01.json`。
- 对读依据：[第 1 章既有来源校对](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261107-ch01-semantic-audit-v1/source-audits/chapter01-v1.json)。
