"""Prepare a fresh, local Chang Dao resource overlay from exact release evidence."""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import mkdtemp
from zipfile import BadZipFile

from changdao_release_artifact import (
    CONTENT, ENGLISH_BOOK_SHA256, ENGLISH_ENTRY_SHA256, ENGLISH_MODEL_SHA256,
    IDENTITIES, RELEASE_SCOPES, bundle, check_catalog, check_receipts,
    check_release, edition_scripts, evidence_file, identity, release_locales, v1,
)
from localize_content import EDITIONS as EDITORIAL_EDITIONS
from production_preflight import (
    MAX_JSON_BYTES, acceptance_runtime, inventory, load_json, parse_json_bytes, PinnedJSONReader, require_hash, within,
)


ROOT = Path(__file__).resolve().parents[2]
DISPLAY_NAMES = {"de-DE": "Deutsch", "es-ES": "Español", "fr-FR": "Français",
                 "it-IT": "Italiano", "pt-BR": "Português (Brasil)", "pt-PT": "Português (Portugal)"}
SEAL = "staging-receipt.json"
ENGLISH_BASELINE_COMMIT = "ad95afe2fad1de7d3c24dfdd9f9c55b3e66cfd3e"
ENGLISH_MANIFEST_SHA256 = "b1df53c0a94dd9d2e737a984b99ffe1af4711789ea343c736314e23276110992"
ENGLISH_STAGE_PATH = "content/chapters-en.json"


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def resource_paths(locales):
    return ({f"content/chapters-{locale}.json" for locale in locales} |
            {f"app/narration-catalog-{locale}.json" for locale in locales} |
            {"content/content-manifest.json", ENGLISH_STAGE_PATH})


def file_map(root, *, expected_scope=None):
    """Accept exact expected metadata, never a directory glob of artifacts."""
    seal = load_json(root / SEAL)
    scope = seal.get("scope", "all-regions")
    if expected_scope is not None and scope != expected_scope:
        raise ValueError("Release stage scope does not match the requested release scope")
    locales = release_locales(scope)
    paths = resource_paths(locales)
    if not v1(seal) or seal.get("kind") != "changdao-release-resource-stage" \
            or set(seal["files"]) != paths or set(seal["sourceEditionSHA256"]) != locales \
            or set(seal["runtimeSHA256"]) != locales or set(seal["speechLayoutSHA256"]) != locales:
        raise ValueError("Invalid release staging receipt")
    for field in ("sourceEditionSHA256", "runtimeSHA256", "speechLayoutSHA256"):
        for value in seal[field].values():
            require_hash(value, field)
    files = {}
    for name in sorted(paths):
        path = root / name
        resolved = path.resolve(strict=True)
        if not resolved.is_relative_to(root) or resolved != path or not path.is_file() \
                or path.stat().st_size > MAX_JSON_BYTES:
            raise ValueError("Stage resource must be a bounded regular file, not a symlink")
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != require_hash(seal["files"][name], name):
            raise ValueError(f"Staged resource bytes changed: {name}")
        files[name] = raw
    return seal, files


