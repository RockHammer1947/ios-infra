#!/usr/bin/env python3
"""Read-only mechanical checks for pending editorial drafts and Swift exports.

This checker establishes neither native-language quality nor narrator approval.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

from localize_content import EDITIONS, same_shape


PENDING_STATUS = "agent-edited-awaiting-cross-edition-and-audio-acceptance"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(lines: list[str]) -> str:
    return " ".join(" ".join(lines).split())


def text_list(value, context):
    if not isinstance(value, list) or not value or any(
            not isinstance(text, str) or not text.strip() for text in value):
        raise ValueError(f"{context}: expected nonempty text lines")
    return value


def version_one(value, context):
    if type(value) is not int or value != 1:
        raise ValueError(f"{context}: unsupported schema version")


def verify_pending_pilot(book_path: Path, manuscript_path: Path,
                         review_path: Path, scripts_root: Path) -> dict:
    book_data, chapter_data = book_path.read_bytes(), manuscript_path.read_bytes()
    book, chapter = json.loads(book_data), json.loads(chapter_data)
    review = json.loads(review_path.read_bytes())
    locale, number = review.get("locale"), chapter.get("number")
    if type(number) is not int or not 1 <= number <= 81 or locale not in EDITIONS:
        raise ValueError("chapter/locale identity mismatch")
    name = review.get("scriptsDirectory", f"{locale}-agent-ch{number:02d}-v1")
    if not isinstance(name, str) or not name or Path(name).name != name or name in (".", ".."):
        raise ValueError("unsafe scriptsDirectory")
    root = scripts_root.resolve()
    directory = (root / name).resolve()
    if directory.parent != root:
        raise ValueError("scriptsDirectory resolves outside the scripts root")
    scripts = {}
    for mode in ("original", "interpretation"):
        path = directory / f"chapter-{number:02d}-{mode}.script.json"
        if path.resolve().parent != directory:
            raise ValueError("script path resolves outside its directory")
        scripts[mode] = {"path": path, "document": json.loads(path.read_bytes())}
    return verify_pending_documents(book, digest(book_data), chapter, digest(chapter_data),
                                    review, scripts, manuscript_path, scripts_root)


def verify_pending_documents(book, book_hash, chapter, chapter_hash, review, scripts,
                             manuscript_path: Path, scripts_root: Path) -> dict:
    """Apply the same editorial checks to documents already read/hash-verified.

    Hashes describe their original file bytes, not re-serialized JSON. The caller
    must pair parsed documents with those bytes' hashes; no IO or approval occurs.
    """
    version_one(review.get("schemaVersion"), "review")
    locale, number = review.get("locale"), chapter.get("number")
    if locale not in EDITIONS or manuscript_path.parent.name != locale:
        raise ValueError("review locale does not match the manuscript directory")
    if type(number) is not int or not 1 <= number <= 81 \
            or type(review.get("chapter")) is not int or review["chapter"] != number:
        raise ValueError("chapter identity mismatch")
    if review.get("humanApproval") is not False or review.get("readyForApp") is not False \
            or review.get("status") != PENDING_STATUS:
        raise ValueError("mechanical pending-draft checks cannot establish release approval")
    if review.get("chineseBookSHA256") != book_hash:
        raise ValueError("review Chinese source hash is stale")
    if review.get("chapterSHA256") != chapter_hash:
        raise ValueError("review chapter hash is stale")
    sources = [item for item in book["chapters"] if item["number"] == number]
    if len(sources) != 1:
        raise ValueError("expected exactly one source chapter")
    same_shape(sources[0], chapter)
    if re.search(r"[\u3400-\u9fff\uf900-\ufaff\U00020000-\U000323af]", json.dumps(chapter, ensure_ascii=False)):
        raise ValueError("untranslated Han text remains in manuscript")

    reading = " ".join(chapter["original"])
    references = [(f"pairs[{i}].original", pair["original"])
                  for i, pair in enumerate(chapter["pairs"])]
    references += [(f"interpretation[{i}].quote", section["quote"])
                   for i, section in enumerate(chapter["interpretation"]) if "quote" in section]
    references += [(f"notes[{i}].ref", note["ref"])
                   for i, note in enumerate(chapter["notes"])]
    for name, reference in references:
        if not reference.strip() or reference not in reading:
            raise ValueError(f"{name}: not an exact Text substring")

    name = review.get("scriptsDirectory", f"{locale}-agent-ch{number:02d}-v1")
    if not isinstance(name, str) or not name or Path(name).name != name or name in (".", ".."):
        raise ValueError("unsafe scriptsDirectory")
    root = scripts_root.resolve()
    directory = (root / name).resolve()
    if directory.parent != root:
        raise ValueError("scriptsDirectory resolves outside the scripts root")
    reflection = []
    for section in chapter["interpretation"]:
        reflection.append(section["heading"])
        if section.get("quote", "").strip():
            reflection.append(EDITIONS[locale]["prefix"] + section["quote"].strip())
        reflection.extend(section["paragraphs"])
    results = {}
    if not isinstance(scripts, dict) or set(scripts) != {"original", "interpretation"}:
        raise ValueError("both complete app script documents are required")
    for label, mode, expected in (("Text", "original", chapter["original"]),
                                  ("Reflection", "interpretation", reflection)):
        path = directory / f"chapter-{number:02d}-{mode}.script.json"
        if path.resolve().parent != directory or Path(scripts[mode]["path"]).resolve() != path.resolve():
            raise ValueError(f"{label}: script path resolves outside its directory")
        script = scripts[mode]["document"]
        version_one(script.get("schemaVersion"), label)
        if type(script.get("chapter")) is not int or script["chapter"] != number \
                or script.get("locale") != locale or script.get("mode") != mode:
            raise ValueError(f"{label}: script identity mismatch")
        if script.get("sourceSHA256") != chapter_hash:
            raise ValueError(f"{label}: script source hash is stale")
        lines = text_list(script.get("lines"), label)
        segments = text_list(script.get("segments"), label)
        if lines != expected:
            raise ValueError(f"{label}: lines differ from the app's reading order")
        if canonical(segments) != canonical(expected):
            raise ValueError(f"{label}: segment coverage differs from the complete reading")
        script_hash = digest(canonical(expected).encode("utf-8"))
        if script.get("scriptSHA256") != script_hash:
            raise ValueError(f"{label}: script text hash mismatch")
        record = review.get("scripts", {}).get(label, {})
        if type(record.get("segments")) is not int or record["segments"] != len(segments) \
                or record.get("sha256") != script_hash:
            raise ValueError(f"{label}: review script record is stale")
        results[label] = {"segments": len(segments), "sha256": script_hash}
    return {"locale": locale, "chapter": number, "chapterSHA256": chapter_hash,
            "paragraphCounts": [len(section["paragraphs"]) for section in chapter["interpretation"]],
            "scripts": results, "releaseReady": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("--drafts-root", type=Path, required=True)
    parser.add_argument("--scripts-root", type=Path, required=True)
    parser.add_argument("--locale", action="append", choices=EDITIONS, required=True)
    parser.add_argument("--chapters", type=int, nargs="+", default=[1, 8, 38])
    args = parser.parse_args()
    results = []
    for locale in args.locale:
        for number in args.chapters:
            manuscript = args.drafts_root / locale / f"chapter-{number:02d}.json"
            results.append(verify_pending_pilot(
                args.book, manuscript, manuscript.with_name(f"chapter-{number:02d}.review.json"),
                args.scripts_root))
    print(json.dumps({"schemaVersion": 1, "kind": "mechanical-pending-draft-check",
                      "verifiedChapters": len(results), "results": results,
                      "nativeLanguageOrAudioApproval": False}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(f"Editorial pilot validation failed: {error}", file=sys.stderr)
        sys.exit(1)
