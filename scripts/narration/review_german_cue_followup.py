"""Pin supplemental German cue evidence; never emit an approved timeline."""

import argparse
from array import array
from hashlib import sha256
import math
from pathlib import Path
import sys

from german_audio_contrast import classify
from independent_qwen_asr import NAS, read_clip
from package_reading import file_sha256
from production_preflight import load_json, within
from segmented_audio_audit import write_json


def onset_bracket(pcm, rate, previous, candidate, candidate_end):
    """Find a sustained onset after a quiet lead-in, without blessing connected speech.

    Times are relative to the exact chunk. A 20 ms bracket describes the RMS
    transition, not a phone boundary; the CTC peak may be later than the onset.
    """
    if not 0 <= previous < candidate < candidate_end <= len(pcm) / (2 * rate):
        raise ValueError("Invalid local cue times")
    samples = array("h", pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    hop = round(rate / 100)
    scale = hop / rate
    rms = [math.sqrt(sum(v*v for v in samples[i:i+hop])/hop)
           for i in range(0, len(samples)-hop+1, hop)]
    begin, center, end = (round(t / scale) for t in (previous, candidate, candidate_end))
    if not begin + 16 < center < end <= len(rms):
        return None
    peak = max(rms[center:end])
    if peak < 100:
        return None
    # Reject audio already active at the earlier start. A lone click after the
    # lead-in doesn't count; require >=30 ms above the same threshold.
    if max(rms[begin:begin+16]) > peak * 10**(-36/20):
        return None
    active = peak * 10**(-28/20)
    crossings = [i for i in range(begin+16, min(center+9, end-2))
                 if rms[i-1] < active <= min(rms[i:i+3])]
    if len(crossings) != 1 or abs(crossings[0]*scale - candidate) > .12:
        return None
    i = crossings[0]
    return [(i-1)*scale, (i+1)*scale]


def review_contrast(request, report, receipt, output, storage):
    if receipt.get("output_kind") != "json" or receipt.get("sha") != file_sha256(output) \
            or Path(receipt["output"]).resolve(strict=True) != output.resolve(strict=True) \
            or report.get("offline") is not True or report.get("readyForApp") is not False:
        raise ValueError("Require a completed, verified offline contrast result")
    by_id = {case["id"]: case for case in report["cases"]}
    cases = request["payload"]["cases"]
    if len(by_id) != len(report["cases"]) or len(by_id) != len(cases) or set(by_id) != {c["id"] for c in cases}:
        raise ValueError("Contrast case identity mismatch")
    hashes, findings = {}, []
    for case in cases:
        result = by_id[case["id"]]
        scores = result["clips"]
        if set(scores) != set(case["clips"]):
            raise ValueError("Contrast clip coverage mismatch")
        for role, original in case["clips"].items():
            path = within(request["assets"][original["asset"]], [storage], "contrast audio")
            if path not in hashes:
                hashes[path] = file_sha256(path)
            first = original.get("startFrame", 0)
            _, last, pcm = read_clip(path, first, original.get("endFrame"))
            observed = scores[role]
            if hashes[path] != original["sha256"] or hashes[path] != observed["sourceSHA256"] \
                    or observed["sourceFrames"] != [first, last] or observed["pcmSHA256"] != sha256(pcm).hexdigest():
                raise ValueError("Contrast result does not match the exact requested PCM")
        p, n, current = (scores[key]["marginNats"] for key in ("positive", "negative", "current"))
        decision = classify(p, n, current)
        if decision != result["candidateDecisions"]["current"]:
            raise ValueError("Contrast decision differs from the calibrated score")
        findings.append({"id": case["id"], "decision": decision, "marginNats": current,
                         "positiveNats": p, "negativeNats": n, "currentPCM": scores["current"]["pcmSHA256"]})
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "audio", "cue-review", "onset-audit", "contrast-request", "contrast-output", "receipt", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    if not NAS.is_mount():
        raise ValueError("Use the mounted NAS")
    root = within(args.root, [NAS], "narration root")
    for key, path in vars(args).items():
        setattr(args, key, within(path, [root], key))
    cue, onset = load_json(args.cue_review), load_json(args.onset_audit)
    if cue["source"] != onset["source"] or cue["source"]["wav"] != file_sha256(args.audio) \
            or onset["inputReviewSHA256"] != file_sha256(args.cue_review):
        raise ValueError("Timing evidence is not for this exact source")
    contrast_request = load_json(args.contrast_request)
    if Path(contrast_request["assets"]["current"]).resolve(strict=True) != args.audio:
        raise ValueError("Contrast does not use the same source")
    contrasts = review_contrast(contrast_request, load_json(args.contrast_output),
                                load_json(args.receipt), args.contrast_output, root)
    findings = []
    for prior in onset["rows"]:
        if prior["supportsCTCOnset"]:
            continue
        row = next(r for r in cue["rows"] if r["index"] == prior["chunk"])
        word = next(w for w in row["wordCandidates"] if w["candidateStart"] == prior["ctcStart"]
                    and w["text"] == prior["word"])
        first, last = row["sourceFrames"]
        rate, _, pcm = read_clip(args.audio, first, last)
        if row["pcmSHA256"] != sha256(pcm).hexdigest():
            raise ValueError("Timing window audio changed")
        offset = first / rate
        bounds = onset_bracket(pcm, rate, prior["whisperStart"]-offset, word["start"], word["end"])
        findings.append({**prior, "sustainedWaveformStartBracket": [offset+b for b in bounds] if bounds else None})
    report = {"schemaVersion": 1, "kind": "german-cue-followup-diagnostic", "source": cue["source"],
              "inputs": {key: file_sha256(getattr(args, key)) for key in
                         ("cue_review", "onset_audit", "contrast_request", "contrast_output", "receipt")},
              "onsetFindings": findings, "contrasts": contrasts, "confirmedMisreadsEstablished": False,
              "timelineApproved": False, "readyForApp": False}
    write_json(args.output, report)
    print({"newWaveformBrackets": sum(row["sustainedWaveformStartBracket"] is not None for row in findings),
           "completedContrastWindows": len(contrasts)})


if __name__ == "__main__":
    main()
