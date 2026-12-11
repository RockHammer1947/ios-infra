"""Build local A/Bs for the three named QA checkpoints, never release assets."""

import argparse
from copy import deepcopy
from html import escape
import os
from pathlib import Path
import subprocess

from listening_qa_checkpoints import surface
from package_reading import file_sha256, canonical_text
from production_preflight import load_json, within
from scan_private_qa_cue_pauses import ffmpeg_log, quiet_intervals
from segmented_audio_audit import write_json
from stage_onset_comparison import page


CASES = [
    ("pt-BR", 38, "original", 12, "巴西葡语 · 第 38 章 Text"),
    ("fr-FR", 1, "original", 9, "法语 · 第 1 章 Text"),
    ("it-IT", 1, "interpretation", 39, "意语 · 第 1 章 Reflection"),
]


def identity(row):
    return row["locale"], row["chapter"], row["mode"]


def isolated_candidate(cues, finding, wav_quiet_end):
    revised = deepcopy(cues)
    i = finding["segment"] - 1
    if not 0 <= i < len(cues["segments"]):
        raise ValueError("No corresponding QA segment")
    segment = revised["segments"][i]
    word = segment["words"][0]
    t = finding["quietEndsSeconds"]
    if (surface(segment, word) != finding["word"] or word["start"] != finding["segmentSwitchSeconds"]
            or word["start"] != segment["start"] or not .15 <= t-word["start"] <= .85
            or t >= word["end"]-.035 or abs(wav_quiet_end-t) > .005
            or finding["charactersBeforeQuietEnds"] < 1):
        raise ValueError("No bounded and independently reproduced pause-only candidate")
    before = word["start"]
    word["start"] = t
    return revised, [{"segment": i, "wordIndex": 0, "text": finding["word"],
                      "before": before, "after": t, "end": word["end"]}]


def stage_cases(root, stage, replay_path, scan_path, reuse_path, map_path, output, verifier):
    plan_path = stage/"preview-plan.json"
    receipt_path = stage/"cloudflare-receipt.json"
    plan, receipt, replay, scan, reuse, core = map(load_json, (
        plan_path, receipt_path, replay_path, scan_path, reuse_path, map_path))
    if (plan["readyForAppStore"] or receipt["readyForAppStore"] or replay["releaseApproved"]
            or scan["releaseApproved"] or replay["scanSHA256"] != file_sha256(scan_path)
            or scan["planSHA256"] != file_sha256(plan_path)
            or scan["receiptSHA256"] != file_sha256(receipt_path)):
        raise ValueError("Inputs do not identify the same private QA stage")
    receipt_pins = {row["path"]: row for row in receipt["objects"]}
    prepared = []
    for locale, chapter, mode, segment, title in CASES:
        key = locale, chapter, mode
        row = next(r for r in plan["readings"] if identity(r) == key)
        finding = next(r for r in replay["findings"] if identity(r["reading"]) == key and r["segment"] == segment)
        take = next(t for r in reuse["readings"] if identity(r) == key for t in r["attempts"]
                    if t["source"] == row["source"])
        script_key = f"scripts/{locale}/chapter-{chapter:02d}-{mode}.script.json"
        script_record = next(s for s in core["files"] if s["key"] == script_key)
        script = within(script_record["snapshotPath"], [root], "pinned app script")
        wav = within(take["input"]["audio"], [root], "original WAV")
        if file_sha256(wav) != row["source"]["wav"] or file_sha256(script) != row["source"]["script"]:
            raise ValueError("Original WAV or Swift script hash changed")
        paths = {}
        for role in ("audio", "timeline"):
            asset = row[role]
            path = within(stage/asset["path"], [stage], role)
            item = receipt_pins[asset["path"]]
            if item["rangeReadback"] != 206 or file_sha256(path) != item["sha256"] or item["sha256"] != asset["sha256"]:
                raise ValueError("Local QA file no longer matches Cloudflare readback")
            paths[role] = path
        original, expected = load_json(paths["timeline"]), load_json(script)
        if original["scriptSHA256"] != expected["scriptSHA256"] or canonical_text(
                [s["text"] for s in original["segments"]]) != canonical_text(expected["segments"]):
            raise ValueError("Preview text differs from the pinned app script")
        matches = [b for a, b in quiet_intervals(ffmpeg_log(wav), original["duration"])
                   if a <= finding["segmentSwitchSeconds"] and abs(b-finding["quietEndsSeconds"]) <= .005]
        if len(matches) != 1:
            raise ValueError("Expected one matching interval in the original WAV")
        revised, changes = isolated_candidate(original, finding, matches[0])
        prepared.append((key, title, row, script, paths, original, revised, changes, matches[0]))

    output.mkdir()
    links = []
    for key, title, row, script, paths, original, revised, changes, wav_end in prepared:
        name = f"{key[0]}-ch{key[1]:02d}-{key[2]}"
        directory = output/name
        directory.mkdir()
        candidate_path, review_path = directory/"candidate-cues.json", directory/"review.json"
        write_json(candidate_path, revised)
        write_json(review_path, {"kind": "local-quiet-gap-comparison", "reading": key,
                   "baseCueSHA256": row["timeline"]["sha256"], "audioSHA256": row["audio"]["sha256"],
                   "candidateCueSHA256": file_sha256(candidate_path), "scriptFileSHA256": row["source"]["script"],
                   "sourceWavSHA256": row["source"]["wav"], "sourceQuietEnds": wav_end, "applied": changes,
                   "releaseApproved": False, "installedOrUploaded": False})
        subprocess.run([verifier, str(paths["timeline"]), str(candidate_path), str(review_path),
                        str(script), str(paths["audio"])], check=True)
        (directory/"index.html").write_text(page(os.path.relpath(paths["audio"], directory), original,
            revised, changes, title=title,
            description="B 把段首词的起点移到低声区结束处。低声区不等于发音起点；此版仅用于对照。"),
            encoding="utf-8")
        links.append(f'<li><a href="{name}/index.html">{escape(title)}</a></li>')
    (output/"index.html").write_text(
        '<!doctype html><html lang="zh-Hans"><meta charset="utf-8"><title>Chang Dao QA · 高亮 A/B</title>'
        '<h1>朗读高亮 A/B</h1><p>A 是手机现有时间轴；B 只改一处起点。同一份音频，不代表正式修复。</p><ul>'
        + "".join(links) + "</ul></html>", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("root", "stage", "replay", "scan", "reuse", "core-map", "output", "verifier"):
        parser.add_argument("--" + field, required=True, type=Path)
    args = parser.parse_args()
    if not Path("/Volumes/local").is_mount():
        raise ValueError("Mounted NAS required")
    root = within(args.root, ["/Volumes/local"], "NAS project")
    stage, replay, scan, reuse, core, output = (within(getattr(args, k), [root], k) for k in
        ("stage", "replay", "scan", "reuse", "core_map", "output"))
    if output.exists() or output.is_relative_to(stage):
        raise ValueError("Choose a fresh local output outside the existing QA stage")
    stage_cases(root, stage, replay, scan, reuse, core, output, str(args.verifier.resolve(strict=True)))


if __name__ == "__main__":
    main()
