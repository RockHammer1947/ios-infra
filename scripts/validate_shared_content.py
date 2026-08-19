#!/usr/bin/env python3
"""Validate the cross-platform Chang Dao content bundle.

The checks intentionally use only Python's standard library so Xcode, Gradle,
and CI can all run the same command without installing a package manager.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CONTENT_ROOT = ROOT / "SharedContent"
MANIFEST_PATH = CONTENT_ROOT / "manifest.json"
HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")


class ValidationError(Exception):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def non_empty_string(value: Any, path: str) -> str:
    require(isinstance(value, str) and bool(value.strip()), f"{path} must be a non-empty string")
    return value


def validate_indexed(items: Any, path: str) -> list[dict[str, Any]]:
    require(isinstance(items, list), f"{path} must be an array")
    result: list[dict[str, Any]] = []
    indices: list[int] = []
    for position, item in enumerate(items):
        require(isinstance(item, dict), f"{path}[{position}] must be an object")
        index = item.get("index")
        require(isinstance(index, int) and index >= 0, f"{path}[{position}].index is invalid")
        indices.append(index)
        result.append(item)
    require(len(indices) == len(set(indices)), f"{path} contains duplicate indices")
    return result


def validate_chapter(chapter: Any, locale: str, expected_number: int) -> None:
    path = f"{locale}.chapters[{expected_number - 1}]"
    require(isinstance(chapter, dict), f"{path} must be an object")
    require(chapter.get("number") == expected_number, f"{path}.number must be {expected_number}")
    non_empty_string(chapter.get("title"), f"{path}.title")

    original = chapter.get("original")
    vernacular = chapter.get("vernacular")
    require(isinstance(original, list) and original, f"{path}.original must not be empty")
    require(isinstance(vernacular, list) and vernacular, f"{path}.vernacular must not be empty")
    require(len(original) == len(vernacular), f"{path} original/vernacular counts differ")
    for index, line in enumerate(original):
        non_empty_string(line, f"{path}.original[{index}]")
    for index, line in enumerate(vernacular):
        non_empty_string(line, f"{path}.vernacular[{index}]")

    pairs = validate_indexed(chapter.get("pairs"), f"{path}.pairs")
    for position, pair in enumerate(pairs):
        non_empty_string(pair.get("original"), f"{path}.pairs[{position}].original")
        non_empty_string(pair.get("vernacular"), f"{path}.pairs[{position}].vernacular")

    notes = validate_indexed(chapter.get("notes"), f"{path}.notes")
    for position, note in enumerate(notes):
        non_empty_string(note.get("ref"), f"{path}.notes[{position}].ref")
        non_empty_string(note.get("text"), f"{path}.notes[{position}].text")

    sections = validate_indexed(chapter.get("interpretation"), f"{path}.interpretation")
    require(bool(sections), f"{path}.interpretation must not be empty")
    for position, section in enumerate(sections):
        non_empty_string(section.get("heading"), f"{path}.interpretation[{position}].heading")
        if "quote" in section:
            non_empty_string(section["quote"], f"{path}.interpretation[{position}].quote")
        paragraphs = section.get("paragraphs")
        require(isinstance(paragraphs, list) and paragraphs, f"{path}.interpretation[{position}].paragraphs must not be empty")
        for paragraph_index, paragraph in enumerate(paragraphs):
            non_empty_string(paragraph, f"{path}.interpretation[{position}].paragraphs[{paragraph_index}]")

    if locale == "en-US":
        serialized = json.dumps(chapter, ensure_ascii=False)
        require(HAN.search(serialized) is None, f"{path} contains Han characters in the English edition")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate(update_hashes: bool) -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    require(manifest.get("schemaVersion") == 1, "manifest.schemaVersion must be 1")
    non_empty_string(manifest.get("contentVersion"), "manifest.contentVersion")
    default_locale = non_empty_string(manifest.get("defaultLocale"), "manifest.defaultLocale")
    editions = manifest.get("editions")
    require(isinstance(editions, list) and editions, "manifest.editions must not be empty")

    locales: list[str] = []
    changed = False
    for edition in editions:
        require(isinstance(edition, dict), "each manifest edition must be an object")
        locale = non_empty_string(edition.get("locale"), "edition.locale")
        locales.append(locale)
        relative_file = non_empty_string(edition.get("file"), f"{locale}.file")
        require(not relative_file.startswith("/"), f"{locale}.file must be relative")
        path = (CONTENT_ROOT / relative_file).resolve()
        require(CONTENT_ROOT.resolve() in path.parents, f"{locale}.file escapes SharedContent")
        require(path.is_file(), f"{locale}.file does not exist: {relative_file}")

        payload = json.loads(path.read_text(encoding="utf-8"))
        chapters = payload.get("chapters") if isinstance(payload, dict) else None
        require(isinstance(chapters, list), f"{locale}.chapters must be an array")
        expected_count = edition.get("chapterCount")
        require(expected_count == 81, f"{locale}.chapterCount must be 81")
        require(len(chapters) == expected_count, f"{locale} contains {len(chapters)} chapters, expected {expected_count}")
        for number, chapter in enumerate(chapters, start=1):
            validate_chapter(chapter, locale, number)

        speech = edition.get("speech")
        require(isinstance(speech, dict), f"{locale}.speech must be an object")
        non_empty_string(speech.get("quotePrefix"), f"{locale}.speech.quotePrefix")

        actual_hash = sha256(path)
        if edition.get("sha256") != actual_hash:
            if update_hashes:
                edition["sha256"] = actual_hash
                changed = True
            else:
                raise ValidationError(
                    f"{locale}.sha256 is stale: expected {actual_hash}; run with --update-hashes"
                )

    require(len(locales) == len(set(locales)), "manifest contains duplicate locales")
    require(default_locale in locales, "manifest.defaultLocale is not registered")

    canonical_editions = {edition["locale"]: edition for edition in editions}
    for release_path in sorted((CONTENT_ROOT / "releases").glob("*/manifest.json")):
        release = json.loads(release_path.read_text(encoding="utf-8"))
        require(
            release.get("schemaVersion") == manifest["schemaVersion"],
            f"{release_path} schemaVersion differs",
        )
        require(
            release.get("contentVersion") == manifest["contentVersion"],
            f"{release_path} contentVersion differs",
        )
        release_editions = release.get("editions")
        require(
            isinstance(release_editions, list) and bool(release_editions),
            f"{release_path} has no editions",
        )
        release_locales: list[str] = []
        for release_edition in release_editions:
            locale = release_edition.get("locale") if isinstance(release_edition, dict) else None
            require(locale in canonical_editions, f"{release_path} contains unknown locale {locale}")
            require(
                release_edition == canonical_editions[locale],
                f"{release_path} {locale} metadata differs from manifest.json",
            )
            release_locales.append(locale)
        require(
            release.get("defaultLocale") in release_locales,
            f"{release_path} default locale is not packaged",
        )
        require(
            len(release_locales) == len(set(release_locales)),
            f"{release_path} contains duplicate locales",
        )

    if changed:
        MANIFEST_PATH.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(f"Validated {len(editions)} editions, 81 chapters each (content {manifest['contentVersion']}).")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--update-hashes", action="store_true")
    args = parser.parse_args()
    try:
        validate(args.update_hashes)
    except (OSError, json.JSONDecodeError, ValidationError) as error:
        print(f"content validation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
