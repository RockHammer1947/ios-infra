#!/usr/bin/env python3
"""Bounded local A/B observations and a separate blinded control evaluation.

A passing calibration covers coarse distortion and order/tie sensitivity only.
It never establishes a native accent, human listening or narrator approval.
"""

import argparse
import gc
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import time
import wave

from assess_recordings import analysis_generation_options, prepare_text_analysis_model
from calibrate_listening import word_error_rate, words


LOCALES = {"de-DE": "German", "fr-FR": "French", "es-ES": "Spanish",
           "it-IT": "Italian", "pt-PT": "Portuguese", "pt-BR": "Portuguese"}
VALID_STATUS = "model-comparison-requires-calibration"


def comparison_prompt(locale):
    if locale not in LOCALES:
        raise ValueError("Unsupported comparison language")
    return (
        "Listen to both speech recordings: the first is A and the second is B. "
        f"The intended language is {LOCALES[locale]}. "
        "Compare their actual audible clarity, distortion and phrasing. "
        "Do not guess a model, speaker identity or recording source. "
        "Transcribe the first twelve words heard in each recording, without inventing words "
        "if they are unintelligible. Give specific audible observations for each. "
        "Choose preferred A or B only for an audible advantage. Choose tie when there is no "
        "audible difference, or uncertain when you cannot compare reliably. "
        "Intelligible words alone do not mean that speech is undistorted. "
        "Return only one JSON object with exactly A, B, preferred and reason. "
        "A and B each have exactly heardWords and observations, both strings. "
        "preferred is A, B, tie or uncertain. reason describes the audible comparison. "
        "Do not assign numerical scores or output chat markers."
    )


def parse_comparison(raw):
    text = raw.split("</think>")[-1]
    start = text.find("{")
    if start < 0:
        raise ValueError("No structured comparison")
    result, _ = json.JSONDecoder().raw_decode(text[start:])
    if not isinstance(result, dict) or set(result) != {"A", "B", "preferred", "reason"}:
        raise ValueError("Comparison fields changed")
    if result["preferred"] not in {"A", "B", "tie", "uncertain"}:
        raise ValueError("Invalid preference")
    for label in ("A", "B"):
        row = result[label]
        if not isinstance(row, dict) or set(row) != {"heardWords", "observations"}:
            raise ValueError("Both recordings need speech evidence and observations")
        for value in row.values():
            if not isinstance(value, str) or not value.strip() or len(value) > 8192:
                raise ValueError("Empty or unbounded acoustic evidence")
    if not isinstance(result["reason"], str) or not result["reason"].strip():
        raise ValueError("Missing audible comparison reason")
    return result


def inspect_audio(path, storage_mount):
    path, mount = Path(path).resolve(strict=True), Path(storage_mount).resolve(strict=True)
    if not path.is_relative_to(mount) or not path.is_file() or path.suffix.lower() != ".wav":
        raise ValueError("Comparison audio must remain on the NAS")
    if path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError("Comparison audio exceeds its bounded input size")
    with wave.open(str(path), "rb") as source:
        rate, frames = source.getframerate(), source.getnframes()
        if source.getnchannels() != 1 or source.getsampwidth() != 2 \
                or source.getcomptype() != "NONE" or rate not in {16000, 24000, 48000} \
                or not 0.5 <= frames / rate <= 30:
            raise ValueError("Expected bounded mono PCM16 comparison audio")
        pcm = source.readframes(frames + 1)
    if len(pcm) != frames * 2 or not any(abs(sample[0]) >= 8 for sample in struct.iter_unpack("<h", pcm)):
        raise ValueError("Truncated or silent comparison audio")
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "pcmSHA256": hashlib.sha256(pcm).hexdigest(), "sampleRate": rate,
            "frames": frames, "durationSeconds": frames / rate}


