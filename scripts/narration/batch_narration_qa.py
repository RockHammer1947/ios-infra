"""Offline, restartable technical QA for the exact 972 narration readings."""

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

from narration_r2_preflight import LOCALES, MODES, checked_package, reading_identity
from package_reading import aligned_cues, canonical_text, verify_source
from production_preflight import (
    PinnedJSONReader, identity, inventory, load_json, pin, require_hash, within,
)
from segmented_audio_audit import write_json


EXPECTED = {(locale, chapter, mode) for locale in LOCALES for chapter in range(1, 82) for mode in MODES}
PACKAGER = Path(__file__).with_name("package_reading.py")
EVIDENCE_ERROR = (KeyError, TypeError, AttributeError, ValueError, OSError, EOFError, wave.Error)


def key(row):
    reading_identity(row)
    if row["locale"] not in LOCALES:
        raise ValueError("Unexpected locale; English does not use this delivery path")
    return row["locale"], row["chapter"], row["mode"]


def index_source(source):
    if source.get("kind") != "narration-production-source-inventory" \
            or set(source["editions"]) != LOCALES:
        raise ValueError("Exact current six-locale production inventory required")
    indexed = {}
    for locale, edition in source["editions"].items():
        for row in edition["items"]:
            k = key(row)
            if k[0] != locale or k in indexed:
                raise ValueError("Duplicate or misfiled inventory reading")
            indexed[k] = row
    if set(indexed) != EXPECTED:
        raise ValueError("Current inventory must include 972 distinct readings")
    return indexed


def index_attempts(request, source, selected_locales=LOCALES):
    if type(request.get("schemaVersion")) is not int or request["schemaVersion"] != 1 \
            or request.get("kind") != "narration-technical-qa-input":
        raise ValueError("Expected a technical QA input, not a production approval")
    editions = {locale: require_hash(edition["editionSHA256"], "source edition")
                for locale, edition in source["editions"].items() if locale in selected_locales}
    if request["sourceEditions"] != editions:
        raise ValueError("Technical QA input refers to different source editions")
    rows = request["readings"]
    if not isinstance(rows, list) or len(rows) > len(selected_locales) * 81 * len(MODES):
        raise ValueError("Expected at most one explicit candidate per reading")
    indexed = {}
    for row in rows:
        k = key(row)
        if k[0] not in selected_locales:
            raise ValueError("Candidate is outside the requested QA scope")
        fields = set(row) - {"locale", "chapter", "mode"}
        if k in indexed or fields not in ({"package"}, {"audio", "metadata", "transcript"}):
            raise ValueError("Duplicate reading or mixed/incomplete evidence")
        if any(not isinstance(row[field], str) or not Path(row[field]).is_absolute() for field in fields):
            raise ValueError("All candidate paths must be explicit and absolute")
        indexed[k] = row
    return indexed


def source_evidence(row, item, storage):
    reader = PinnedJSONReader()
    script = item["script"]
    _, script_doc = reader.read(script["path"], [storage], expected=script)
    if key(script_doc) != key(item) or script_doc["scriptSHA256"] != item["scriptSHA256"] \
            or script_doc["sourceSHA256"] != item["sourceSHA256"] or script_doc["lines"] != item["lines"]:
        raise ValueError("Swift script is stale or has a different reading identity")
    package = None
    if "package" in row:
        package = within(row["package"], [storage], "diagnostic package")
        audit = load_json(within(package / "package-audit.json", [storage], "package audit"))
        if audit["appScriptFileSHA256"] != script["sha256"]:
            raise ValueError("Package used a different Swift script revision")
        paths = {role: audit[field] for role, field in (("audio", "sourceAudio"),
                 ("metadata", "sourceMetadata"), ("transcript", "sourceTranscript"))}
    else:
        paths = {role: row[role] for role in ("audio", "metadata", "transcript")}
    paths = {role: within(path, [storage], role) for role, path in paths.items()}
    if paths["audio"].suffix.lower() != ".wav":
        raise ValueError("Raw narration must be a retained WAV")
    timed_pin, timed = reader.read(paths["transcript"], [storage])
    sidecar_pin, sidecar = reader.read(paths["metadata"], [storage])
    audio_signature = reader.signature(paths["audio"].stat())
    metadata, _ = verify_source(paths["audio"], paths["metadata"], timed)
    if sidecar != metadata or sidecar_pin["sha256"] != timed["sourceMetadataSHA256"] \
            or metadata["locale"] != row["locale"] or not isinstance(metadata.get("model"), str) \
            or not metadata["model"].strip():
        raise ValueError("Source model, locale or metadata changed")
    if canonical_text([segment["text"] for segment in metadata["segments"]]) != canonical_text(script_doc["lines"]):
        raise ValueError("Audited WAV belongs to an older spoken script")
    with wave.open(str(paths["audio"]), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getcomptype()) != (1, 2, "NONE"):
            raise ValueError("Raw narration must be mono PCM16")
        count = 0
        while block := wav.readframes(65_536):
            count += len(block)
        if count != wav.getnframes() * 2:
            raise ValueError("Raw narration WAV is truncated")
    reader.verify_unchanged()
    if audio_signature != reader.signature(paths["audio"].stat()):
        raise ValueError("Source WAV changed during technical QA")
    pins = {"wav": timed["sourceAudioSHA256"], "metadata": sidecar_pin["sha256"],
            "transcript": timed_pin["sha256"], "script": script["sha256"]}
    return package, paths, metadata, timed, script_doc, pins


