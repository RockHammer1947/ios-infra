#!/usr/bin/env python3
"""Offline UTMOSv2 screening, with a known-distortion control and pinned assets.

This is a technical naturalness prediction, not a human listening verdict or a
regional-pronunciation certificate. All neural work requires the shared session.
"""

import argparse
from contextlib import ExitStack
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
from unittest.mock import patch
import wave


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        while block := handle.read(1_048_576):
            digest.update(block)
    return digest.hexdigest()


def calibration(scores):
    clean, degraded = scores.get("clean"), scores.get("degraded")
    valid = all(isinstance(score, (int, float)) and math.isfinite(score)
                and 1 <= score <= 5 for score in (clean, degraded))
    passed = valid and clean >= 3.5 and degraded <= 3 and clean - degraded >= 1
    return {"passed": passed, "clean": clean, "degraded": degraded,
            "minimumDifference": 1, "minimumClean": 3.5, "maximumDegraded": 3,
            "narratorApproved": False, "regionalAccentValidated": False,
            "scope": "Known gross-distortion sensitivity only; not cross-language calibration."}


def validate_runtime(config, output, mounted=os.path.ismount):
    mount = Path(config["storage_mount"]).resolve()
    if not mounted(mount) or not Path(output).resolve().is_relative_to(mount):
        raise ValueError("Mounted NAS output required; no local fallback")
    model = Path(config["model_path"]).resolve()
    source = Path(config["source_path"]).resolve()
    extractor = Path(config["extractor_path"]).resolve()
    dependencies = [model, source / "utmosv2", extractor / "config.json", extractor / "preprocessor_config.json"]
    if any(not path.exists() or not path.is_relative_to(mount) for path in dependencies) or model.stat().st_size == 0:
        raise ValueError("Pinned local model, source and extractor configuration are required on the NAS")


def queued_spec(request):
    spec = request.get("spec")
    if not isinstance(spec, dict) or spec.get("provider") != "changdao-narration-mos-v1":
        raise ValueError("Use the registered quality provider's managed queue envelope")
    samples = spec.get("payload", {}).get("samples", [])
    assets = spec.get("assets", {})
    if not 1 <= len(samples) <= 24 or len({sample["id"] for sample in samples}) != len(samples) \
            or any(sample.get("asset") not in assets for sample in samples):
        raise ValueError("Need 1–24 unique samples with pinned queue assets")
    return spec


