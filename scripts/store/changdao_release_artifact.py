"""Fail closed on a Chang Dao release IPA without complete, evidenced editions."""

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import plistlib
import re
import sys
from xml.parsers.expat import ExpatError
from zipfile import BadZipFile, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "narration"))
from narration_r2_preflight import IDENTITIES, LOCALES, reading_identity
from narration_r2_readback import edition_objects
from narration_r2_storage_readback import JURISDICTIONS, bucket_path, transport_etags
from production_preflight import MAX_JSON_BYTES, identity, parse_json_bytes, require_hash


APP_ID = "com.rockhammerlabs.daodejing"
EDITIONS = LOCALES | {"en-US"}
RELEASE_SCOPES = {"all-regions": frozenset(LOCALES), "french-first": frozenset({"fr-FR"})}
CONTENT = "Frameworks/DaodejingContent.framework/"
# Read back from the shipped 1.0.1 (6) device archive. The same three
# English resources are available in the checked-in v1 mobile checkpoint.
ENGLISH_BOOK_SHA256 = "84f13d8563b821996dc4d1ece3d166cb632d2c061337cdbe25b09e69dff87422"
ENGLISH_ENTRY_SHA256 = "52e31f230dcb1c6bd2f51421c1b5e99bf57ec86a8e1b7517f793837bd71167ff"
ENGLISH_MODEL_SHA256 = "59dd0f43b39788d4badf975a39a37dc28a1c2251473f82abb69e20f810926f65"
LAUNCH_VIDEO = "LaunchAnimation.mp4"
LAUNCH_VIDEO_SHA256 = "fab9112477dce8faff8fa861101fb587f070cdacd13ba1f313a4b33a924b4fb6"
AUDIO_SUFFIXES = {".aac", ".aif", ".aiff", ".alac", ".amr", ".caf", ".flac", ".m4a", ".m4b",
                  ".mka", ".mp3", ".oga", ".ogg", ".opus", ".wav", ".wma"}
VIDEO_SUFFIXES = {".mp4", ".m4v", ".mov", ".webm"}
MODEL_SUFFIXES = {".bin", ".gguf", ".mlmodel", ".mlmodelc", ".mlpackage", ".npy", ".npz",
                  ".onnx", ".ort", ".pt", ".pth", ".safetensors", ".tflite"}
PACKED_SUFFIXES = {".7z", ".bz2", ".gz", ".rar", ".tar", ".tgz", ".xz", ".zip", ".zst"}
REQUIRED_REASON_MANIFESTS = {
    "PrivacyInfo.xcprivacy": {"UserDefaults": "CA92.1", "FileTimestamp": "C617.1", "DiskSpace": "E174.1"},
    "Frameworks/Audio.framework/PrivacyInfo.xcprivacy": {
        "UserDefaults": "CA92.1", "FileTimestamp": "C617.1", "DiskSpace": "E174.1", "SystemBootTime": "35F9.1",
    },
    "Frameworks/ModelDelivery.framework/PrivacyInfo.xcprivacy": {"UserDefaults": "CA92.1"},
    "Frameworks/ReaderFeature.framework/PrivacyInfo.xcprivacy": {"UserDefaults": "CA92.1"},
}


@contextmanager
def bundle(artifact):
    if artifact.suffix == ".xcarchive" and artifact.is_dir():
        apps = list((artifact / "Products/Applications").glob("*.app"))
        if len(apps) != 1 or not apps[0].is_dir():
            raise ValueError("Expected a single main app in the archive")
        root = apps[0].resolve(strict=True)

        def read(path):
            target = (root / path).resolve(strict=True)
            if not target.is_relative_to(root) or not target.is_file() or target.stat().st_size > MAX_JSON_BYTES:
                raise ValueError(f"Unsafe or oversized bundle resource: {path}")
            return target.read_bytes()

        yield read, {p.relative_to(root).as_posix() for p in root.rglob("*")}
        return
    with ZipFile(artifact) as archive:
        entries = archive.infolist()
        apps = [p.filename.removesuffix("Info.plist") for p in entries
                if re.fullmatch(r"Payload/[^/]+\.app/Info\.plist", p.filename)]
        if len(apps) != 1:
            raise ValueError("Expected a single main app in the IPA")
        root = apps[0]
        members = {}
        for entry in entries:
            if not entry.filename.startswith(root) or entry.is_dir():
                continue
            name = entry.filename[len(root):]
            if name in members:
                raise ValueError(f"Duplicate bundle entry: {name}")
            members[name] = entry

        def read(path):
            if path not in members or members[path].file_size > MAX_JSON_BYTES:
                raise ValueError(f"Missing or oversized bundle resource: {path}")
            return archive.read(members[path])

        yield read, set(members)