def calibration_report(observations, controls, expected_text):
    locale, clean, degraded = (controls.get(k) for k in ("locale", "cleanAsset", "degradedAsset"))
    if locale not in LOCALES or not isinstance(clean, str) or not isinstance(degraded, str) or clean == degraded:
        raise ValueError("Invalid independent control identities")
    digests, cases = controls.get("assetDigests", {}), controls.get("cases", [])
    if set(digests) != {clean, degraded}:
        raise ValueError("Control source digests missing")
    for value in digests.values():
        if not isinstance(value, dict) or set(value) != {"sha256", "pcmSHA256"} \
                or any(not isinstance(v, str) or not re.fullmatch(r"[0-9a-f]{64}", v) for v in value.values()):
            raise ValueError("Invalid control digests")
    if digests[clean]["pcmSHA256"] == digests[degraded]["pcmSHA256"]:
        raise ValueError("The distortion control must have different PCM")
    if len(cases) != 4 or len({c["id"] for c in cases}) != 4 \
            or {tuple(c["assets"]) for c in cases} != {(clean, degraded), (degraded, clean), (clean, clean), (degraded, degraded)}:
        raise ValueError("Need both source orders and both identical-audio controls")
    rows = observations.get("comparisons", [])
    if len(rows) != 4 or {r["id"] for r in rows} != {c["id"] for c in cases}:
        raise ValueError("Missing or replayed control observations")
    expected = words(expected_text)[:12]
    if len(expected) != 12:
        raise ValueError("Need twelve independent source words")
    by_id = {r["id"]: r for r in rows}
    checks = []
    for case in cases:
        row, pair = by_id[case["id"]], case["assets"]
        if row.get("locale") != locale or row.get("assetKeys") != pair \
                or row.get("audioDigests") != [digests[a] for a in pair]:
            raise ValueError("Observation audio identities do not match the controls")
        preferred = "tie" if pair[0] == pair[1] else "A" if pair[0] == clean else "B"
        assessment = row.get("assessment", {})
        valid = row.get("status") == VALID_STATUS
        try:
            assessment = parse_comparison(json.dumps(assessment))
        except (ValueError, TypeError):
            valid = False
        clean_words = []
        for label, key in zip(("A", "B"), pair):
            if key == clean:
                heard = words(assessment.get(label, {}).get("heardWords", ""))[:12]
                error = word_error_rate(expected, heard)
                clean_words.append({"label": label, "heardPrefix": heard, "wordErrorRate": error,
                                    "passed": len(heard) >= 8 and error <= 0.2})
        passed = valid and assessment.get("preferred") == preferred and all(c["passed"] for c in clean_words)
        checks.append({"id": case["id"], "passed": passed, "expectedPreference": preferred,
                       "observedPreference": assessment.get("preferred"), "validObservation": valid,
                       "cleanPrefixChecks": clean_words})
    return {"schemaVersion": 1, "method": "blinded-swapped-and-identical-coarse-artifact-controls",
            "passed": all(c["passed"] for c in checks), "locale": locale, "checks": checks,
            "humanListening": False, "narratorApproved": False, "regionalAccentValidated": False,
            "limits": "Only coarse artifact, position-bias and tie sensitivity. Does not approve naturalness, accents or long-form speech."}


