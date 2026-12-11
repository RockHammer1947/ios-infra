#!/usr/bin/env python3
"""Speech-signal-only observations with separate three-language artifact controls.

This protocol is distinct from the retained failed thematic-preference trial.
It does not certify naturalness, regional accents or a production narrator.
"""
import argparse
import copy
import gc
import hashlib
import json
import os
from pathlib import Path
import re
import time

from assess_recordings import analysis_generation_options, prepare_text_analysis_model
from pairwise_listening import (
    LOCALES, VALID_STATUS, calibration_report as base_calibration,
    inspect_audio, validate_pairs, write_json,
)


SIGNAL_STATUS = "model-speech-signal-comparison-requires-calibration"
CATEGORIES = {
    "backgroundNoise": {"none", "slight", "obvious", "uncertain"},
    "distortion": {"none", "slight", "obvious", "uncertain"},
    "timing": {"continuous", "broken", "uncertain"},
}


def signal_prompt(locale):
    if locale not in LOCALES:
        raise ValueError("Unsupported speech language")
    return (
        "Listen to two spoken recordings, first A and then B. "
        f"The speech language is {LOCALES[locale]}. "
        "Judge interference with the speech signal, not whether background sounds fit the subject. "
        "Unwanted noise is a defect even when it resembles water, music or ambience relevant to the words. "
        "Do not reward atmosphere, emotion, subject matter, speaker identity or a recording's source. "
        "For each recording transcribe the first twelve words actually heard, without inventing words. "
        "Report backgroundNoise and distortion as none, slight, obvious or uncertain; "
        "report timing as continuous, broken or uncertain. Describe specific audible evidence. "
        "Choose A or B only for less interference or more continuous intelligible speech. "
        "Choose tie if there is no audible difference, and uncertain if you cannot judge reliably. "
        "An intelligible transcript alone does not prove an undistorted signal. "
        "Return only JSON with exactly A, B, preferred and reason. A and B each contain exactly "
        "heardWords, backgroundNoise, distortion, timing and observations. heardWords and observations "
        "are strings. preferred is A, B, tie or uncertain. reason is a short acoustic explanation. "
        "Do not give numerical scores or infer a national accent."
    )


def parse_signal_comparison(raw):
    text = raw.split("</think>")[-1]
    start = text.find("{")
    if start < 0:
        raise ValueError("No structured signal observation")
    value, _ = json.JSONDecoder().raw_decode(text[start:])
    if not isinstance(value, dict) or set(value) != {"A", "B", "preferred", "reason"}:
        raise ValueError("Unexpected signal observation fields")
    if value["preferred"] not in {"A", "B", "tie", "uncertain"}:
        raise ValueError("Invalid signal preference")
    if not isinstance(value["reason"], str) or not value["reason"].strip() or len(value["reason"]) > 8192:
        raise ValueError("Missing bounded acoustic reason")
    for label in ["A", "B"]:
        row = value[label]
        if not isinstance(row, dict) or set(row) != {"heardWords", "observations", *CATEGORIES}:
            raise ValueError("Missing or unexpected signal evidence")
        for key in ["heardWords", "observations"]:
            if not isinstance(row[key], str) or not row[key].strip() or len(row[key]) > 8192:
                raise ValueError("Empty or unbounded signal evidence")
        for key, allowed in CATEGORIES.items():
            if not isinstance(row[key], str) or row[key] not in allowed:
                raise ValueError("Invalid acoustic category")
    return value