def collect_resources(source, approvals, storage_root, runtime_roots, evidence, version, baseline, *, scope="all-regions"):
    locales = release_locales(scope)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", version):
        raise ValueError("Explicit content version required")
    if not v1(approvals) or approvals.get("kind") != "narration-production-acceptance" \
            or set(approvals.get("editions", {})) != locales:
        raise ValueError(f"Editorial and narrator acceptance is required for exactly {sorted(locales)}")
    evidence = Path(evidence).resolve(strict=True)
    source = source["editions"]
    runtime_ids = {}
    for locale in sorted(locales):
        try:
            runtime_ids[locale] = acceptance_runtime(source[locale], approvals["editions"][locale], locale,
                                                     storage_root, runtime_roots)
        except (KeyError, TypeError, ValueError, OSError) as exc:
            raise ValueError(f"{locale}: {exc}") from exc

    english_manifest, english_book = baseline
    manifest = deepcopy(english_manifest)
    if not v1(manifest) or manifest["defaultLocale"] != "en-US" \
            or [row["locale"] for row in manifest["editions"]] != ["en-US"]:
        raise ValueError("Expected the original English-only baseline")
    english = manifest["editions"][0]
    edition_scripts(lambda _: english_book, english)
    manifest["contentVersion"] = version
    result, reader = {ENGLISH_STAGE_PATH: english_book}, PinnedJSONReader()
    for locale in sorted(locales):
        try:
            chapters, manuscript_pins, script_hashes = {}, {}, {}
            for item in source[locale]["items"]:
                chapter = item["chapter"]
                manuscript_pin = item["manuscript"]
                if chapter not in chapters:
                    _, doc = reader.read(manuscript_pin["path"], [storage_root], expected=manuscript_pin)
                    if type(doc["number"]) is not int or doc["number"] != chapter:
                        raise ValueError("Manuscript canonical chapter ID changed")
                    chapters[chapter], manuscript_pins[chapter] = doc, manuscript_pin
                key = f"{chapter}.{item['mode']}"
                if item["locale"] != locale or item["sourceSHA256"] != manuscript_pin["sha256"] \
                        or manuscript_pins[chapter] != manuscript_pin or key in script_hashes:
                    raise ValueError("Reading inventory is inconsistent")
                script_hashes[key] = item["scriptSHA256"]
            book = {"chapters": [doc for _, doc in sorted(chapters.items())]}
            book_sha = identity(book)
            if book_sha != source[locale]["editorialBookSHA256"]:
                raise ValueError("Combined edition differs from the inventoried editorial book")
            raw = encode(book)
            entry = {"locale": locale, "displayName": DISPLAY_NAMES[locale], "direction": "ltr",
                     "file": f"editions/chapters.{locale}.json", "chapterCount": 81,
                     "sha256": sha256(raw).hexdigest(),
                     "speech": {"quotePrefix": EDITORIAL_EDITIONS[locale]["prefix"]}}
            if set(script_hashes) != IDENTITIES or edition_scripts(lambda _: raw, entry) != script_hashes:
                raise ValueError("Combined edition does not match all 162 Swift speech hashes")
            plan = parse_json_bytes(evidence_file(evidence, locale, "plan"))
            catalog = {"publicationStatus": "approved-for-release", "manifest": plan["catalogCandidate"]["manifest"]}
            verified = check_catalog(catalog, locale, version, script_hashes)
            runtime, runtime_hash = runtime_ids[locale]
            check_receipts(evidence, verified, editorial_book_sha=book_sha, source_approval={
                "sourceEditionSHA256": source[locale]["editionSHA256"],
                "speechLayoutSHA256": source[locale]["speechLayoutSHA256"],
                "runtimeSHA256": runtime_hash,
                "sourceVoice": runtime["voiceID"],
            })
            manifest["editions"].append(entry)
            result[f"content/chapters-{locale}.json"] = raw
            result[f"app/narration-catalog-{locale}.json"] = encode(catalog)
        except (KeyError, TypeError, ValueError, OSError) as exc:
            raise ValueError(f"{locale}: {exc}") from exc
    reader.verify_unchanged()
    result["content/content-manifest.json"] = encode(manifest)
    return result, {"schemaVersion": 1, "kind": "changdao-release-resource-stage",
                    "contentVersion": version, "scope": scope, "englishBaselineSHA256": english["sha256"],
                    "sourceEditionSHA256": {locale: source[locale]["editionSHA256"] for locale in sorted(locales)},
                    "speechLayoutSHA256": {locale: source[locale]["speechLayoutSHA256"] for locale in sorted(locales)},
                    "runtimeSHA256": {locale: runtime_ids[locale][1] for locale in sorted(locales)},
                    "files": {name: sha256(raw).hexdigest() for name, raw in sorted(result.items())},
                    "networkWritesPerformed": False, "deviceAcceptanceEstablished": False}


def write_stage(output, files, seal):
    output = Path(output)
    parent = output.parent.resolve(strict=True)
    output = parent / output.name
    if output.exists() or output.is_symlink():
        raise ValueError("Stage output must be a fresh directory")
    temporary = Path(mkdtemp(prefix=".changdao-stage-", dir=parent))
    try:
        (temporary / "content").mkdir()
        (temporary / "app").mkdir()
        for name, raw in files.items():
            (temporary / name).write_bytes(raw)
        (temporary / SEAL).write_bytes(encode(seal))
        file_map(temporary)
        # macOS rename may replace an empty directory. Reserve the target
        # explicitly before copying our files; remove only our own temp tree.
        output.mkdir()
        try:
            temporary.rename(output)
        except BaseException:
            output.rmdir()
            raise
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)


def baseline_at(root):
    def checked_blob(path, expected):
        try:
            raw = subprocess.run(["git", "-C", str(root), "show", f"{ENGLISH_BASELINE_COMMIT}:{path}"],
                                 check=True, capture_output=True).stdout
        except subprocess.CalledProcessError as error:
            raise ValueError("The shipped English baseline commit must be available locally") from error
        if sha256(raw).hexdigest() != expected:
            raise ValueError("The shipped English baseline bytes do not match the archive pin")
        return raw

    manifest = parse_json_bytes(checked_blob("SharedContent/releases/en-v1/manifest.json", ENGLISH_MANIFEST_SHA256))
    book = checked_blob("SharedContent/editions/chapters.en-US.json", ENGLISH_BOOK_SHA256)
    if identity(manifest["editions"][0]) != ENGLISH_ENTRY_SHA256:
        raise ValueError("The shipped English edition metadata does not match the archive pin")
    model = (root / "RemoteModels/melo-en-fp32-v1.json").read_bytes()
    if sha256(model).hexdigest() != ENGLISH_MODEL_SHA256:
        raise ValueError("The current source changed the shipped English model delivery contract")
    return manifest, book


