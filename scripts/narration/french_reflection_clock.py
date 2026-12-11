"""Retest French highlight starts against three PCM thresholds without touching recordings."""
import argparse
from collections import Counter
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import quote

from french_guarded_audit_handoff import IDS, LOCALE
from french_reflection_pause_ab import THRESHOLDS, detect
from listening_qa_checkpoints import surface
from production_preflight import PinnedJSONReader, inventory, pin, within
from segmented_audio_audit import write_json
from stage_onset_comparison import page


def calibrate(base, findings, quiet):
    revised, applied, held, seen = deepcopy(base), [], [], set()
    for row in findings:
        si, wi = row["paragraph"] - 1, row["word"] - 1
        if not (0 <= si < len(base["segments"]) and 0 <= wi < len(base["segments"][si]["words"])) or (si, wi) in seen:
            raise ValueError("Findings must identify distinct existing words")
        seen.add((si, wi))
        segment = base["segments"][si]
        word = segment["words"][wi]
        if row["cueSeconds"] != word["start"] or row["quietEnds"] <= word["start"]:
            raise ValueError("Finding doesn't match its exact original cue")
        matches = [[hi for lo, hi in quiet[db] if lo <= word["start"] < hi] for db in THRESHOLDS]
        hits = [m[0] for m in matches if len(m) == 1]
        reason = None
        if len(hits) != len(THRESHOLDS) or abs(hits[1] - row["quietEnds"]) > .005 or max(hits) - min(hits) > .025:
            reason = "inconsistent-waveform-end"
        elif word["end"] - max(hits) < .12:
            reason = "insufficient-time-before-word-end"
        if reason:
            held.append({"segment": si, "wordIndex": wi, "reason": reason})
            continue
        revised["segments"][si]["words"][wi]["start"] = max(hits)
        applied.append({"segment": si, "wordIndex": wi, "text": surface(segment, word), "before": word["start"],
                        "after": max(hits), "originalWordEnd": word["end"], "quietEnds": dict(zip(THRESHOLDS, hits))})
    return revised, applied, held


def native(verifier, cues, script, wav, quiet):
    return json.loads(subprocess.run([str(verifier), str(cues), str(script), str(wav), str(quiet)],
                                     capture_output=True, text=True, check=True, timeout=30).stdout)


def run(args):
    mount = Path("/Volumes/local")
    if not mount.is_mount():
        raise ValueError("Mount NAS first")
    storage = within(args.storage, [mount], "private project")
    previous = within(args.previous, [storage], "local review")
    output = within(args.output, [storage], "local diagnostic output")
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    reader = PinnedJSONReader()
    previous_pin, review = reader.read(previous / "review.json", [storage])
    edition = inventory(args.book, within(args.core_map, [storage], "core map"), storage)["editions"][LOCALE]
    items = {i["chapter"]: i for i in edition["items"] if i["chapter"] in IDS and i["mode"] == "interpretation"}
    if review["kind"] != "private-french-guarded-local-review" or len(review["readings"]) != len(IDS) \
            or {r["chapter"] for r in review["readings"] if r["locale"] == LOCALE
                and r["mode"] == "interpretation"} != set(IDS):
        raise ValueError("Require just the two guarded Reflection sources")
    with TemporaryDirectory(prefix=".fr-clock-", dir=output.parent) as tmp:
        dest = Path(tmp) / "calibration"
        dest.mkdir(mode=0o700)
        readings = []
        for row in review["readings"]:
            chapter = row["chapter"]
            name = f"fr-ch{chapter:02d}-reflection"
            base = previous / name / "diagnostic-estimated.cues.json"
            base_pin, original = reader.read(base, [storage])
            item = items[chapter]
            script_pin, _ = reader.read(item["script"]["path"], [storage], expected=item["script"])
            wav = within(row["wav"]["path"], [storage], "guarded WAV")
            if row["wav"] != pin(wav, storage) or script_pin["sha256"] != row["pins"]["script"] \
                    or original["scriptSHA256"] != item["scriptSHA256"] or row["duration"] != original["duration"]:
                raise ValueError("WAV or script is not the source of the local review")
            quiet = {db: detect(wav, original["duration"], db) for db in THRESHOLDS}
            sub = dest / name
            sub.mkdir()
            quiet_file = sub / "quiet-minus-48.json"
            write_json(quiet_file, [{"start": a, "end": b} for a, b in quiet[-48]])
            before = native(args.verifier, base, script_pin["path"], wav, quiet_file)
            revised, shifts, held = calibrate(original, before["early"], quiet)
            candidate = sub / "candidate-diagnostic.cues.json"
            write_json(candidate, revised)
            after = native(args.verifier, candidate, script_pin["path"], wav, quiet_file)
            old = {(r["paragraph"] - 1, r["word"] - 1) for r in before["early"]}
            new = {(r["paragraph"] - 1, r["word"] - 1) for r in after["early"]}
            if new != old - {(r["segment"], r["wordIndex"]) for r in shifts} or row["wav"] != pin(wav, storage):
                raise ValueError("Correction didn't preserve all unaffected timings and audio")
            readings.append({"chapter": chapter, "wav": row["wav"], "base": base_pin,
                             "candidate": {**pin(candidate, storage), "path": f"{name}/{candidate.name}"},
                             "before": before, "after": after, "applied": shifts, "held": held,
                             "estimatedWordBoundaries": row["estimatedWordBoundaries"], "strictAlignment": False})
            if shifts:
                url = quote(os.path.relpath(wav, output / name), safe="/")
                (sub / "index.html").write_text(page(url, original, revised, shifts,
                    title=f"法语第 {chapter} 章 · 解读",
                    base_label="A · 原估算时间轴",
                    description="三个波形阈值都支持才延后高亮；音频完全相同。其余差异保留待核听。",
                ), encoding="utf-8")
        reader.verify_unchanged()
        write_json(dest / "report.json", {"kind": "private-french-reflection-pcm-calibration", "input": previous_pin,
                                         "releaseApproved": False, "phonemeOnsetEstablished": False,
                                         "thresholdsDBFS": THRESHOLDS, "readings": readings})
        dest.rename(output)
    return readings


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("storage", "book", "core-map", "previous", "verifier", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    for row in run(parser.parse_args()):
        print(json.dumps({"chapter": row["chapter"], "before": len(row["before"]["early"]),
                          "after": len(row["after"]["early"]), "shifted": len(row["applied"]),
                          "held": dict(Counter(r["reason"] for r in row["held"]))}))