def calibration_report(observations, controls, sources):
    groups = controls.get("groups", [])
    if type(controls.get("schemaVersion")) is not int or controls["schemaVersion"] != 1 \
            or not isinstance(groups, list) or len(groups) != 3:
        raise ValueError("Need three independent artifact control groups")
    if len({g["locale"] for g in groups}) != 3 \
            or {g["artifact"] for g in groups} != {"noise", "clipping", "timing"}:
        raise ValueError("Need distinct languages and three artifact types")
    clean_keys = [g["cleanAsset"] for g in groups]
    if len(set(clean_keys)) != 3 or set(sources) != set(clean_keys):
        raise ValueError("Independent control source identities missing")
    clean_pcm = [g["assetDigests"][g["cleanAsset"]]["pcmSHA256"] for g in groups]
    if len(set(clean_pcm)) != 3:
        raise ValueError("Control groups repeat the same source PCM")
    all_cases = [case for group in groups for case in group["cases"]]
    rows = observations.get("comparisons", [])
    if len(all_cases) != 12 or len({c["id"] for c in all_cases}) != 12 \
            or len(rows) != 12 or {r["id"] for r in rows} != {c["id"] for c in all_cases}:
        raise ValueError("Missing, duplicate or replayed signal cases")
    by_id = {row["id"]: row for row in rows}
    checks = []
    for group in groups:
        projected = []
        acoustic = {}
        for case in group["cases"]:
            row = copy.deepcopy(by_id[case["id"]])
            valid = row.get("status") == SIGNAL_STATUS
            try:
                assessment = parse_signal_comparison(json.dumps(row.get("assessment")))
            except (ValueError, TypeError):
                assessment, valid = {}, False
            labels = {}
            for label, key in zip(["A", "B"], case["assets"]):
                evidence = assessment.get(label, {})
                if key == group["cleanAsset"]:
                    good = evidence.get("backgroundNoise") in {"none", "slight"} \
                        and evidence.get("distortion") in {"none", "slight"} \
                        and evidence.get("timing") == "continuous"
                else:
                    category, expected = {"noise": ("backgroundNoise", "obvious"),
                        "clipping": ("distortion", "obvious"),
                        "timing": ("timing", "broken")}[group["artifact"]]
                    good = evidence.get(category) == expected
                labels[label] = {"categories": {key: evidence.get(key) for key in CATEGORIES},
                                 "passed": good}
            identical = case["assets"][0] == case["assets"][1]
            feature_tie = not identical or labels["A"]["categories"] == labels["B"]["categories"]
            acoustic[case["id"]] = {"labels": labels, "identicalFeatureAgreement": feature_tie,
                "passed": valid and feature_tie and all(item["passed"] for item in labels.values())}
            row["assessment"] = {"A": {k: assessment.get("A", {}).get(k, "") for k in ["heardWords", "observations"]},
                                  "B": {k: assessment.get("B", {}).get(k, "") for k in ["heardWords", "observations"]},
                                  "preferred": assessment.get("preferred", "uncertain"),
                                  "reason": assessment.get("reason", "Invalid observation")}
            row["status"] = VALID_STATUS if valid else "invalid-signal-observation"
            projected.append(row)
        baseline = base_calibration({"comparisons": projected}, group, sources[group["cleanAsset"]])
        for check in baseline["checks"]:
            detail = acoustic[check["id"]]
            checks.append({"id": check["id"], "locale": group["locale"],
                           "artifact": group["artifact"], "preferenceAndCleanWords": check,
                           "acousticChecks": detail, "passed": check["passed"] and detail["passed"]})
    return {"schemaVersion": 1, "method": "three-language-swapped-identical-speech-signal-controls-v1",
        "passed": all(row["passed"] for row in checks),
        "casesPassed": sum(row["passed"] for row in checks), "casesTotal": len(checks),
        "checks": checks, "humanListening": False, "narratorApproved": False,
        "naturalnessValidated": False, "regionalAccentValidated": False,
        "limits": "Only coarse unwanted noise, clipping, timing, position/tie sensitivity and recognized clean prefixes; not native accent or natural prosody acceptance."}


