#!/usr/bin/env python3
"""Project a Qwen first pass from retained queue timings and exact app scripts.

This tool reads files and writes one new diagnostic report on NAS. It never
starts a renderer, opens a writable queue connection, or accepts any reading.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import closing
import hashlib
import math
import os
from pathlib import Path
import re
import sqlite3
import statistics
import time
import wave

from audit_audio import words
from production_executor import verify_model_closure, write_new
from production_preflight import PinnedJSONReader, inventory, load_json, parse_json_bytes, pin, version_one, within
from segmented_audio_audit import chunk_ranges
from validate_editorial_pilots import canonical


PILOT = "changdao-narration-qwen-24gib-v2"
AUXILIARY = "changdao-narration-qwen-short-24gib-v3"
AUDIT = "changdao-narration-segment-audit-24gib-v5"
MODEL = "Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit"
ASR_TITLE = "Chang Dao complete pilot segmented ASR v5 · "
SAMPLE_RATE = 24000
SCENARIOS = ("low", "mid", "high")


def queue_snapshot(path):
    """Use a short read of a quiescent rollback-mode database, not a worker."""
    path = Path(path).resolve(strict=True)

    def signature():
        if any(path.with_name(path.name + suffix).exists() for suffix in ("-wal", "-journal")):
            raise ValueError("a stable queue without a transaction sidecar is required")
        stat = path.stat()
        return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns

    before = signature()
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.row_factory = sqlite3.Row
        if db.execute("SELECT 1 FROM jobs WHERE status IN ('queued','running') LIMIT 1").fetchone():
            raise ValueError("a stable queue with no queued or running jobs is required")
        rows = db.execute("""
            SELECT j.id, j.attempt_id, j.title, j.spec, j.output, j.output_sha, a.elapsed,
                   json_extract(j.spec, '$.provider') AS provider
            FROM jobs j JOIN attempts a ON a.id=j.attempt_id AND a.job_id=j.id
            WHERE j.status='completed' AND a.status='completed' AND (
                (json_extract(j.spec, '$.provider') IN (?, ?)
                 AND json_extract(j.spec, '$.payload.purpose')='editorial-pilot-not-for-publication')
                OR (json_extract(j.spec, '$.provider')=? AND substr(j.title,1,?)=?))
            ORDER BY j.id
        """, (PILOT, AUXILIARY, AUDIT, len(ASR_TITLE), ASR_TITLE)).fetchall()
    if signature() != before:
        raise ValueError("queue changed while sampling; rerun against a stable queue")
    return [dict(row) for row in rows]


def queue_artifact(row, root, leaf):
    if not re.fullmatch(r"[0-9a-f]{12}", row["id"]) or not re.fullmatch(r"[0-9a-f]{32}", row["attempt_id"]):
        raise ValueError("invalid queue attempt identity")
    expected = Path(root) / "queue-runs" / row["id"] / row["attempt_id"] / "artifacts" / leaf
    if Path(row["output"]).resolve(strict=True) != expected:
        raise ValueError("artifact is not at its exact queue attempt path")
    artifact = pin(expected, root)
    if artifact["sha256"] != row["output_sha"]:
        raise ValueError("queue artifact hash changed")
    elapsed = row["elapsed"]
    if type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed <= 0:
        raise ValueError("positive measured queue attempt duration required")
    return artifact


def pilot_sample(row, root, current):
    artifact = queue_artifact(row, root, "audio.wav")
    payload = parse_json_bytes(row["spec"].encode())["payload"]
    locale, chapter, mode = (payload[key] for key in ("locale", "chapter", "mode"))
    item = current[(locale, chapter, mode)]
    text = payload["text"]
    text_hash = hashlib.sha256(text.encode()).hexdigest()
    audio = Path(artifact["path"])
    metadata = load_json(within(audio.with_suffix(".narration.json"), [root], "pilot metadata"))
    version_one(metadata.get("schemaVersion"), "pilot metadata")
    if (metadata.get("textSHA256"), metadata.get("locale"), metadata.get("voice"), metadata.get("model")) != \
            (text_hash, locale, payload["voice"], MODEL):
        raise ValueError("pilot metadata does not match the submitted text, locale, voice and model")
    with wave.open(str(audio), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getcomptype()) != (1, 2, SAMPLE_RATE, "NONE") \
                or metadata.get("sampleRate") != SAMPLE_RATE:
            raise ValueError("expected the retained mono 24 kHz PCM16 pilot")
        frames = wav.getnframes()
        if not 0 < frames <= 6 * 3600 * SAMPLE_RATE:
            raise ValueError("pilot WAV length is outside the production bound")
        chunks = chunk_ranges(metadata, frames, SAMPLE_RATE)
        wav.setpos(frames - 1)
        if len(wav.readframes(1)) != 2:
            raise ValueError("pilot WAV is truncated")
    if canonical([entry["text"] for entry in chunks]) != canonical([text]):
        raise ValueError("pilot chunks do not cover the submitted text")
    count = len(words(text))
    if not count:
        raise ValueError("pilot text is empty")
    return {"jobID": row["id"], "attemptID": row["attempt_id"], "locale": locale, "chapter": chapter,
            "mode": mode, "voice": payload["voice"], "words": count, "audioSHA256": artifact["sha256"],
            "audioSeconds": frames / SAMPLE_RATE, "wallSeconds": row["elapsed"],
            "matchesCurrentScript": text_hash == item["textSHA256"] and
                                    payload.get("scriptSHA256") == item["scriptSHA256"]}


def audit_sample(row, root, verified_audio):
    artifact = queue_artifact(row, root, "audit.json")
    report = load_json(artifact["path"])
    version_one(report.get("schemaVersion"), "ASR timing report")
    if report.get("assessment") != "independent-chunk-ASR-and-acoustic-diagnostics" \
            or report.get("offline") is not True or report.get("expectedTextProvidedToASR") is not False:
        raise ValueError("local blind ASR timing required")
    locale = row["title"].removeprefix(ASR_TITLE)
    total, seen = 0, set()
    for sample in report["samples"]:
        path = sample["audio"]
        actual = verified_audio.get(path)
        if path in seen or not actual or not (sample["locale"] == actual["locale"] == locale) \
                or sample["audioSHA256"] != actual["audioSHA256"] \
                or abs(sample["duration"] - actual["audioSeconds"]) > 1 / SAMPLE_RATE:
            raise ValueError("ASR sample does not match unique verified audio")
        total += actual["audioSeconds"]
        seen.add(path)
    if not seen:
        raise ValueError("ASR batch has no verified audio")
    return {"jobID": row["id"], "attemptID": row["attempt_id"], "locale": locale,
            "reportSHA256": artifact["sha256"], "audioSeconds": total, "wallSeconds": row["elapsed"],
            "readings": len(seen)}


def project_group(word_count, samples):
    if word_count <= 0 or len(samples) < 2:
        raise ValueError("need two or more comparable pilots for each region and reading mode")

    def project(field):
        rates = [entry[field] / entry["words"] for entry in samples]
        return {scenario: word_count * estimate for scenario, estimate in
                zip(SCENARIOS, (min(rates), statistics.median(rates), max(rates)))}

    return {"audioSeconds": project("audioSeconds"), "ttsWallSeconds": project("wallSeconds")}


def make_report(source, root, rows, scans):
    current = {(item["locale"], item["chapter"], item["mode"]): item
               for edition in source["editions"].values() for item in edition["items"]}
    samples, audio, audits = [], {}, []
    for row in rows:
        if row["provider"] != AUDIT:
            sample = pilot_sample(row, root, current)
            audio[row["output"]] = sample
            if row["provider"] == PILOT:
                samples.append(sample)
    for row in rows:
        if row["provider"] == AUDIT:
            audits.append(audit_sample(row, root, audio))
    groups = defaultdict(list)
    for item in current.values():
        groups[item["locale"], item["mode"]].append(item)
    rates = {a["locale"]: a["wallSeconds"] / a["audioSeconds"] for a in audits}
    if len(rates) != len(audits) or set(rates) != set(source["editions"]):
        raise ValueError("one comparable blind ASR batch per region is required")
    estimates = []
    for (locale, mode), items in groups.items():
        observed = [s for s in samples if (s["locale"], s["mode"]) == (locale, mode)]
        if len({s["chapter"] for s in observed}) != len(observed):
            raise ValueError("duplicate benchmark chapter in region/mode group")
        word_count = sum(len(words("\n".join(item["lines"]))) for item in items)
        group = project_group(word_count, observed)
        estimates.append({"locale": locale, "mode": mode, "readings": len(items), "words": word_count,
                          **group, "asrWallSeconds": {k: v * rates[locale] for k, v in group["audioSeconds"].items()}})
    totals = {key: {scenario: sum(group[key][scenario] for group in estimates) for scenario in SCENARIOS}
              for key in ("audioSeconds", "ttsWallSeconds", "asrWallSeconds")}
    totals["twoGuardReadPassesSeconds"] = len(current) * sum(
        scan["sourceInventorySeconds"] + scan["modelClosureSeconds"] for scan in scans)
    totals["firstPassWallSeconds"] = {k: totals["ttsWallSeconds"][k] + totals["asrWallSeconds"][k] +
                                         totals["twoGuardReadPassesSeconds"] for k in SCENARIOS}
    totals["pcmBytes"] = {k: round(v * SAMPLE_RATE * 2) for k, v in totals["audioSeconds"].items()}
    totals["nominal48kAACBytes"] = {k: round(v * 6000) for k, v in totals["audioSeconds"].items()}
    return {"schemaVersion": 1, "kind": "narration-capacity-estimate-not-approval",
            "coreMapSHA256": source["coreMap"]["sha256"], "sourceBookSHA256": source["chineseBook"]["sha256"],
            "readings": len(current), "words": sum(g["words"] for g in estimates),
            "pilotSamples": samples, "auditSamples": audits, "readChecks": scans,
            "groups": estimates, "totals": totals, "inferenceExecuted": False, "readyForApp": False,
            "limitations": ["Qwen v2 pilots only for TTS rates; older text is a speed proxy, not approved reuse.",
                "Min/median/max rates per region and mode are scenarios, not prediction intervals.",
                "ASR assumes six-to-seven-reading batches; extra checks and retry time are excluded.",
                "Read-pass estimate only covers inventory and weight hashes; cache state was not controlled.",
                "Total excludes queue pauses, audio/cue packaging, acceptance, manual QA and upload time.",
                "AAC is nominal at 48 kb/s; container, cue files, and retry storage are not included."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("book", "core-map", "storage-root", "storage-mount", "queue-db", "qwen-config", "qwen-closure", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    root = args.storage_root.resolve(strict=True)
    if not os.path.ismount(args.storage_mount) or not root.is_relative_to(args.storage_mount.resolve()):
        raise ValueError("mounted NAS storage is required")
    target = within(args.output, [root], "capacity report")
    if target.exists():
        raise FileExistsError(target)
    rows = queue_snapshot(args.queue_db)
    reader = PinnedJSONReader()
    config_pin, cfg = reader.read(args.qwen_config, [args.qwen_config.parent])
    closure_pin, closure = reader.read(args.qwen_closure, [root])
    model = Path(cfg["model_path"]).resolve(strict=True)
    if model.name != MODEL or Path(cfg["production_root"]).resolve() != root \
            or Path(cfg["storage_mount"]).resolve() != args.storage_mount.resolve():
        raise ValueError("expected the existing Qwen deployment and NAS root")
    scans, first = [], None
    for _ in range(2):
        start = time.monotonic()
        source = inventory(args.book, args.core_map, root)
        inventoried = time.monotonic()
        verified = verify_model_closure(closure, cfg, [model])
        scans.append({"sourceInventorySeconds": inventoried - start,
                      "modelClosureSeconds": time.monotonic() - inventoried, **verified})
        if first is not None and first != source:
            raise ValueError("book or core inventory changed between read passes")
        first = source
    result = make_report(first, root, rows, scans)
    reader.verify_unchanged()
    result["qwenConfigSHA256"] = config_pin["sha256"]
    result["qwenClosureSHA256"] = closure_pin["sha256"]
    write_new(target, result)
    print(target)


if __name__ == "__main__":
    main()