def create_offline_model(config):
    """Cold-initialize the published architecture, then strictly load ALL weights.

    The official constructor otherwise downloads redundant ImageNet/Wav2Vec2
    weights, although both extractors are already in the complete checkpoint.
    Scoped initializer patches avoid those downloads, without changing layers,
    features, prediction parameters or the upstream checkout.
    """
    import timm
    import torch
    from transformers import Wav2Vec2Config, Wav2Vec2FeatureExtractor, Wav2Vec2Model
    import utmosv2
    import utmosv2.model.ssl as ssl

    extractor = Path(config["extractor_path"])
    feature_config = json.loads((extractor / "preprocessor_config.json").read_text())
    model_config = Wav2Vec2Config(**json.loads((extractor / "config.json").read_text()))
    original_timm_create = timm.create_model

    def cold_backbone(name, **kwargs):
        if name != "tf_efficientnetv2_s.in21k_ft_in1k":
            raise ValueError("Unexpected image backbone")
        kwargs["pretrained"] = False
        return original_timm_create(name, **kwargs)

    def cold_ssl(name, *args, **kwargs):
        if name != "facebook/wav2vec2-base" or args or kwargs:
            raise ValueError("Unexpected speech backbone")
        return Wav2Vec2Model(model_config)

    def local_features(name, *args, **kwargs):
        if name != "facebook/wav2vec2-base" or args or kwargs:
            raise ValueError("Unexpected feature extractor")
        return Wav2Vec2FeatureExtractor(**feature_config)

    with ExitStack() as stack:
        stack.enter_context(patch.object(timm, "create_model", side_effect=cold_backbone))
        stack.enter_context(patch.object(ssl.AutoModel, "from_pretrained", side_effect=cold_ssl))
        stack.enter_context(patch.object(ssl.AutoFeatureExtractor, "from_pretrained", side_effect=local_features))
        model = utmosv2.create_model(pretrained=False, config="fusion_stage3", device="cpu")
    state = torch.load(config["model_path"], map_location="cpu", weights_only=True, mmap=True)
    model.load_state_dict(state, strict=True)
    model.eval().to("cpu")
    del state
    return model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    validate_runtime(config, args.output)
    if os.environ.get("LOCAL_MODEL_SESSION_TARGET") != "h3":
        raise SystemExit("Use the managed shared inference session; CPU scoring also takes the lock")
    source = Path(config["source_path"])
    revision = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "-C", str(source), "status", "--porcelain"], text=True).strip()
    if revision != config["source_revision"] or dirty:
        raise SystemExit("Upstream source does not match the reviewed clean revision")
    if sha256(config["model_path"]) != config["model_sha256"]:
        raise SystemExit("Quality model checksum mismatch")
    for name, expected in config["extractor_sha256"].items():
        if sha256(Path(config["extractor_path"]) / name) != expected:
            raise SystemExit("Extractor configuration checksum mismatch")
    request = queued_spec(json.loads(args.request.read_text()))
    samples = request["payload"]["samples"]
    if not 1 <= len(samples) <= 24 or len({sample["id"] for sample in samples}) != len(samples):
        raise SystemExit("Need 1–24 uniquely identified samples")
    mount = Path(config["storage_mount"]).resolve()
    recordings = []
    for sample in samples:
        audio = Path(request["assets"][sample["asset"]]).resolve()
        if not audio.is_relative_to(mount) or audio.suffix.lower() != ".wav":
            raise SystemExit("Audio must be an existing NAS WAV")
        with wave.open(str(audio), "rb") as handle:
            duration = handle.getnframes() / handle.getframerate()
            if handle.getnchannels() != 1 or not 1 <= duration <= 180:
                raise SystemExit("Use mono samples between 1 and 180 seconds")
        recordings.append((sample, audio, duration))
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        os.environ[key] = "1"
    os.environ["HF_HOME"] = str(mount / "agents/changdao-multilingual-20261105/model-cache/huggingface")
    os.environ["XDG_CACHE_HOME"] = str(mount / "agents/changdao-multilingual-20261105/model-cache")
    os.environ["NUMBA_CACHE_DIR"] = str(mount / "agents/changdao-multilingual-20261105/model-cache/numba")
    sys.path.insert(0, str(source))
    import numpy as np
    import torch
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    model = create_offline_model(config)
    rows, controls = [], {}
    for index, (sample, audio, duration) in enumerate(recordings, 1):
        predictions = []
        for repetition in range(5):
            seed = 42 + repetition
            random.seed(seed)
            np.random.seed(seed)
            torch.manual_seed(seed)
            score = float(model.predict(input_path=audio, device="cpu", batch_size=1,
                                       num_workers=0, num_repetitions=1, verbose=False))
            if not math.isfinite(score):
                raise ValueError("Non-finite quality prediction")
            predictions.append(score)
        score = statistics.mean(predictions)
        role = sample.get("control")
        if role is not None:
            if role not in ("clean", "degraded") or role in controls:
                raise ValueError("Ambiguous control identity")
            controls[role] = score
        rows.append({"id": sample["id"], "audio": str(audio), "sha256": sha256(audio),
                     "duration": duration, "predictedMOS": score, "predictions": predictions,
                     "standardDeviation": statistics.pstdev(predictions)})
        print(json.dumps({"sample": sample["id"], "completed": index, "total": len(recordings),
                          "predictedMOS": score}), flush=True)
    result = {"schemaVersion": 1, "method": "UTMOSv2-fusion-stage3-fold0-five-seeded-crops",
              "sourceRevision": revision, "modelRevision": config["model_revision"],
              "modelSHA256": config["model_sha256"], "device": "cpu", "offline": True,
              "calibration": calibration(controls), "recordings": rows, "humanListening": False,
              "narratorApproved": False, "regionalAccentValidated": False,
              "limits": ["Single fold is a technical screen, not the five-fold paper ensemble.",
                         "MOS predictions do not establish native pronunciation, regional accent, semantic fidelity or long-form consistency.",
                         "Random crops do not inspect every word; independent full ASR and passage checks remain required."]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


if __name__ == "__main__":
    main()
