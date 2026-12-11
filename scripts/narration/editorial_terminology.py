#!/usr/bin/env python3
"""Read-only primary-reading terminology inventory, never an approval engine."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re


POLICY_PATH = Path(__file__).with_name("edition_terminology.json")
LOCALES = ("de-DE", "fr-FR", "es-ES", "it-IT", "pt-PT", "pt-BR")


def validate_policy(policy):
    if not isinstance(policy, dict) or type(policy.get("schemaVersion")) is not int \
            or policy["schemaVersion"] != 1:
        raise ValueError("unsupported terminology policy")
    if policy.get("releaseApproval") is not False:
        raise ValueError("terminology policy cannot establish release approval")
    if set(policy.get("locales", {})) != set(LOCALES):
        raise ValueError("terminology policy must cover all six locales")
    for item in policy["locales"].values():
        if not isinstance(item, dict) or any(not isinstance(item.get(key), str)
                or not item[key].strip() for key in
                ("daoReadingName", "virtueReadingName", "unforcedAction")):
            raise ValueError("missing native terminology guidance")
        tokens = item.get("forbiddenDaoReadingTokens")
        if not isinstance(tokens, list) or len(tokens) != 2 \
                or any(not isinstance(token, str) for token in tokens) \
                or {token.casefold() for token in tokens} != {"dao", "tao"}:
            raise ValueError("expected bounded whole-token reading aliases")
    return policy


def load_policy(path=POLICY_PATH):
    return validate_policy(json.loads(Path(path).read_bytes()))


def generation_guidance(locale, policy=None):
    policy = validate_policy(policy) if policy is not None else load_policy()
    if locale not in policy["locales"]:
        raise ValueError("unsupported locale")
    item = policy["locales"][locale]
    return (
        f"Use {item['daoReadingName']} consistently as the main reading-text name. "
        f"Use {item['daoReadingName']} in ordinary Reflection prose as well. "
        "Dao may identify the Chinese word in an explicitly explained Reflection passage; "
        "keep named Chinese expressions, distinct homophones and book titles intact. "
        "Do not switch the main reading or ordinary exposition between Dao/Tao and its native name. "
        f"Use {item['virtueReadingName']} without moral superiority or self-display, "
        f"and {item['unforcedAction']} for unforced action, not passivity. "
        "Keep legitimate contextual meanings, ordinary path metaphors and classical variants."
    )


def check_primary_reading(locale, chapter, policy=None):
    policy = validate_policy(policy) if policy is not None else load_policy()
    if locale not in policy["locales"]:
        raise ValueError("unsupported locale")
    if not isinstance(chapter, dict) or type(chapter.get("number")) is not int \
            or not 1 <= chapter["number"] <= 81:
        raise ValueError("invalid chapter identity")
    lines = chapter.get("original")
    if not isinstance(lines, list) or not lines or any(
            not isinstance(line, str) or not line.strip() for line in lines):
        raise ValueError("expected nonempty primary reading lines")
    item = policy["locales"][locale]
    pattern = re.compile(r"(?<!\w)(?:" + "|".join(
        re.escape(token) for token in item["forbiddenDaoReadingTokens"]) + r")(?!\w)", re.I)
    findings = []
    for index, text in enumerate(lines):
        for match in pattern.finditer(text):
            findings.append({
                "kind": "primary-reading-dao-name-drift",
                "locale": locale, "chapter": chapter["number"],
                "path": ["original", index], "matchedText": match.group(),
                "preferredReadingName": item["daoReadingName"],
                "codepointRange": [match.start(), match.end()],
                "offsetUnit": "unicode-codepoints-not-audio-cues",
                "context": text[max(0, match.start() - 60):match.end() + 90],
                "automaticReplacementApplied": False,
            })
    return findings


def audit_editions(drafts_root, book_path, locales, chapter_numbers, policy=None):
    policy = validate_policy(policy) if policy is not None else load_policy()
    locales, numbers = list(locales), list(chapter_numbers)
    if not locales or len(set(locales)) != len(locales) \
            or any(locale not in LOCALES for locale in locales):
        raise ValueError("invalid or repeated locale")
    if not numbers or len(set(numbers)) != len(numbers) \
            or any(type(n) is not int or not 1 <= n <= 81 for n in numbers):
        raise ValueError("invalid or repeated chapter")
    book_bytes = Path(book_path).read_bytes()
    book = json.loads(book_bytes)
    source_numbers = [chapter["number"] for chapter in book["chapters"]]
    if len(set(source_numbers)) != len(source_numbers) or not set(numbers) <= set(source_numbers):
        raise ValueError("Chinese source identity mismatch")
    results = []
    for locale in locales:
        for number in numbers:
            path = Path(drafts_root) / locale / f"chapter-{number:02d}.json"
            data = path.read_bytes()
            chapter = json.loads(data)
            if chapter.get("number") != number:
                raise ValueError("manuscript chapter identity mismatch")
            findings = check_primary_reading(locale, chapter, policy)
            results.append({"locale": locale, "chapter": number,
                            "chapterSHA256": hashlib.sha256(data).hexdigest(),
                            "findings": findings})
    count = sum(len(row["findings"]) for row in results)
    policy_bytes = json.dumps(policy, sort_keys=True, ensure_ascii=False).encode()
    return {
        "schemaVersion": 1, "kind": "read-only-primary-reading-surface-audit",
        "chineseBookSHA256": hashlib.sha256(book_bytes).hexdigest(),
        "policyCanonicalSHA256": hashlib.sha256(policy_bytes).hexdigest(),
        "chaptersChecked": len(results),
        "completeSixLocaleCoverage": set(locales) == set(LOCALES)
            and set(numbers) == set(range(1, 82)),
        "chaptersWithSurfaceDrift": sum(bool(row["findings"]) for row in results),
        "surfaceDriftOccurrences": count, "primaryReadingSurfaceConsistent": count == 0,
        "semanticOrNativeApproval": False, "releaseReady": False,
        "scope": "Main Text naming only; not complete Reflection, semantic, pronunciation or native-prose acceptance",
        "results": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drafts-root", type=Path, required=True)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("--locale", choices=LOCALES, action="append")
    parser.add_argument("--chapters", type=int, nargs="+", default=list(range(1, 82)))
    args = parser.parse_args()
    report = audit_editions(args.drafts_root, args.book,
                            args.locale or LOCALES, args.chapters)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["primaryReadingSurfaceConsistent"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
