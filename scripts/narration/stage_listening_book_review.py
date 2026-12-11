"""Use the current whole book and the existing sparse private audio, without networking."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

from batch_narration_qa import index_source, key
from deliver_listening_qa import ORIGIN
from package_reading import file_sha256
from production_preflight import EDITIONS, PinnedJSONReader, inventory, load_json, within
from segmented_audio_audit import write_json


def check_reading(preview, reference, script):
    timeline = reference["timeline"]
    file = within(preview / timeline["path"], [preview], "private cue file")
    if file.stat().st_size != timeline["bytes"] or file_sha256(file) != timeline["sha256"]:
        raise ValueError("Private cue bytes changed")
    cues = load_json(file)
    if cues["scriptSHA256"] != reference["scriptSHA256"] or script["scriptSHA256"] != reference["scriptSHA256"] \
            or [segment["text"] for segment in cues["segments"]] != script["segments"]:
        raise ValueError("Private cue layout differs from the current Swift reading")


def check_catalog(envelope, locale, assets):
    manifest = envelope["manifest"]
    if envelope["publicationStatus"] != "private-listening-qa-only" or manifest["locale"] != locale \
            or not re.fullmatch(re.escape(ORIGIN) + r"/qa/[0-9a-f]{64}", manifest["baseURL"]) \
            or manifest["assets"] != assets:
        raise ValueError(f"{locale}: catalog is not the exact verified private preview")


def stage(source, source_pin, storage, preview, original_stage, output):
    plan = load_json(preview / "preview-plan.json")
    receipt = load_json(preview / "cloudflare-receipt.json")
    expected = {(row["path"], row["sha256"], row["bytes"]) for row in plan["assets"]}
    referenced = {(row[field]["path"], row[field]["sha256"], row[field]["bytes"])
                  for row in plan["readings"] for field in ("audio", "timeline")}
    reported = {(row["path"], row["sha256"], row["bytes"]) for row in receipt["objects"]
                if row["rangeReadback"] == 206 and row["unauthorized"] == 404}
    if plan["kind"] != "private-listening-qa-only" or plan["readyForAppStore"] is not False \
            or receipt["kind"] != "private-listening-qa-transport" or receipt["bucket"] != "changdao-narration-qa" \
            or receipt["readyForAppStore"] is not False or len(expected) != 2 * len(plan["readings"]) \
            or len(expected) != len(receipt["objects"]) or expected != reported or expected != referenced \
            or plan["prefixes"] != {locale: EDITIONS[locale]["prefix"] for locale in EDITIONS}:
        raise ValueError("A complete private readback receipt is required")

    reader = PinnedJSONReader()
    indexed, groups, seen = index_source(source), defaultdict(list), set()
    for ref in plan["readings"]:
        identity = key(ref)
        if identity in seen:
            raise ValueError("Duplicate private reading")
        seen.add(identity)
        pin = indexed[identity]["script"]
        _, script = reader.read(pin["path"], [storage], expected=pin)
        check_reading(preview, ref, script)
        groups[identity[0]].append({field: ref[field] for field in (
            "chapter", "mode", "duration", "scriptSHA256", "audio", "timeline")})
    if set(groups) != set(EDITIONS):
        raise ValueError("All six private catalogs are required")

    manifests, books = {}, {}
    for locale in EDITIONS:
        name = f"narration-qa-{locale}.json"
        blob = within(original_stage / "app" / name, [original_stage], "existing catalog").read_bytes()
        check_catalog(json.loads(blob), locale, groups[locale])
        manifests[name] = blob
        chapters = []
        for number in range(1, 82):
            pin = indexed[(locale, number, "original")]["manuscript"]
            _, chapter = reader.read(pin["path"], [storage], expected=pin)
            if chapter["number"] != number:
                raise ValueError(f"{locale}: chapter number mismatch")
            chapters.append(chapter)
        books[locale] = {"chapters": chapters}
    reader.verify_unchanged()
    output.mkdir(mode=0o700)
    (output / "app").mkdir()
    (output / "content").mkdir()
    for name, blob in manifests.items():
        path = output / "app" / name
        with path.open("xb") as stream:
            stream.write(blob)
        path.chmod(0o600)
    for locale, book in books.items():
        write_json(output / "content" / f"chapters-{locale}.json", book)
    write_json(output / "content/content-manifest.json", {"editions": [
        {"locale": locale, "speech": {"quotePrefix": plan["prefixes"][locale]}} for locale in EDITIONS]})
    write_json(output / "app/narration-qa-book-review.json", {"schemaVersion": 1,
        "kind": "private-book-review", "coreMapSHA256": source_pin, "chapterCount": 81,
        "readings": len(seen), "readyForAppStore": False})
    return {"editions": len(books), "chapters": sum(len(book["chapters"]) for book in books.values()),
            "unchangedPrivateReadings": len(seen), "newNetworkWrites": False, "readyForAppStore": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("book", "core-map", "storage", "preview", "prior-stage", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    mount = Path("/Volumes/local")
    if not mount.is_mount():
        raise ValueError("Mounted NAS required")
    local = Path(__file__).resolve().parents[2] / ".local"
    storage = within(args.storage, [mount], "narration project")
    preview = within(args.preview, [storage], "retained private preview")
    old = within(args.prior_stage, [local], "prior private stage")
    out = within(args.output, [local], "new private stage")
    core = within(args.core_map, [storage], "current core map")
    digest = file_sha256(core)
    if load_json(core.with_name("confirmed-batch.json"))["coreMapSHA256"] != digest:
        raise ValueError("Expected the confirmed editorial map")
    source = inventory(args.book, core, storage)
    if file_sha256(core) != digest:
        raise ValueError("Editorial map changed")
    print(json.dumps(stage(source, digest, storage, preview, old, out)))


if __name__ == "__main__":
    main()
