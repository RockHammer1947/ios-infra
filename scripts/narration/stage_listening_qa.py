"""Prepare a sparse, private in-app listening build; never a release stage."""

import argparse
from collections import defaultdict
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
import shutil
import subprocess

from batch_narration_qa import index_source, key, source_evidence, verify_package
from localize_content import EDITIONS
from package_reading import aligned_cues, canonical_text, file_contract, file_sha256, symbols
from production_preflight import inventory, load_json, within
from segmented_audio_audit import write_json


def words(line):
    return [m for m in re.finditer(r"\S+", line) if symbols(m[0])]


def diagnostic_cues(metadata, timed, script):
    """Use matched ASR words; divide only unmatched spans between real anchors.

    Interpolated words are diagnostic and must never be sent to the release packager.
    """
    groups = defaultdict(list)
    for segment in timed["segments"]:
        groups[segment["narrationChunk"]].extend(w for w in segment["words"] if symbols(w["word"]))
    sequence, unmatched = [], 0
    for chunk in timed["chunks"]:
        start, end = chunk["timeOffset"], chunk["timeOffset"] + chunk["duration"]
        src = [symbols(m[0]) for m in words(chunk["expected"])]
        obs = groups[chunk["index"]]
        matcher = SequenceMatcher(None, src, [symbols(w["word"]) for w in obs], autojunk=False)
        anchors = [(i+x, obs[j+x]) for i, j, n in matcher.get_matching_blocks() for x in range(n)]
        cursor, clock = 0, start
        for i, match in anchors + [(len(src), {"start": end, "end": end})]:
            lo = min(end, max(clock, match["start"]))
            gap = i - cursor
            if gap:
                unmatched += gap
                sequence.extend((src[cursor+x], clock + (lo-clock)*x/gap, clock + (lo-clock)*(x+1)/gap)
                                for x in range(gap))
            if i < len(src):
                clock = min(end, max(lo, match["end"]))
                sequence.append((src[i], lo, clock))
            cursor = i+1
    segments, used = [], 0
    for segment in script["segments"]:
        spans = words(segment)
        chosen = sequence[used:used+len(spans)]
        if [symbols(m[0]) for m in spans] != [entry[0] for entry in chosen] or not chosen or chosen[-1][2] <= chosen[0][1]:
            raise ValueError("Cannot project diagnostic timing onto the current app script")
        segments.append({"text": segment, "start": chosen[0][1], "end": chosen[-1][2],
                         "words": [{"utf16Offset": len(segment[:m.start()].encode("utf-16-le"))//2,
                                    "utf16Length": len(m[0].encode("utf-16-le"))//2, "start": a, "end": b}
                                   for m, (_, a, b) in zip(spans, chosen, strict=True)]})
        used += len(spans)
    if used != len(sequence) or canonical_text([s["text"] for s in segments]) != canonical_text(script["lines"]):
        raise ValueError("Incomplete diagnostic reading")
    return {"schemaVersion": 1, "scriptSHA256": script["scriptSHA256"],
            "duration": metadata["duration"], "segments": segments}, unmatched


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("book", "core-map", "pilot", "report", "storage", "output"):
        parser.add_argument("--" + field, type=Path, required=True)
    args = parser.parse_args()
    storage = args.storage.resolve(strict=True)
    if not Path("/Volumes/local").is_mount():
        raise ValueError("Mounted NAS required")
    output = within(args.output, [storage], "new listening QA output")
    index = index_source(inventory(args.book, args.core_map, storage))
    attempts = {key(row): row for row in load_json(args.pilot)["readings"]}
    report = load_json(args.report)
    output.mkdir()
    readings, books, assets, rejected = [], defaultdict(dict), [], []
    for row in report["readings"]:
        if row["state"] == "missing-input":
            continue
        identity = key(row)
        if row["state"] not in ("technical-package-pass", "alignment-review"):
            rejected.append({"reading": identity, "reason": row["reason"]})
            continue
        item = index[identity]
        _, paths, metadata, timed, script, pins = source_evidence(attempts[identity], item, storage)
        if pins != row["source"]:
            raise ValueError("Pilot pins do not match the current listening candidate")
        locale, chapter, mode = identity
        prefix = f"v1/{locale}/ch{chapter:02d}-{mode}"
        directory = output / prefix
        directory.mkdir(parents=True)
        audio, timeline = directory/"audio.m4a", directory/"cues.json"
        if row["state"] == "technical-package-pass":
            package = within(row["package"]["path"], [storage], "existing diagnostic package")
            verify_package(package, storage, item, pins)
            shutil.copyfile(package/"audio.m4a", audio)
            shutil.copyfile(package/"cues.json", timeline)
            estimate = 0
        else:
            try:
                cues, estimate = aligned_cues(metadata, timed, script), 0
            except ValueError:
                cues, estimate = diagnostic_cues(metadata, timed, script)
            write_json(timeline, cues)
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-i", str(paths["audio"]),
                            "-vn", "-c:a", "aac", "-b:a", "48k", "-ar", "24000", "-ac", "1",
                            "-movflags", "+faststart", str(audio)], check=True)
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(audio), "-f", "null", "-"], check=True)
        doc = load_json(item["manuscript"]["path"])
        if doc["number"] != chapter or file_sha256(item["manuscript"]["path"]) != item["manuscript"]["sha256"]:
            raise ValueError("Manuscript identity changed")
        books[locale][chapter] = doc
        audio_contract, cue_contract = file_contract(audio, prefix + "/audio.m4a"), file_contract(timeline, prefix + "/cues.json")
        assets.extend((audio_contract, cue_contract))
        readings.append({"locale": locale, "chapter": chapter, "mode": mode, "duration": metadata["duration"],
                         "scriptSHA256": script["scriptSHA256"], "audio": audio_contract,
                         "timeline": cue_contract, "source": pins, "estimatedWordBoundaries": estimate})
    for locale, chapters in books.items():
        write_json(output / f"chapters-{locale}.json", {"chapters": [chapters[c] for c in sorted(chapters)]})
    write_json(output/"preview-plan.json", {"schemaVersion": 1, "kind": "private-listening-qa-only",
                                           "readyForAppStore": False, "assets": assets, "readings": readings,
                                           "rejected": rejected, "prefixes": {l: EDITIONS[l]["prefix"] for l in books}})
    print(json.dumps({"readings": len(readings), "assets": len(assets), "rejected": len(rejected)}))


if __name__ == "__main__":
    main()