def observe(args):
    config = json.loads(args.config.read_bytes())
    mount = Path(config["storage_mount"]).resolve()
    if not os.path.ismount(mount) or not args.output.resolve().is_relative_to(mount):
        raise ValueError("Mounted NAS required; no local output fallback")
    if args.output.exists() or os.environ.get("LOCAL_MODEL_SESSION_TARGET") != "h3":
        raise ValueError("Use a new output through the managed inference queue")
    request = json.loads(args.request.read_bytes())["spec"]
    pairs = validate_pairs(request)
    assets = {key: inspect_audio(value, mount) for key, value in request["assets"].items()}
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    from mlx_vlm import load, generate
    from mlx_vlm.prompt_utils import apply_chat_template
    import mlx.core as mx
    model, processor = load(config["model_path"], trust_remote_code=False)
    prepare_text_analysis_model(model)
    if not getattr(processor, "supports_multiple_audio", False):
        raise ValueError("Processor cannot safely represent both audio inputs")
    gc.collect(); mx.clear_cache()
    generation = analysis_generation_options()
    write_json(args.output.with_name("runtime-audit.json"), {
        "speechOutputDisabled": True, "multipleAudioSupported": True,
        "generation": generation, "activeMemoryBytes": mx.get_active_memory(),
        "model": config["model_path"], "modelRevision": config["revision"],
        "protectionOverrides": False, "newProtocolDoesNotReplaceOldFailedResult": True}, exclusive=True)
    report = {"schemaVersion": 1, "humanListening": False, "narratorApproved": False,
              "naturalnessValidated": False, "regionalAccentValidated": False, "comparisons": []}
    print(json.dumps({"phase": "speech-signal-ready", "pairs": len(pairs)}), flush=True)
    for pair in pairs:
        prompt = signal_prompt(pair["locale"])
        formatted = apply_chat_template(processor, model.config, prompt, num_audios=2)
        stem = args.output.with_name(pair["id"])
        with stem.with_suffix(".prompt.txt").open("x") as output:
            output.write(formatted)
        started = time.monotonic()
        result = generate(model, processor, formatted,
                          audio=[assets[key]["path"] for key in pair["assets"]], **generation)
        with stem.with_suffix(".raw.txt").open("x") as output:
            output.write(result.text + "\n")
        try:
            assessment = parse_signal_comparison(result.text)
            if result.finish_reason == "length":
                raise ValueError("Truncated signal observation")
            status = SIGNAL_STATUS
        except (ValueError, TypeError, KeyError) as error:
            assessment, status = {"error": str(error)}, "invalid-signal-observation"
        report["comparisons"].append({"id": pair["id"], "locale": pair["locale"],
            "assetKeys": pair["assets"],
            "audioDigests": [{k: assets[key][k] for k in ["sha256", "pcmSHA256"]} for key in pair["assets"]],
            "status": status, "assessment": assessment,
            "promptSHA256": hashlib.sha256(formatted.encode()).hexdigest(),
            "seconds": time.monotonic() - started, "finishReason": result.finish_reason,
            "peakMemoryGB": result.peak_memory, "promptTokens": result.prompt_tokens,
            "generationTokens": result.generation_tokens})
        write_json(args.output, report)
        print(json.dumps({"id": pair["id"], "status": status,
                          "seconds": report["comparisons"][-1]["seconds"]}), flush=True)
        gc.collect(); mx.clear_cache()
    if any(row["status"] != SIGNAL_STATUS for row in report["comparisons"]):
        raise SystemExit("Invalid observations retained; not an acceptance")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    observer = commands.add_parser("observe")
    for name in ["config", "request", "output"]:
        observer.add_argument("--" + name, required=True, type=Path)
    calibrator = commands.add_parser("calibrate")
    for name in ["observation", "controls", "expected-sources", "output", "storage-mount"]:
        calibrator.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    if args.command == "observe":
        observe(args)
    else:
        mount = args.storage_mount.resolve()
        if not os.path.ismount(mount) or not args.output.resolve().is_relative_to(mount):
            raise ValueError("Calibration output must stay on the mounted NAS")
        controls = json.loads(args.controls.read_bytes())
        source = args.expected_sources.read_bytes()
        if hashlib.sha256(source).hexdigest() != controls.get("expectedSourcesSHA256"):
            raise ValueError("Independent sources have changed")
        report = calibration_report(json.loads(args.observation.read_bytes()), controls, json.loads(source))
        report.update({"observationSHA256": hashlib.sha256(args.observation.read_bytes()).hexdigest(),
                       "controlsSHA256": hashlib.sha256(args.controls.read_bytes()).hexdigest(),
                       "expectedSourcesSHA256": hashlib.sha256(source).hexdigest()})
        write_json(args.output, report, exclusive=True)
        print(json.dumps({"passed": report["passed"], "casesPassed": report["casesPassed"],
                          "casesTotal": report["casesTotal"], "output": str(args.output)}))
        return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
