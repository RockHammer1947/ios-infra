#!/usr/bin/env python3
"""Independent content/acoustic checks. These are not a human listening score."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import unicodedata


def words(text):
    normalized = unicodedata.normalize("NFKC", text).casefold().replace("’", "'")
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", normalized)


def edit_distance(left, right):
    previous = list(range(len(right) + 1))
    for i, a in enumerate(left, 1):
        current = [i]
        for j, b in enumerate(right, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + (a != b)))
        previous = current
    return previous[-1]


def validate_runtime(config, output, mounted=os.path.ismount):
    mount = Path(config["storage_mount"]).resolve()
    model = Path(config["model_path"]).resolve()
    if not mounted(mount) or not Path(output).resolve().is_relative_to(mount):
        raise ValueError("Fidelity reports require the mounted NAS; no local fallback")
    if not model.is_dir() or not (model / "config.json").is_file() or not any(
        (model / name).is_file() and (model / name).stat().st_size > 0
        for name in ("weights.safetensors", "weights.npz")
    ):
        raise ValueError("Pinned local ASR weights are missing; do not download automatically")
    return model


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    model_path = validate_runtime(config, args.output)
    if os.environ.get("LOCAL_MODEL_SESSION_TARGET") != "h3":
        raise SystemExit("Use the managed local GPU queue")
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    request = json.loads(args.request.read_text())
    spec = request["spec"]
    import mlx_whisper
    import numpy as np
    import soundfile as sf

    rows = []
    for sample in spec["payload"]["samples"]:
        path = Path(spec["assets"][sample["asset"]])
        metadata = json.loads(path.with_suffix(".narration.json").read_text())
        expected = " ".join(s["text"] for s in metadata["segments"])
        result = mlx_whisper.transcribe(
            str(path), path_or_hf_repo=str(model_path),
            language=metadata["locale"].split("-")[0], temperature=0,
            condition_on_previous_text=False, word_timestamps=True, verbose=False,
        )
        path.with_suffix(".asr.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        audio, sample_rate = sf.read(path, dtype="float32")
        reference = words(expected)
        actual = words(result["text"])
        duration = len(audio) / sample_rate
        rms = float(np.sqrt(np.mean(np.square(audio))))
        rows.append({
            "locale": metadata["locale"], "voice": metadata["voice"],
            "audio": str(path), "audioSHA256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "expected": expected, "transcript": result["text"],
            "wordErrorRate": edit_distance(reference, actual) / max(1, len(reference)),
            "duration": duration, "wordsPerMinute": len(reference) * 60 / duration,
            "rmsDBFS": float(20 * np.log10(max(rms, 1e-10))),
            "clippedFraction": float(np.mean(np.abs(audio) >= 0.999)),
            "subjectiveListening": "not-performed-by-this-ASR-check",
        })
        print(json.dumps({k: rows[-1][k] for k in ("locale", "voice", "wordErrorRate", "duration")}), flush=True)
    report = {
        "schemaVersion": 1, "assessment": "independent-ASR-and-acoustic-diagnostics",
        "warning": "ASR fidelity is not a naturalness or regional-accent listening verdict.",
        "model": str(model_path), "modelRevision": config.get("model_revision"), "offline": True,
        "samples": rows,
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
