"""Flag paragraph highlights that start well inside quiet private QA audio."""

import argparse
import json
import math
from pathlib import Path
import re
import subprocess

from listening_qa_checkpoints import surface
from package_reading import file_sha256
from production_preflight import load_json, within
from segmented_audio_audit import write_json


QUIET_DB = -48
MIN_QUIET = .24
MIN_LEAD = .18
DETECT = re.compile(r"silence_(start|end):\s*(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?)", re.I)


def quiet_intervals(log, duration):
    intervals = []
    start = None
    for match in DETECT.finditer(log):
        kind, value = match[1], float(match[2])
        if kind == "start":
            if start is not None:
                raise ValueError("Unpaired quiet interval")
            start = max(0, value)
        elif start is None or start > value:
            raise ValueError("Invalid quiet interval")
        else:
            # A detector end at EOF is not a subsequent speech onset.
            if value < duration - .09:
                intervals.append((start, value))
            start = None
    return intervals


def pause_flags(segments, intervals):
    result = []
    i = 0
    for number, segment in enumerate(segments, 1):
        first = segment["words"][0]
        t = first["start"]
        while i < len(intervals) and intervals[i][1] <= t:
            i += 1
        if i == len(intervals):
            break
        start, end = intervals[i]
        # Ignore cues just before silence, the tails of the preceding
        # audible word, and the short gaps of normal connected speech.
        if (t >= start + .035 or start == t == 0) and end - t >= MIN_LEAD:
            result.append({"segment": number, "word": surface(segment, first),
                           "cueSeconds": t, "quietStarts": start, "quietEnds": end,
                           "secondsUntilQuietEnds": round(end - t, 3)})
    return sorted(result, key=lambda row: (-row["secondsUntilQuietEnds"], row["cueSeconds"]))


def scan(stage, detect):
    plan, receipt = (load_json(stage / name) for name in ("preview-plan.json", "cloudflare-receipt.json"))
    if plan["readyForAppStore"] is not False or receipt["readyForAppStore"] is not False:
        raise ValueError("Only a private listening stage is supported")
    received = {row["path"]: row for row in receipt["objects"]}
    expected = {r[role]["path"] for r in plan["readings"] for role in ("audio", "timeline")}
    if len(received) != len(receipt["objects"]) or expected != received.keys() or len(expected) != 2*len(plan["readings"]):
        raise ValueError("Private catalog and receipt asset sets differ")
    results = []
    for reading in plan["readings"]:
        paths = {}
        for role in ("audio", "timeline"):
            asset = reading[role]
            row = received[asset["path"]]
            path = within(stage/asset["path"], [stage], role)
            if row["rangeReadback"] != 206 or row["sha256"] != asset["sha256"] or (
                    path.stat().st_size != asset["bytes"] or row["bytes"] != asset["bytes"]
                    or file_sha256(path) != asset["sha256"]):
                raise ValueError("Local media does not match private Cloudflare receipt")
            paths[role] = path
        cues = load_json(paths["timeline"])
        if cues["scriptSHA256"] != reading["scriptSHA256"] or not math.isclose(
                cues["duration"], reading["duration"], abs_tol=.001):
            raise ValueError("Timeline does not identify the corresponding reading")
        intervals = quiet_intervals(detect(paths["audio"]), cues["duration"])
        results.append({
            **{k: reading[k] for k in ("locale", "chapter", "mode", "estimatedWordBoundaries")},
            "audioSHA256": reading["audio"]["sha256"], "cueSHA256": reading["timeline"]["sha256"],
            "duration": cues["duration"], "segments": len(cues["segments"]),
            "quietIntervals": len(intervals), "flags": pause_flags(cues["segments"], intervals),
        })
    return results


def ffmpeg_log(path):
    return subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(path),
         "-map", "0:a:0", "-af", f"silencedetect=n={QUIET_DB}dB:d={MIN_QUIET}", "-f", "null", "-"],
        check=True, capture_output=True, text=True,
    ).stderr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("root", "stage", "output"):
        parser.add_argument("--" + field, required=True, type=Path)
    args = parser.parse_args()
    if not Path("/Volumes/local").is_mount():
        raise ValueError("Mounted NAS required")
    root = within(args.root, ["/Volumes/local"], "NAS project")
    stage = within(args.stage, [root], "private QA stage")
    output = within(args.output, [root], "new diagnostic report")
    if output.exists() or output.is_relative_to(stage):
        raise ValueError("Choose a fresh diagnostic output outside the QA stage")
    results = scan(stage, ffmpeg_log)
    write_json(output, {"schemaVersion": 1, "kind": "private-qa-quiet-cue-triage",
               "quietThresholdDB": QUIET_DB, "minQuietSeconds": MIN_QUIET, "minLeadSeconds": MIN_LEAD,
               "receiptSHA256": file_sha256(stage/"cloudflare-receipt.json"),
               "planSHA256": file_sha256(stage/"preview-plan.json"),
               "releaseApproved": False, "readings": results})
    print(json.dumps({"readings": len(results), "segments": sum(row["segments"] for row in results),
                      "flaggedReadings": sum(bool(row["flags"]) for row in results),
                      "flags": sum(len(row["flags"]) for row in results)}))


if __name__ == "__main__":
    main()