def v1(obj):
    return isinstance(obj, dict) and type(obj.get("schemaVersion")) is int and obj["schemaVersion"] == 1


def nonblank(text):
    return isinstance(text, str) and bool(text.strip())


def string_list(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def optional_rows(chapter, field, strings):
    rows = chapter.get(field)
    return rows is None or (isinstance(rows, list) and all(
        type(row["index"]) is int and all(isinstance(row[key], str) for key in strings)
        for row in rows
    ))


def speech_hash(lines):
    # export_scripts.swift hashes canonical speech lines, not word segments.
    # Reject Python-only whitespace controls instead of interpreting them differently.
    if not string_list(lines) or not lines or any(re.search(r"[\x1c-\x1f]", line) for line in lines):
        raise ValueError("Missing or invalid speech lines")
    speech = " ".join(" ".join(lines).split())
    if not speech:
        raise ValueError("Empty speech script")
    return sha256(speech.encode()).hexdigest()


def edition_scripts(read, entry):
    locale = entry["locale"]
    if type(entry["chapterCount"]) is not int or entry["chapterCount"] != 81 \
            or entry["direction"] != "ltr" or not nonblank(entry["displayName"]):
        raise ValueError("Invalid edition metadata")
    prefix = entry["speech"]["quotePrefix"]
    if not nonblank(prefix) or re.search(r"[\x1c-\x1f]", prefix):
        raise ValueError("Missing quote prefix")
    name = "chapters-en.json" if locale == "en-US" else f"chapters-{locale}.json"
    raw = read(CONTENT + name)
    if sha256(raw).hexdigest() != require_hash(entry["sha256"], "chapter file"):
        raise ValueError("Bundled chapter SHA-256 differs from manifest")
    chapters = parse_json_bytes(raw)["chapters"]
    if not isinstance(chapters, list) or len(chapters) != 81 or any(type(c["number"]) is not int for c in chapters) \
            or {c["number"] for c in chapters} != set(range(1, 82)):
        raise ValueError("Expected all 81 canonical chapter IDs without duplicates")
    scripts = {}
    for chapter in chapters:
        sections = chapter["interpretation"]
        if not nonblank(chapter["title"]) or not isinstance(sections, list) or not sections \
                or not string_list(chapter["vernacular"]) \
                or not optional_rows(chapter, "notes", ("ref", "text")) \
                or not optional_rows(chapter, "pairs", ("original", "vernacular")):
            raise ValueError("Missing or malformed chapter fields")
        reflection = []
        for section in sections:
            quote = section.get("quote")
            if type(section["index"]) is not int or not string_list(section["paragraphs"]) \
                    or not nonblank(section["heading"]) or not any(nonblank(p) for p in section["paragraphs"]) \
                    or (quote is not None and (not isinstance(quote, str) or re.search(r"[\x1c-\x1f]", quote))):
                raise ValueError("Invalid Reflection section")
            reflection.append(section["heading"])
            if quote and quote.strip():
                reflection.append(prefix + quote.strip())
            reflection.extend(section["paragraphs"])
        for mode, lines in (("original", chapter["original"]), ("interpretation", reflection)):
            scripts[f"{chapter['number']}.{mode}"] = speech_hash(lines)
    return scripts


def check_catalog(catalog, locale, version, scripts):
    if catalog.get("publicationStatus") != "approved-for-release":
        raise ValueError("Catalog publication status is not approved-for-release")
    manifest = catalog["manifest"]
    if not v1(manifest) or (manifest["locale"], manifest["contentVersion"]) != (locale, version) \
            or not all(nonblank(manifest.get(key)) for key in ("voiceID", "voiceName")):
        raise ValueError("Catalog identity does not match the bundled edition")
    assets = manifest["assets"]
    if len(assets) != len(IDENTITIES) or {reading_identity(a) for a in assets} != IDENTITIES:
        raise ValueError("Catalog must cover exactly 162 readings")
    for a in assets:
        if type(a["duration"]) not in (int, float) or a["duration"] <= 0:
            raise ValueError("Invalid reading duration")
        if a["scriptSHA256"] != scripts[reading_identity(a)]:
            raise ValueError(f"Catalog speech script differs from the bundled chapter: {reading_identity(a)}")
    return manifest


def evidence_file(root, locale, filename):
    path = (root / locale / f"{filename}.json").resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size > MAX_JSON_BYTES:
        raise ValueError(f"Missing, unsafe or oversized {filename} receipt")
    return path.read_bytes()


def check_receipts(root, manifest, *, editorial_book_sha, source_approval=None):
    locale, version = manifest["locale"], manifest["contentVersion"]
    plan = parse_json_bytes(evidence_file(root, locale, "plan"))
    approval = evidence_file(root, locale, "approval")
    decision = parse_json_bytes(approval)
    if not v1(plan) or plan.get("requiresR2Readback") is not True or plan.get("networkWritesPerformed") is not False \
            or plan.get("approvalSHA256") != sha256(approval).hexdigest() or not v1(decision) \
            or (decision["locale"], decision["contentVersion"]) != (locale, version) \
            or decision.get("decision") != "approve-exact-narration-assets" \
            or decision.get("contentAccepted") is not True or decision.get("listeningAccepted") is not True \
            or any(decision[key] != manifest[key] for key in ("voiceID", "voiceName")) \
            or not all(nonblank(decision.get(key)) for key in ("sourceVoice", "sourceModel")) \
            or not isinstance(decision.get("readings"), dict) or set(decision["readings"]) != IDENTITIES:
        raise ValueError("Missing or mismatched edition approval")
    if require_hash(decision.get("editorialBookSHA256"), "accepted editorial book") != editorial_book_sha:
        raise ValueError("Bundled content differs from the accepted editorial book")
    if require_hash(decision.get("speechLayoutSHA256"), "accepted speech layout") != plan.get("speechLayoutSHA256"):
        raise ValueError("Delivery plan differs from the accepted speech layout")
    if source_approval is not None and any(decision.get(key) != value for key, value in source_approval.items()):
        raise ValueError("Delivery approval does not identify the accepted source and narrator runtime")
    for value in decision["readings"].values():
        require_hash(value, "approved reading")
    if identity(plan["catalogCandidate"]["manifest"]) != identity(manifest):
        raise ValueError("Bundled catalog is not the same manifest as the approved R2 plan")
    origin, expected = edition_objects(plan)
    transport = parse_json_bytes(evidence_file(root, locale, "transport"))
    etags = transport_etags(plan, transport, origin, expected)
    storage = parse_json_bytes(evidence_file(root, locale, "storage"))
    if not v1(storage) or storage.get("kind") != "narration-r2-storage-readback" \
            or storage.get("storageClassVerified") is not True or storage.get("networkWritesPerformed") is not False \
            or storage.get("planSHA256") != identity(plan) or storage.get("origin") != origin \
            or storage.get("transportReportSHA256") != identity(transport) \
            or storage.get("jurisdiction") not in JURISDICTIONS or storage.get("objectsVerified") != len(expected):
        raise ValueError("Missing, stale or mismatched authenticated storage receipt")
    bucket_path(storage["account"], storage["bucket"])
    rows = storage["objects"]
    keys = set()
    for row in rows:
        key = row["objectKey"]
        if key not in expected or key in keys or row["storageClass"] != "Standard" \
                or type(row["bytes"]) is not int or row["bytes"] != expected[key][0]["bytes"] \
                or row["sha256"] != expected[key][0]["sha256"] or row["etag"] != etags[key]:
            raise ValueError("R2 Standard object evidence does not match the exact catalog")
        keys.add(key)
    if keys != set(expected):
        raise ValueError("R2 Standard receipt does not cover all objects")
    return len(keys)


def check_remote_only_resources(read, names):
    """Check the product's final main bundle, not only Tuist resource globs."""
    for name in sorted(names):
        parts = name.split("/")
        if "\\" in name or any(part in ("", ".", "..") for part in parts):
            raise ValueError(f"Unsafe production bundle resource path: {name}")
        filename = parts[-1]
        lower = filename.lower()
        if re.fullmatch(r"narration-qa-.*\.json", lower):
            raise ValueError("Private listening QA resource found in the production bundle")
        if lower.startswith("narration-catalog-") and lower.endswith(".json") and (
                len(parts) != 1 or not filename.startswith("narration-catalog-") or not filename.endswith(".json")):
            raise ValueError(f"Narration catalog outside its canonical app-root location: {name}")
        if lower in {"cues.json", "timeline.json"}:
            raise ValueError(f"Bundled narration cue payload is not allowed: {name}")
        suffix = Path(lower).suffix
        if suffix in AUDIO_SUFFIXES:
            raise ValueError(f"Bundled narration audio payload is not allowed: {name}")
        if suffix in VIDEO_SUFFIXES and name != LAUNCH_VIDEO:
            raise ValueError(f"Unexpected bundled video resource: {name}")
        if lower in {"lexicon.txt", "tokens.txt"} or any(
                Path(part.lower()).suffix in MODEL_SUFFIXES for part in parts):
            raise ValueError(f"Bundled model payload is not allowed: {name}")
        if suffix in PACKED_SUFFIXES:
            raise ValueError(f"Bundled packed download is not allowed: {name}")
    # Keep the existing launch video, but don't let its filename act as
    # an exception for an unrelated media payload.
    if LAUNCH_VIDEO in names and sha256(read(LAUNCH_VIDEO)).hexdigest() != LAUNCH_VIDEO_SHA256:
        raise ValueError("The launch animation differs from the shipped resource")


def check_first_party_privacy(read, names):
    """Verify the app's known API reason declarations, not its store privacy answers."""
    for path, reasons in REQUIRED_REASON_MANIFESTS.items():
        if path not in names:
            raise ValueError(f"Missing first-party privacy manifest: {path}")
        try:
            entries = plistlib.loads(read(path))["NSPrivacyAccessedAPITypes"]
            expected = {f"NSPrivacyAccessedAPICategory{category}": [code] for category, code in reasons.items()}
            if not isinstance(entries, list) or len(entries) != len(expected):
                raise ValueError("unexpected number of API reason declarations")
            found = {}
            for entry in entries:
                category = entry["NSPrivacyAccessedAPIType"]
                if category in found:
                    raise ValueError("duplicate API reason category")
                found[category] = entry["NSPrivacyAccessedAPITypeReasons"]
            if found != expected:
                raise ValueError("API reason declarations differ from the expected bundle contract")
        except (plistlib.InvalidFileException, ExpatError, ValueError, TypeError, KeyError, IndexError) as exc:
            raise ValueError(f"Invalid first-party privacy manifest: {path}: {exc}") from exc
    return len(REQUIRED_REASON_MANIFESTS)


def release_locales(scope):
    if scope not in RELEASE_SCOPES:
        raise ValueError(f"Unknown Chang Dao release scope: {scope}")
    return RELEASE_SCOPES[scope]


def check_release(artifact, evidence_dir, *, scope="all-regions"):
    locales = release_locales(scope)
    editions = locales | {"en-US"}
    with bundle(Path(artifact)) as (read, names):
        if plistlib.loads(read("Info.plist")).get("CFBundleIdentifier") != APP_ID:
            raise ValueError("Expected the production Chang Dao app bundle")
        check_remote_only_resources(read, names)
        manifest_count = check_first_party_privacy(read, names)
        manifest = parse_json_bytes(read(CONTENT + "content-manifest.json"))
        version = manifest["contentVersion"]
        if not v1(manifest) or manifest["defaultLocale"] != "en-US" or not isinstance(version, str) \
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", version):
            raise ValueError("Invalid content release manifest")
        entries = {edition["locale"]: edition for edition in manifest["editions"]}
        if set(entries) != editions or len(manifest["editions"]) != len(editions):
            raise ValueError(f"Missing bundled editions: {sorted(editions - set(entries))}; "
                             f"unexpected or duplicate entries: {sorted(set(entries) - editions)}")
        expected_chapters = {CONTENT + "chapters-en.json"} | {CONTENT + f"chapters-{loc}.json" for loc in locales}
        found_chapters = {name for name in names if re.fullmatch(r"chapters-.*\.json", name.split("/")[-1], re.I)}
        if found_chapters - expected_chapters:
            raise ValueError(f"Found unexpected chapter resources: {sorted(found_chapters - expected_chapters)}")
        expected = {f"narration-catalog-{locale}.json" for locale in locales}
        found = {name for name in names if name.startswith("narration-catalog-") and name.endswith(".json")}
        if found != expected:
            raise ValueError(f"Missing or unexpected catalogs: missing catalogs {sorted(expected - found)}; "
                             f"unexpected catalogs {sorted(found - expected)}")
        if identity(entries["en-US"]) != ENGLISH_ENTRY_SHA256 \
                or sha256(read(CONTENT + "chapters-en.json")).hexdigest() != ENGLISH_BOOK_SHA256:
            raise ValueError("Artifact changed the shipped English chapter bytes or edition metadata")
        if sha256(read("melo-en-fp32-v1.json")).hexdigest() != ENGLISH_MODEL_SHA256:
            raise ValueError("Artifact changed the shipped English model delivery contract")
        if evidence_dir is None or not Path(evidence_dir).is_dir():
            raise ValueError("An explicit trusted release evidence directory is required")
        evidence_dir = Path(evidence_dir).resolve(strict=True)
        total = 0
        for locale in sorted(entries):
            try:
                filename = "chapters-en.json" if locale == "en-US" else f"chapters-{locale}.json"
                chapter_bytes = read(CONTENT + filename)
                scripts = edition_scripts(lambda _: chapter_bytes, entries[locale])
                if locale != "en-US":
                    catalog = parse_json_bytes(read(f"narration-catalog-{locale}.json"))
                    total += check_receipts(evidence_dir, check_catalog(catalog, locale, version, scripts),
                                            editorial_book_sha=identity(parse_json_bytes(chapter_bytes)))
            except (KeyError, TypeError, AttributeError, ValueError, OSError) as exc:
                raise ValueError(f"{locale}: {exc}") from exc
        return {"bundleID": APP_ID, "contentVersion": version, "releaseScope": scope, "locales": sorted(editions),
                "recordedReadings": len(locales) * len(IDENTITIES), "r2StandardObjects": total,
                "firstPartyRequiredReasonManifests": manifest_count,
                "scope": "bundled resources and supplied receipts only; not live or device verification"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--evidence-dir", type=Path)
    parser.add_argument("--scope", choices=tuple(RELEASE_SCOPES), default="all-regions")
    args = parser.parse_args()
    try:
        print(json.dumps(check_release(args.artifact, args.evidence_dir, scope=args.scope)))
    except (ValueError, OSError, BadZipFile, KeyError, TypeError, AttributeError) as exc:
        parser.exit(1, f"Chang Dao release blocked: {exc}\n")


if __name__ == "__main__":
    main()
