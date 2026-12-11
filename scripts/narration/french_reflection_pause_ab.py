"""Recheck selected French preview highlight leads on the same PCM clock."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import os
import subprocess

from batch_narration_qa import source_evidence
from package_reading import file_sha256
from production_preflight import inventory, load_json, within
from scan_private_qa_cue_pauses import MIN_QUIET, quiet_intervals
from segmented_audio_audit import write_json
from stage_onset_comparison import page
from stage_qa_pause_comparisons import isolated_candidate


READING = {"locale": "fr-FR", "chapter": 1, "mode": "interpretation"}
CHAPTER_EIGHT = {"locale": "fr-FR", "chapter": 8, "mode": "original"}
THRESHOLDS = (-54, -48, -42)


def build_candidate(original, findings, quiet, maximum=6):
    """Only propose a local A/B if all thresholds agree and the word fits."""
    revised = deepcopy(original)
    applied = []
    ordered = sorted(findings, key=lambda r: r["firstHighlightSeconds"] - r["quietEndsSeconds"])
    seen = set()
    for row in ordered:
        number = row["segment"]
        if number in seen:
            raise ValueError("Duplicate segment finding")
        seen.add(number)
        t = row["segmentSwitchSeconds"]
        end = row["quietEndsSeconds"]
        if not 1 <= number <= len(original["segments"]):
            raise ValueError("Invalid segment finding")
        first = original["segments"][number - 1]["words"][0]
        if end - row["firstHighlightSeconds"] < .18 or first["end"] - end < .12:
            continue
        ends = [[hi for lo, hi in quiet[db] if lo <= t < hi] for db in THRESHOLDS]
        if any(len(values) != 1 for values in ends):
            continue
        hits = [values[0] for values in ends]
        if abs(hits[1] - end) > .005 or max(hits) - min(hits) > .025:
            continue
        standalone, delta = isolated_candidate(original, row, hits[1])
        index = delta[0]["segment"]
        revised["segments"][index] = standalone["segments"][index]
        applied.append({**delta[0], "rawQuietEnds": dict(zip(map(str, THRESHOLDS), hits)),
                        "aacQuietEnd": end, "firstVisibleHighlightLeadSeconds": end - row["firstHighlightSeconds"]})
        if len(applied) == maximum:
            break
    if not applied:
        raise ValueError("No localized candidate with cross-threshold support")
    return revised, sorted(applied, key=lambda a: a["before"])


def detect(path, duration, db):
    proc = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(path),
                           "-map", "0:a:0", "-af", f"silencedetect=n={db}dB:d={MIN_QUIET}",
                           "-f", "null", "-"], capture_output=True, text=True, check=True)
    return quiet_intervals(proc.stderr, duration)


def recheck(root, stage, technical, core_map, book, scan_path, replay_path, verifier, output, reading=READING):
    if reading not in (READING, CHAPTER_EIGHT):
        raise ValueError("Unsupported French comparison")

    def selected(rows):
        (row,) = [row for row in rows if all(row.get(k) == v for k, v in reading.items())]
        return row

    plan_path = stage / "preview-plan.json"
    receipt_path = stage / "cloudflare-receipt.json"
    plan, receipt, scan, replay = map(load_json, (plan_path, receipt_path, scan_path, replay_path))
    if plan["readyForAppStore"] or receipt["readyForAppStore"] or scan["releaseApproved"] or replay["releaseApproved"] \
            or scan["planSHA256"] != file_sha256(plan_path) or scan["receiptSHA256"] != file_sha256(receipt_path) \
            or replay["scanSHA256"] != file_sha256(scan_path):
        raise ValueError("The native highlight replay and cloud receipts must bind the exact private plan")
    meta = selected(plan["readings"])
    scoped = inventory(book, core_map, root)["editions"]["fr-FR"]
    request = load_json(technical)
    if request["sourceEditions"] != {"fr-FR": scoped["editionSHA256"]}:
        raise ValueError("Use the current French scripting inventory")
    _, paths, raw, _, script, pins = source_evidence(selected(request["readings"]), selected(scoped["items"]), root)
    if any(pins[k] != meta["source"][k] for k in ("wav", "transcript", "metadata")):
        raise ValueError("The raw source must identify this exact QA recording")
    receipts = {r["path"]: r for r in receipt["objects"]}
    files = {}
    for role in ("audio", "timeline"):
        entry = meta[role]
        item = receipts[entry["path"]]
        path = within(stage / entry["path"], [stage], role)
        if (item["rangeReadback"], item["sha256"], item["bytes"]) != (206, entry["sha256"], entry["bytes"]) \
                or file_sha256(path) != entry["sha256"] or path.stat().st_size != entry["bytes"]:
            raise ValueError("QA media does not match the verified Cloudflare receipt")
        files[role] = path
    original = load_json(files["timeline"])
    if original["scriptSHA256"] != script["scriptSHA256"] or [s["text"] for s in original["segments"]] != script["segments"] \
            or raw["duration"] != original["duration"]:
        raise ValueError("QA timeline does not match the current spoken script and duration")
    findings = [r for r in replay["findings"] if r["reading"] == reading]
    revised, applied = build_candidate(original, findings, {db: detect(paths["audio"], raw["duration"], db) for db in THRESHOLDS})
    output.mkdir(mode=0o700)
    cue_path, review_path = output / "candidate-cues.json", output / "review.json"
    write_json(cue_path, revised)
    write_json(review_path, {"kind": ("french-reflection-local-pause-comparison" if reading == READING
                                    else "french-chapter-eight-local-pause-comparison"), "reading": reading,
                            "audioSHA256": meta["audio"]["sha256"], "baseCueSHA256": meta["timeline"]["sha256"],
                            "candidateCueSHA256": file_sha256(cue_path), "currentScriptFileSHA256": pins["script"],
                            "wavSHA256": pins["wav"], "applied": applied, "releaseApproved": False,
                            "installedOrUploaded": False, "phonemeOnsetEstablished": False})
    subprocess.run([str(verifier), str(files["timeline"]), str(cue_path), str(review_path),
                    str(selected(scoped["items"])["script"]["path"]), str(files["audio"])], check=True)
    with (output / "index.html").open("x", encoding="utf-8") as stream:
        title = "法语第 1 章 · 解读" if reading == READING else "法语第 8 章 · 原文"
        stream.write(page(os.path.relpath(files["audio"], output), original, revised, applied,
                          title=title, description="B 只延后对应词的高亮起点，音频没换。三档静音检测的结果接近，但低声区结束不等于发音起点；请按听感选 A 或 B。"))
    print(json.dumps({"boundedCandidates": len(applied), "releaseApproved": False}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "stage", "technical", "core-map", "book", "scan", "replay", "verifier", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--reading", choices=("ch01-reflection", "ch08-text"), default="ch01-reflection")
    args = parser.parse_args()
    mount = Path("/Volumes/local")
    if not mount.is_mount():
        raise ValueError("Mounted NAS required")
    root = within(args.root, [mount], "narration storage")
    stage, technical, core, scan, replay, output = [within(getattr(args, field), [root], field)
                                                    for field in ("stage", "technical", "core_map", "scan", "replay", "output")]
    if output.exists() or output.is_relative_to(stage):
        raise ValueError("Use a fresh local QA output outside the delivered stage")
    reading = READING if args.reading == "ch01-reflection" else CHAPTER_EIGHT
    recheck(root, stage, technical, core, args.book, scan, replay, args.verifier.resolve(strict=True), output, reading)


if __name__ == "__main__":
    main()
