#!/usr/bin/env python3
"""Read-only Reflection term inventory with hash-bound editorial decisions.

A spelling match cannot distinguish an ordinary name from an explanation of a
Chinese word. This tool locates occurrences; an editor supplies every decision.
It never rewrites a manuscript or approves meaning, pronunciation or release.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

from editorial_terminology import LOCALES, audit_editions, load_policy


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(",", ":")).encode()).hexdigest()


def reflection_occurrences(locale, chapter):
    if locale not in LOCALES or not isinstance(chapter, dict) \
            or type(chapter.get("number")) is not int or not 1 <= chapter["number"] <= 81:
        raise ValueError("Unsupported locale or chapter identity")
    sections = chapter.get("interpretation")
    if not isinstance(sections, list) or not sections:
        raise ValueError("Nonempty structured Reflection is required")
    rows = []
    chapter_digest = digest(chapter)
    pattern = re.compile(r"(?<!\w)(?:dao|tao)(?!\w)", re.I)
    for index, section in enumerate(sections):
        if not isinstance(section, dict) or not isinstance(section.get("heading"), str) \
                or not section["heading"].strip() or not isinstance(section.get("paragraphs"), list) \
                or not section["paragraphs"] or any(not isinstance(p, str) or not p.strip()
                                                    for p in section["paragraphs"]):
            raise ValueError("Invalid Reflection heading or paragraphs")
        fields = [(["interpretation", index, "heading"], section["heading"])]
        if "quote" in section:
            if not isinstance(section["quote"], str):
                raise ValueError("Invalid Reflection quotation")
            fields.append((["interpretation", index, "quote"], section["quote"]))
        fields.extend((["interpretation", index, "paragraphs", j], text)
                      for j, text in enumerate(section["paragraphs"]))
        for path, text in fields:
            for match in pattern.finditer(text):
                identity = {"locale": locale, "chapter": chapter["number"],
                            "chapterCanonicalSHA256": chapter_digest, "path": path,
                            "paragraphSHA256": hashlib.sha256(text.encode()).hexdigest(),
                            "codepointRange": [match.start(), match.end()],
                            "matchedText": match.group()}
                rows.append({**identity, "occurrenceID": digest(identity),
                             "offsetUnit": "unicode-codepoints-not-audio-cues",
                             "context": text[max(0, match.start() - 100):match.end() + 150],
                             "contextDecision": "pending-explicit-review",
                             "automaticReplacementApplied": False})
    return rows


def audit_reflection_editions(drafts_root, book_path, locales, chapter_numbers):
    locales, numbers = list(locales), list(chapter_numbers)
    primary = audit_editions(drafts_root, book_path, locales, numbers)
    results = []
    for row in primary["results"]:
        path = Path(drafts_root) / row["locale"] / f"chapter-{row['chapter']:02d}.json"
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != row["chapterSHA256"]:
            raise ValueError("Manuscript changed during read-only inventory")
        occurrences = reflection_occurrences(row["locale"], json.loads(data))
        results.append({"locale": row["locale"], "chapter": row["chapter"],
                        "chapterSHA256": row["chapterSHA256"], "occurrences": occurrences})
    return {
        "schemaVersion": 1, "kind": "read-only-reflection-context-inventory",
        "chineseBookSHA256": primary["chineseBookSHA256"],
        "policyCanonicalSHA256": digest(load_policy()),
        "chaptersChecked": len(results),
        "completeSixLocaleCoverage": primary["completeSixLocaleCoverage"],
        "occurrencesFound": sum(len(r["occurrences"]) for r in results),
        "contextDecisionsApplied": False, "semanticOrNativeApproval": False,
        "releaseReady": False, "scope": "Dao/Tao context only; not all terminology or meaning",
        "results": results,
    }


def check_context_decisions(inventory, decisions):
    if inventory.get("semanticOrNativeApproval") is not False or inventory.get("releaseReady") is not False:
        raise ValueError("Context inventory cannot claim semantic or release approval")
    results = inventory.get("results")
    if not isinstance(results, list) or not results or not isinstance(decisions, list):
        raise ValueError("Expected inventory rows and explicit decision list")
    coverage = [(r["locale"], r["chapter"]) for r in results]
    expected_coverage = {(locale, chapter) for locale in LOCALES for chapter in range(1, 82)}
    complete = set(coverage) == expected_coverage
    if len(set(coverage)) != len(coverage) or inventory.get("chaptersChecked") != len(results) \
            or inventory.get("completeSixLocaleCoverage") is not complete:
        raise ValueError("Inventory coverage flags do not match the actual rows")
    rows = [row for result in results for row in result["occurrences"]]
    expected = {row["occurrenceID"] for row in rows}
    if len(expected) != len(rows) or inventory.get("occurrencesFound") != len(rows):
        raise ValueError("Repeated or inconsistent occurrence identity")
    seen = set()
    for decision in decisions:
        if not isinstance(decision, dict) or decision.get("occurrenceID") not in expected \
                or decision["occurrenceID"] in seen:
            raise ValueError("Missing, stale or repeated contextual decision")
        if decision.get("action") not in {"retain-explained-term", "revise-running-prose"} \
                or not isinstance(decision.get("reason"), str) or not decision["reason"].strip() \
                or any(decision.get(key) is True for key in
                       ("releaseReady", "humanApproval", "semanticOrNativeApproval")):
            raise ValueError("Invalid contextual decision or unsupported approval claim")
        seen.add(decision["occurrenceID"])
    if seen != expected:
        raise ValueError("Every inventoried occurrence requires one explicit decision")
    return {"occurrencesReviewed": len(rows), "completeSixLocaleCoverage": complete,
            "retainedExplainedTerms": sum(d["action"] == "retain-explained-term" for d in decisions),
            "runningProseRevisions": sum(d["action"] == "revise-running-prose" for d in decisions),
            "semanticOrNativeApproval": False, "releaseReady": False,
            "decisionsDoNotApplyTextEdits": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drafts-root", type=Path, required=True)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("--locale", choices=LOCALES, action="append")
    parser.add_argument("--chapters", type=int, nargs="+", default=list(range(1, 82)))
    parser.add_argument("--decisions", type=Path)
    args = parser.parse_args()
    report = audit_reflection_editions(args.drafts_root, args.book, args.locale or LOCALES, args.chapters)
    if args.decisions:
        report["decisionCoverage"] = check_context_decisions(report, json.loads(args.decisions.read_bytes()))
    print(json.dumps(report, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
