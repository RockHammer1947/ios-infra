#!/usr/bin/env python3
"""Check an acoustic observer against blinded normal/half-speed controls.

Passing checks only establishes transcription and coarse tempo sensitivity.
It does not turn a model observation into human listening or approve a voice.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re


def words(text):
    return re.findall(r"[^\W_]+", text.casefold(), flags=re.UNICODE)


def word_error_rate(expected, actual):
    previous = list(range(len(actual) + 1))
    for index, left in enumerate(expected, 1):
        current = [index]
        for column, right in enumerate(actual, 1):
            current.append(min(current[-1] + 1, previous[column] + 1,
                               previous[column - 1] + (left != right)))
        previous = current
    return previous[-1] / max(1, len(expected))


def calibration_report(observations, expected_text, locale):
    expected = words(expected_text)[:12]
    if len(expected) != 12:
        raise ValueError("Calibration needs twelve known source words")
    rows = observations.get("recordings", [])
    if {row.get("id") for row in rows} != {"clip_a", "clip_b"} or len(rows) != 2:
        raise ValueError("Need exactly the blinded normal and half-speed controls")
    checks = []
    for row in rows:
        assessment = row.get("assessment", {})
        heard = words(assessment.get("heardWords", ""))[:12]
        error = word_error_rate(expected, heard)
        pace = assessment.get("pace")
        allowed = {"comfortable", "fast"} if row["id"] == "clip_a" else {"slow"}
        valid = row.get("status") == "model-observation-requires-calibration-and-editor-audit"
        passed = valid and row.get("locale") == locale and len(heard) >= 8 and error <= 0.2 and pace in allowed
        checks.append({"id": row["id"], "passed": passed, "prefixWordErrorRate": error,
                       "heardPrefix": heard, "reportedPace": pace, "expectedPace": sorted(allowed)})
    return {"schemaVersion": 1, "passed": all(row["passed"] for row in checks), "locale": locale,
            "method": "blinded-transcription-and-half-speed-control", "checks": checks,
            "humanListening": False, "narratorApproved": False,
            "limits": "Does not validate accent, long-form consistency or release readiness."}


def quality_control_report(observations, expected_text, locale):
    rows = observations.get("recordings", [])
    if {row.get("id") for row in rows} != {"clip_a", "clip_b"} or len(rows) != 2:
        raise ValueError("Need the clean and deliberately degraded recording")
    clean = next(row for row in rows if row["id"] == "clip_a")
    degraded = next(row for row in rows if row["id"] == "clip_b")
    expected = words(expected_text)[:12]
    heard = words(clean.get("assessment", {}).get("heardWords", ""))[:12]
    error = word_error_rate(expected, heard)
    clean_score = clean.get("assessment", {}).get("naturalness", 0)
    degraded_score = degraded.get("assessment", {}).get("naturalness", 5)
    valid = all(row.get("locale") == locale and row.get("status") ==
                "model-observation-requires-calibration-and-editor-audit" for row in rows)
    passed = valid and len(expected) == 12 and len(heard) >= 8 and error <= 0.2 and clean_score >= 4 and degraded_score <= 3 and clean_score - degraded_score >= 2
    return {"schemaVersion": 1, "passed": passed, "locale": locale,
            "method": "blinded-clean-versus-known-distortion-control", "prefixWordErrorRate": error,
            "cleanNaturalness": clean_score, "degradedNaturalness": degraded_score,
            "humanListening": False, "narratorApproved": False, "regionalAccentValidated": False,
            "limits": "Only calibrates broad artifact sensitivity. Does not validate accents or long-form consistency."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observation", type=Path, required=True)
    parser.add_argument("--expected-source", type=Path, required=True)
    parser.add_argument("--locale", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--storage-mount", type=Path, required=True)
    parser.add_argument("--control", choices=["tempo", "degraded"], default="tempo")
    args = parser.parse_args()
    if not os.path.ismount(args.storage_mount) or not args.output.resolve().is_relative_to(args.storage_mount.resolve()):
        raise SystemExit("NAS output unavailable; no local fallback")
    source = args.expected_source.read_bytes()
    expected = json.loads(source)[args.locale]
    observations = json.loads(args.observation.read_text())
    evaluate = calibration_report if args.control == "tempo" else quality_control_report
    result = evaluate(observations, expected, args.locale)
    result["observation"] = str(args.observation.resolve())
    result["expectedSourceSHA256"] = hashlib.sha256(source).hexdigest()
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(json.dumps({"passed": result["passed"], "report": str(args.output)}))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