def validate_pairs(request):
    payload, assets = request.get("payload", {}), request.get("assets", {})
    if set(payload) != {"comparisons"} or not isinstance(assets, dict) or not assets:
        raise ValueError("Unexpected comparison request fields")
    pairs = payload["comparisons"]
    if not isinstance(pairs, list) or not 1 <= len(pairs) <= 12:
        raise ValueError("Expected one to twelve bounded comparisons")
    ids = set()
    for pair in pairs:
        if not isinstance(pair, dict) or set(pair) != {"id", "locale", "assets"} \
                or not isinstance(pair["id"], str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", pair["id"]) \
                or pair["id"] in ids or pair["locale"] not in LOCALES \
                or not isinstance(pair["assets"], list) or len(pair["assets"]) != 2 \
                or any(not isinstance(k, str) or k not in assets for k in pair["assets"]):
            raise ValueError("Invalid bounded comparison identity")
        ids.add(pair["id"])
    return pairs


def write_json(path, value, exclusive=False):
    with path.open("x" if exclusive else "w", encoding="utf-8") as output:
        json.dump(value, output, ensure_ascii=False, indent=2)
        output.write("\n")


def observe(args):
    config = json.loads(args.config.read_bytes())
    mount = Path(config["storage_mount"]).resolve()
    if not os.path.ismount(mount) or not args.output.resolve().is_relative_to(mount):
        raise ValueError("NAS unavailable; no local input/output fallback")
    if args.output.exists() or os.environ.get("LOCAL_MODEL_SESSION_TARGET") != "h3":
        raise ValueError("Use a new output through the managed GPU queue")
    request = json.loads(args.request.read_bytes())["spec"]
    pairs = validate_pairs(request)
    assets = {k: inspect_audio(v, mount) for k, v in request["assets"].items()}
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    from mlx_vlm import load, generate
    from mlx_vlm.prompt_utils import apply_chat_template
    import mlx.core as mx
    model, processor = load(config["model_path"], trust_remote_code=False)
    prepare_text_analysis_model(model)
    if not getattr(processor, "supports_multiple_audio", False):
        raise ValueError("Processor would silently drop the second recording")
    gc.collect(); mx.clear_cache()
    generation = analysis_generation_options()
    write_json(args.output.with_name("runtime-audit.json"), {
        "speechOutputDisabled": True, "multipleAudioSupported": True,
        "activeMemoryBytes": mx.get_active_memory(), "generation": generation,
        "model": config["model_path"], "modelRevision": config["revision"],
        "protectionOverrides": False}, exclusive=True)
    report = {"schemaVersion": 1, "humanListening": False, "narratorApproved": False,
              "comparisons": []}
    print(json.dumps({"phase": "pairwise-ready", "pairs": len(pairs)}), flush=True)
    for pair in pairs:
        prompt = comparison_prompt(pair["locale"])
        formatted = apply_chat_template(processor, model.config, prompt, num_audios=2)
        stem = args.output.with_name(pair["id"])
        with stem.with_suffix(".prompt.txt").open("x") as output:
            output.write(formatted)
        audio = [assets[k]["path"] for k in pair["assets"]]
        started = time.monotonic()
        result = generate(model, processor, formatted, audio=audio, **generation)
        with stem.with_suffix(".raw.txt").open("x") as output:
            output.write(result.text + "\n")
        try:
            assessment = parse_comparison(result.text)
            if result.finish_reason == "length":
                raise ValueError("Truncated comparison")
            status = VALID_STATUS
        except (ValueError, TypeError, KeyError) as error:
            assessment, status = {"error": str(error)}, "invalid-model-comparison"
        report["comparisons"].append({
            "id": pair["id"], "locale": pair["locale"], "assetKeys": pair["assets"],
            "audioDigests": [{k: assets[a][k] for k in ("sha256", "pcmSHA256")} for a in pair["assets"]],
            "audioFacts": [assets[a] for a in pair["assets"]],
            "promptSHA256": hashlib.sha256(formatted.encode()).hexdigest(),
            "status": status, "assessment": assessment, "finishReason": result.finish_reason,
            "seconds": time.monotonic() - started, "peakMemoryGB": result.peak_memory,
            "promptTokens": result.prompt_tokens, "generationTokens": result.generation_tokens})
        write_json(args.output, report)
        print(json.dumps({"id": pair["id"], "status": status, "seconds": report["comparisons"][-1]["seconds"]}), flush=True)
        gc.collect(); mx.clear_cache()
    if any(row["status"] != VALID_STATUS for row in report["comparisons"]):
        raise SystemExit("Invalid comparisons retained; no calibration or narrator approval")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    observer = commands.add_parser("observe")
    for flag in ("config", "request", "output"):
        observer.add_argument("--" + flag, type=Path, required=True)
    calibrator = commands.add_parser("calibrate")
    for flag in ("observation", "controls", "expected-source", "output", "storage-mount"):
        calibrator.add_argument("--" + flag, type=Path, required=True)
    args = parser.parse_args()
    if args.command == "observe":
        observe(args)
    else:
        mount = args.storage_mount.resolve()
        if not os.path.ismount(mount) or not args.output.resolve().is_relative_to(mount):
            raise ValueError("Calibration output must remain on the mounted NAS")
        controls = json.loads(args.controls.read_bytes())
        source = args.expected_source.read_bytes()
        source_hash = hashlib.sha256(source).hexdigest()
        if controls.get("expectedSourceSHA256") != source_hash:
            raise ValueError("Independent expected source has changed")
        result = calibration_report(json.loads(args.observation.read_bytes()), controls,
                                    json.loads(source)[controls["locale"]])
        result.update({"observation": str(args.observation.resolve()),
                       "observationSHA256": hashlib.sha256(args.observation.read_bytes()).hexdigest(),
                       "controlsSHA256": hashlib.sha256(args.controls.read_bytes()).hexdigest(),
                       "expectedSourceSHA256": source_hash})
        write_json(args.output, result, exclusive=True)
        print(json.dumps({"passed": result["passed"], "report": str(args.output)}))
        if not result["passed"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