def verify_package(package, storage, item, pins):
    checked = checked_package(package, storage)
    if key({**checked["reading"], "locale": checked["locale"]}) != key(item) \
            or checked["reading"]["scriptSHA256"] != item["scriptSHA256"]:
        raise ValueError("Verified package is from a different reading")
    audit_pin = pin(within(package / "package-audit.json", [storage], "package audit"), storage)
    audit = load_json(audit_pin["path"])
    if audit_pin != pin(audit_pin["path"], storage) or audit_pin["sha256"] != checked["packageAuditSHA256"] \
            or any(audit[field] != pins[role] for role, field in (
                ("wav", "sourceSHA256"), ("metadata", "sourceMetadataSHA256"),
                ("transcript", "sourceTranscriptSHA256"), ("script", "appScriptFileSHA256"))):
        raise ValueError("Package does not bind the exact verified attempt")
    return {"path": str(package), "auditSHA256": checked["packageAuditSHA256"],
            "audioBytes": checked["reading"]["audio"]["bytes"],
            "cueBytes": checked["reading"]["timeline"]["bytes"]}


def alignment_follow_up(metadata, timed, *, localized_observations=None):
    """Locate model mismatches for listening; do not assert they are misreads."""
    by_chunk = {}
    for segment in timed["segments"]:
        by_chunk.setdefault(segment["narrationChunk"], []).append(segment)
    result = []
    for chunk in timed["chunks"]:
        index, start, duration = chunk["index"], chunk["timeOffset"], chunk["duration"]
        expected = chunk["expected"]
        segments = by_chunk[index]
        notes = []
        try:
            aligned_cues({"locale": metadata["locale"], "duration": metadata["duration"],
                          "segments": [{"text": expected, "start": start, "end": start + duration}]},
                         {"segments": segments}, alignment_observations=notes)
        except EVIDENCE_ERROR as exc:
            heard = " ".join(w["word"].strip() for segment in segments for w in segment["words"]
                             if isinstance(w, dict) and isinstance(w.get("word"), str))
            result.append({"sourceChunk": index, "start": start, "end": start + duration,
                           "expected": expected, "recognized": heard, "reason": str(exc)})
        else:
            if localized_observations is not None:
                localized_observations.extend({**note, "sourceChunk": index, "timingAccepted": False} for note in notes)
    return result


def encode_package(parent, mount, storage, item, paths, pins):
    locale, chapter, mode = key(item)
    parent = within(parent / locale / f"ch{chapter:02d}-{mode}", [storage], "diagnostic output")
    target = within(parent / identity(pins), [storage], "immutable diagnostic attempt")
    if target.exists():
        return verify_package(target, storage, item, pins), "reused"
    parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".encoding-", dir=parent) as temporary:
        candidate = Path(temporary) / "package"
        process = subprocess.run([sys.executable, str(PACKAGER), "--mount", str(mount),
                                  "--audio", str(paths["audio"]), "--metadata", str(paths["metadata"]),
                                  "--asr", str(paths["transcript"]), "--script", item["script"]["path"],
                                  "--output", str(candidate), "--chapter", str(chapter), "--mode", mode],
                                 capture_output=True, text=True, timeout=900)
        if process.returncode:
            last = process.stderr.strip().splitlines()
            raise ValueError(f"Diagnostic encoding failed: {last[-1] if last else process.returncode}")
        result = verify_package(candidate, storage, item, pins)
        try:
            target.mkdir()
        except FileExistsError:
            return verify_package(target, storage, item, pins), "reused"
        try:
            candidate.rename(target)
        except BaseException:
            target.rmdir()
            raise
    return {**result, "path": str(target)}, "created"