def verify_stage(stage, evidence, baseline, *, scope="all-regions"):
    evidence = Path(evidence).resolve(strict=True)
    seal, files = file_map(stage.resolve(strict=True), expected_scope=scope)
    locales = release_locales(scope)
    editions = locales | {"en-US"}
    manifest = parse_json_bytes(files["content/content-manifest.json"])
    entries = {entry["locale"]: entry for entry in manifest["editions"]}
    english_manifest, english_book = baseline
    if not v1(manifest) or len(manifest["editions"]) != len(editions) or set(entries) != editions \
            or manifest["defaultLocale"] != "en-US" or manifest["contentVersion"] != seal["contentVersion"] \
            or entries["en-US"] != english_manifest["editions"][0] \
            or files[ENGLISH_STAGE_PATH] != english_book \
            or sha256(english_book).hexdigest() != entries["en-US"]["sha256"] \
            or seal["englishBaselineSHA256"] != entries["en-US"]["sha256"]:
        raise ValueError("Stage content manifest or existing English baseline changed")
    for locale in sorted(locales):
        chapter_bytes = files[f"content/chapters-{locale}.json"]
        scripts = edition_scripts(lambda _: chapter_bytes, entries[locale])
        catalog = parse_json_bytes(files[f"app/narration-catalog-{locale}.json"])
        verified = check_catalog(catalog, locale, seal["contentVersion"], scripts)
        check_receipts(evidence, verified, editorial_book_sha=identity(parse_json_bytes(chapter_bytes)), source_approval={
            "sourceEditionSHA256": seal["sourceEditionSHA256"][locale],
            "speechLayoutSHA256": seal["speechLayoutSHA256"][locale],
            "runtimeSHA256": seal["runtimeSHA256"][locale],
        })
    return seal


def compare_stage(read, stage):
    """Detect replacement of any staged text/catalog bytes in the exported IPA."""
    seal, files = file_map(stage.resolve(strict=True))
    for name, raw in files.items():
        kind, filename = name.split("/")
        path = CONTENT + filename if kind == "content" else filename
        if read(path) != raw:
            raise ValueError(f"Exported IPA differs from the verified resource stage: {filename}")
    if sha256(read(CONTENT + "chapters-en.json")).hexdigest() != seal["englishBaselineSHA256"]:
        raise ValueError("Exported IPA changed the existing English chapter bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    prepare = sub.add_parser("prepare")
    for field in ("core-map", "storage-root", "acceptance", "output"):
        prepare.add_argument("--" + field, type=Path, required=True)
    prepare.add_argument("--runtime-root", type=Path, required=True, action="append")
    prepare.add_argument("--content-version", required=True)
    verify = sub.add_parser("verify")
    verify.add_argument("--stage", type=Path, required=True)
    verify.add_argument("--artifact", type=Path)
    for cmd in (prepare, verify):
        cmd.add_argument("--evidence-dir", type=Path, required=True)
        cmd.add_argument("--scope", choices=tuple(RELEASE_SCOPES), default="all-regions")
    args = parser.parse_args()
    try:
        baseline = baseline_at(ROOT)
        evidence = args.evidence_dir.resolve(strict=True)
        if args.action == "prepare":
            storage = args.storage_root.resolve(strict=True)
            if not storage.is_mount():
                raise ValueError("Use a mounted NAS as the manuscript and acceptance source")
            approvals = load_json(within(args.acceptance, [storage], "acceptance"))
            source = inventory(ROOT / "SharedContent/editions/chapters.zh-Hans.json", args.core_map, storage)
            files, receipt = collect_resources(source, approvals, storage, args.runtime_root, evidence,
                                               args.content_version, baseline, scope=args.scope)
            write_stage(args.output, files, receipt)
        else:
            receipt = verify_stage(args.stage, evidence, baseline, scope=args.scope)
            if args.artifact is not None:
                check_release(args.artifact, evidence, scope=args.scope)
                with bundle(args.artifact) as (read, _):
                    compare_stage(read, args.stage)
        print(json.dumps({key: receipt[key] for key in ("kind", "contentVersion", "networkWritesPerformed")}))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, BadZipFile) as exc:
        parser.exit(1, f"Chang Dao stage blocked: {exc}\n")


if __name__ == "__main__":
    main()
