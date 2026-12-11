"""Compare exact NAS WAV and private QA AAC clocks without moving any cue."""

import argparse
from array import array
import math
from pathlib import Path
import subprocess
import sys

from listening_qa_checkpoints import READING
from package_reading import file_sha256
from production_preflight import load_json, within
from segmented_audio_audit import write_json


RATE = 24_000


def pcm(path):
    data = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path),
                                    "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"])
    samples = array("h", data)
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


def normalized(reference, sample):
    n = len(reference)
    ra, sa = sum(reference), sum(sample)
    rr = sum(a*a for a in reference)*n - ra*ra
    ss = sum(b*b for b in sample)*n - sa*sa
    if rr <= 0 or ss <= 0:
        return -1.
    return (sum(a*b for a, b in zip(reference, sample, strict=True))*n - ra*sa) / math.sqrt(rr*ss)


def match_window(reference, encoded, focus, rate=RATE):
    # Use identical mono sample rates and a speech-sized window. Scan the
    # signed delay around the expected position rather than assuming that
    # the first packet of a compressed file is its first audible sample.
    length, radius, step = round(.25*rate), round(.06*rate), max(1, round(rate/2000))
    frame = round(focus*rate)
    start = min(frame-length//2, min(len(reference), len(encoded))-radius-length)
    start = max(radius, start)
    if start+length+radius > min(len(reference), len(encoded)):
        raise ValueError("Insufficient samples for a bounded PCM comparison")
    coarse_ref = reference[start:start+length:step]
    if max(coarse_ref)-min(coarse_ref) < 300:
        raise ValueError("Window does not contain enough acoustic activity")

    def score(lag, stride, template):
        return normalized(template, encoded[start+lag:start+lag+length:stride])

    coarse = sorted(((score(lag, step, coarse_ref), lag) for lag in range(-radius, radius+1, step)),
                    reverse=True)[:4]
    lags = {lag for _, center in coarse for lag in range(max(-radius, center-step), min(radius, center+step)+1)}
    # Fine search scores an independent denser sample grid. A low match
    # remains unresolved, regardless of the apparent best offset.
    fine_stride = max(1, step//3)
    fine_ref = reference[start:start+length:fine_stride]
    correlation, lag = max(((score(lag, fine_stride, fine_ref), lag) for lag in lags),
                           key=lambda result: (result[0], -abs(result[1])))
    return {"lagSamples": lag, "lagMilliseconds": 1000*lag/rate, "correlation": correlation,
            "referenceStartSeconds": start/rate, "windowSeconds": length/rate}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("root", "stage", "wav", "metadata", "checkpoints", "output"):
        parser.add_argument("--"+field, type=Path, required=True)
    args = parser.parse_args()
    if not Path("/Volumes/local").is_mount():
        raise ValueError("Mounted NAS required")
    root = within(args.root, ["/Volumes/local"], "NAS project")
    stage, wav, metadata, checkpoints, output = (within(getattr(args, k), [root], k)
                                                  for k in ("stage", "wav", "metadata", "checkpoints", "output"))
    if output.exists():
        raise ValueError("Choose a fresh diagnostic output")
    plan, receipt, checkpoints_doc = (load_json(p) for p in
            (stage/"preview-plan.json", stage/"cloudflare-receipt.json", checkpoints))
    reading = next(r for r in plan["readings"] if (r["locale"], r["chapter"], r["mode"]) == READING)
    if tuple(checkpoints_doc["reading"]) != READING or checkpoints_doc["source"] != reading["source"] \
            or checkpoints_doc["releaseApproved"] is not False or receipt["readyForAppStore"] is not False:
        raise ValueError("Not the original private QA and diagnostic evidence")
    objects = {r["path"]: r for r in receipt["objects"]}
    for role, pin in (("audio", "audioSHA256"), ("timeline", "qaCueSHA256")):
        asset = reading[role]
        obj = objects[asset["path"]]
        if obj["rangeReadback"] != 206 or obj["sha256"] != asset["sha256"] \
                or file_sha256(within(stage/asset["path"], [root], role)) != asset["sha256"] \
                or checkpoints_doc[pin] != asset["sha256"]:
            raise ValueError("QA checkpoint/receipt integrity mismatch")
    if file_sha256(wav) != reading["source"]["wav"] or file_sha256(metadata) != reading["source"]["metadata"]:
        raise ValueError("Not the corresponding raw source")
    reference, encoded = pcm(wav), pcm(stage/reading["audio"]["path"])
    duration = reading["duration"]
    if max(abs(len(a)/RATE-duration) for a in (reference, encoded)) > 1024/RATE:
        raise ValueError("Raw/decoded audio differs from the declared duration by over one AAC frame")
    source = load_json(metadata)
    segments = source["segments"]
    expected_starts = [segment["start"] for segment in segments]
    windows = [{"kind": "source-segment", "segment": n, "focus": t+.5}
               for n, t in enumerate(expected_starts)]
    windows.extend({"kind": "checkpoint", "segment": row["chunk"], "word": row["word"],
                    "state": row["state"], "focus": row["ctcStart"]}
                   for row in checkpoints_doc["items"])
    findings = []
    for row in windows:
        try:
            match = match_window(reference, encoded, row["focus"])
            # The bounded scan can't prove the origin of a poor match.
            findings.append({**row, **match, "matchesWithinOneMillisecond":
                             match["correlation"] >= .95 and abs(match["lagMilliseconds"]) <= 1})
        except ValueError as exc:
            findings.append({**row, "matchesWithinOneMillisecond": False, "diagnostic": str(exc)})
    write_json(output, {"kind": "private-listening-clock-diagnostic", "schemaVersion": 1,
        "reading": READING, "audioSHA256": reading["audio"]["sha256"], "wavSHA256": reading["source"]["wav"],
        "checkpointsSHA256": file_sha256(checkpoints), "cueSHA256": reading["timeline"]["sha256"],
        "sampleRate": RATE, "decodedFrames": len(encoded), "referenceFrames": len(reference),
        "declaredDuration": duration, "findings": findings, "releaseApproved": False, "timelineChanged": False})
    print(f"{sum(r['matchesWithinOneMillisecond'] for r in findings)}/{len(findings)} matched windows; no cue changed.")


if __name__ == "__main__":
    main()
