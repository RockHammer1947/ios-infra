#!/usr/bin/env python3
"""Audit Zhuangzi glossary coverage against the official common-character tiers.

The editorial baseline is the 2013 Table of General Standard Chinese
Characters. Tier 1 (3,500 characters) covers basic education and cultural
literacy; Tier 2 (3,000 characters) covers general social use. Characters in
Tier 3 or outside the table are treated as high-risk pronunciation candidates.

This is an editorial audit, not a build step. It intentionally keeps the final
decision contextual: a candidate is considered covered when a glossary term in
that chapter contains the character, so editors can annotate a whole word or
name instead of painting isolated glyphs throughout the text.
"""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
import urllib.request
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MASTER = (
    ROOT
    / "Modules"
    / "ZhuangziExperience"
    / "Resources"
    / "zhuangzi-chinese-master.zh-Hans.json"
)
SUPPLEMENT = (
    ROOT
    / "Modules"
    / "ZhuangziExperience"
    / "Resources"
    / "zhuangzi-glossary.zh-Hans.json"
)
DEFAULT_REPORT = ROOT / "docs" / "content" / "zhuangzi-glossary-audit.md"
TABLE_API = (
    "https://zh.wikisource.org/w/api.php?"
    "action=parse&page=%E9%80%9A%E7%94%A8%E8%A7%84%E8%8C%83%E6%B1%89%E5%AD%97%E8%A1%A8"
    "&prop=wikitext&format=json&formatversion=2"
)
USER_AGENT = "RockhammerLabs-Zhuangzi-Editorial/1.0 (hello@rockhammerlabs.com)"


def fetch_table_wikitext() -> str:
    request = urllib.request.Request(TABLE_API, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["parse"]["wikitext"]


def parse_tier(wikitext: str, heading: str, next_heading: str) -> set[str]:
    section = wikitext.split(heading, 1)[1].split(next_heading, 1)[0]
    return {
        match.group(1)
        for match in re.finditer(r"^:\d{4}\s+([^\s{])", section, re.MULTILINE)
    }


def is_han_character(character: str) -> bool:
    return unicodedata.category(character).startswith("L") and (
        "CJK" in unicodedata.name(character, "")
        or "IDEOGRAPH" in unicodedata.name(character, "")
    )


def load_documents() -> tuple[dict, dict[str, list[dict]]]:
    master = json.loads(MASTER.read_text(encoding="utf-8"))
    supplement = json.loads(SUPPLEMENT.read_text(encoding="utf-8"))
    supplemental_entries = {
        chapter["chapterID"]: chapter["entries"]
        for chapter in supplement["chapters"]
    }
    return master, supplemental_entries


def context(text: str, character: str, radius: int = 7) -> str:
    index = text.find(character)
    if index < 0:
        return ""
    return text[max(0, index - radius): min(len(text), index + radius + 1)].replace("\n", "／")


def build_report() -> tuple[str, int]:
    wikitext = fetch_table_wikitext()
    tier1 = parse_tier(wikitext, "==一级字表==", "==二级字表==")
    tier2 = parse_tier(wikitext, "==二级字表==", "==三级字表==")
    common_and_general = tier1 | tier2
    if len(tier1) < 3_490 or len(tier2) < 2_990:
        raise RuntimeError("The official character table could not be parsed completely")

    master, supplemental_entries = load_documents()
    lines = [
        "# 《庄子》生僻字词覆盖审计",
        "",
        "筛选基线：2013《通用规范汉字表》。一级字表用于基础教育和文化普及；",
        "二级字表覆盖一般社会应用。三级字及表外汉字进入高风险读音候选，",
        "再由篇章词表以完整词语、人名或固定搭配覆盖。",
        "",
        "| 篇章 | 高风险字 | 已被词条覆盖 | 待编辑 | 覆盖率 |",
        "|---|---:|---:|---:|---:|",
    ]
    detail_lines: list[str] = []
    total_candidates = 0
    total_covered = 0

    for chapter in master["chapters"]:
        entries = chapter.get("glossary", []) + supplemental_entries.get(chapter["id"], [])
        counts = Counter(
            character
            for character in chapter["originalText"]
            if is_han_character(character) and character not in common_and_general
        )
        candidates = set(counts)
        covered = {
            character
            for entry in entries
            for character in entry["term"]
            if character in candidates
        }
        missing = sorted(candidates - covered, key=lambda item: (-counts[item], item))
        total_candidates += len(candidates)
        total_covered += len(covered)
        coverage = 100 if not candidates else round(len(covered) * 100 / len(candidates))
        lines.append(
            f'| {chapter["number"]:02d}《{chapter["title"]}》 | '
            f"{len(candidates)} | {len(covered)} | {len(missing)} | {coverage}% |"
        )
        if missing:
            detail_lines.extend([
                "",
                f'## {chapter["number"]:02d}《{chapter["title"]}》待编辑候选',
                "",
            ])
            detail_lines.extend(
                f"- `{character}`（出现 {counts[character]} 次）：{context(chapter['originalText'], character)}"
                for character in missing
            )

    overall = 100 if not total_candidates else round(total_covered * 100 / total_candidates)
    lines.extend([
        "",
        f"篇章-字符候选总数：{total_candidates}；已覆盖：{total_covered}；整体覆盖率：{overall}%。",
        "",
        "说明：同一个字在不同篇章可能处于不同词义，因此按篇章分别计算。",
        "覆盖不等于机械高亮单字；实际词条应尽可能取完整词组。",
    ])
    lines.extend(detail_lines)
    return "\n".join(lines) + "\n", total_candidates - total_covered


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write-report", nargs="?", const=str(DEFAULT_REPORT))
    parser.add_argument("--fail-on-missing", action="store_true")
    arguments = parser.parse_args()

    report, missing_count = build_report()
    if arguments.write_report:
        output = Path(arguments.write_report)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(report, encoding="utf-8")
        print(f"Wrote {output}")
    else:
        print(report, end="")
    if arguments.fail_on_missing and missing_count:
        raise SystemExit(f"{missing_count} high-risk chapter-character candidates remain")


if __name__ == "__main__":
    main()