def run_batch(source, request, mount, storage, encode_root=None, *, locale=None):
    if locale is not None and locale not in LOCALES:
        raise ValueError("Unexpected QA scope locale")
    selected_locales = LOCALES if locale is None else {locale}
    current = {k: row for k, row in index_source(source).items() if k[0] in selected_locales}
    attempts = index_attempts(request, source, selected_locales)
    readings = []
    for reading in sorted(current):
        locale, chapter, mode = reading
        item = current[reading]
        entry = {"locale": locale, "chapter": chapter, "mode": mode, "scriptSHA256": item["scriptSHA256"]}
        row = attempts.get(reading)
        if row is None:
            readings.append({**entry, "state": "missing-input"})
            continue
        try:
            package, paths, metadata, timed, script, pins = source_evidence(row, item, storage)
        except EVIDENCE_ERROR as exc:
            readings.append({**entry, "state": "invalid-evidence", "reason": str(exc)})
            continue
        entry.update(source=pins, voice=metadata["voice"], model=metadata["model"])
        observations = []
        try:
            aligned_cues(metadata, timed, script, alignment_observations=observations)
        except EVIDENCE_ERROR as exc:
            suspect = alignment_follow_up(metadata, timed, localized_observations=observations)
            review_entry = {**entry, "state": "alignment-review", "reason": str(exc), "suspectChunks": suspect}
            if observations:
                review_entry["localizedNotationObservations"] = observations
            readings.append(review_entry)
            continue
        if observations:
            entry["alignmentObservations"] = observations
        try:
            if package is not None:
                entry["package"] = verify_package(package, storage, item, pins)
                entry["packageAction"] = "verified-existing"
            elif encode_root is not None:
                entry["package"], entry["packageAction"] = encode_package(encode_root, mount, storage, item, paths, pins)
        except (*EVIDENCE_ERROR, subprocess.SubprocessError) as exc:
            readings.append({**entry, "state": "invalid-package", "reason": str(exc)})
            continue
        readings.append({**entry, "state": "technical-package-pass" if "package" in entry else "alignment-pass"})
    return {"schemaVersion": 1, "kind": "narration-technical-qa-report", "sourceEditions": request["sourceEditions"],
            "counts": dict(Counter(entry["state"] for entry in readings)), "readings": readings,
            "perceptualAcceptanceEstablished": False, "timelineApproved": False,
            "networkWritesPerformed": False, "readyForApp": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("book", "core-map", "storage-root", "mount", "request", "output"):
        parser.add_argument("--" + field, type=Path, required=True)
    parser.add_argument("--encode-root", type=Path, help="Explicit optional NAS directory for diagnostic AAC/cue packages")
    parser.add_argument("--locale", choices=sorted(LOCALES), help="Audit just one edition, including missing readings")
    args = parser.parse_args()
    try:
        mount = args.mount.resolve(strict=True)
        if not mount.is_mount():
            raise ValueError("Mounted NAS required")
        storage = within(args.storage_root, [mount], "narration storage")
        output = within(args.output, [storage], "QA report")
        if output.exists():
            raise ValueError("Choose a new QA report filename")
        encode_root = None if args.encode_root is None else within(args.encode_root, [storage], "encoding root")
        source = inventory(args.book, args.core_map, storage)
        report = run_batch(source, load_json(within(args.request, [storage], "QA input")), mount, storage, encode_root,
                           locale=args.locale)
        write_json(output, report)
        print(json.dumps({k: report[k] for k in ("counts", "timelineApproved", "readyForApp")}))
    except EVIDENCE_ERROR as exc:
        parser.exit(1, f"Narration QA input rejected: {exc}\n")


if __name__ == "__main__":
    main()
