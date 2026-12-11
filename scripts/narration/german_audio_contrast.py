"""Offline forced-choice comparison, calibrated on explicit positive/negative audio."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess

from independent_qwen_asr import NAS, read_clip
from package_reading import file_sha256
from segmented_audio_audit import write_json


MIN_MARGIN_NATS = 1.0


def classify(positive_margin, negative_margin, candidate_margin):
    if not all(math.isfinite(value) for value in (positive_margin, negative_margin, candidate_margin)):
        raise ValueError("Finite calibrated contrasts required")
    if positive_margin < MIN_MARGIN_NATS or negative_margin > -MIN_MARGIN_NATS:
        return "uncalibrated"
    if candidate_margin >= MIN_MARGIN_NATS:
        return "supports-source-phrase"
    if candidate_margin <= -MIN_MARGIN_NATS:
        return "supports-alternative-phrase"
    return "indeterminate"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("model", "request", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if not NAS.is_mount() or NAS not in output.parents or output.exists():
        raise ValueError("A fresh NAS output is required")
    if os.environ.get("LOCAL_MODEL_SESSION_TARGET") != "h3":
        raise ValueError("Use the shared managed GPU queue")
    model_path = args.model.resolve(strict=True)
    if not (model_path / "weights.safetensors").is_file():
        raise ValueError("Use an installed, pinned Whisper checkpoint")
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        os.environ[key] = "1"
    spec = json.loads(args.request.read_bytes())["spec"]
    cases = spec["payload"]["cases"]
    if not isinstance(cases, list) or not 1 <= len(cases) <= 6:
        raise ValueError("Use a small calibrated contrast set")

    import mlx.core as mx
    from mlx_whisper.audio import log_mel_spectrogram, pad_or_trim
    from mlx_whisper.load_models import load_model
    from mlx_whisper.tokenizer import get_tokenizer
    import numpy as np

    model = load_model(str(model_path), dtype=mx.float16)
    tokenizer = get_tokenizer(model.is_multilingual, num_languages=model.num_languages,
                              language="de", task="transcribe")
    prefix = [*tokenizer.sot_sequence, tokenizer.no_timestamps]

    def tokens(text):
        result = prefix + tokenizer.encode(" " + text) + [tokenizer.eot]
        if not len(prefix) + 2 <= len(result) <= min(model.dims.n_text_ctx, 256):
            raise ValueError("Each competing German reading must fit the model context")
        return result

    def log_likelihood(sequence, audio_features):
        inputs = mx.array([sequence[:-1]])
        logits = model.logits(inputs, audio_features)[0].astype(mx.float32)
        targets = mx.array(sequence[1:])
        selected = mx.take_along_axis(logits, targets[:, None], axis=-1).squeeze(-1)
        return float((selected - mx.logsumexp(logits, axis=-1))[len(prefix) - 1:].sum().item())

    hashes = {}
    rows = []
    for case in cases:
        if case["source"] == case["alternative"]:
            raise ValueError("A contrast must contain two distinct hypotheses")
        candidates = [tokens(case[key]) for key in ("source", "alternative")]
        scored = {}
        for role, clip in case["clips"].items():
            source = Path(spec["assets"][clip["asset"]]).resolve(strict=True)
            if NAS not in source.parents:
                raise ValueError("Use only pinned NAS audio")
            if source not in hashes:
                hashes[source] = file_sha256(source)
            if hashes[source] != clip["sha256"]:
                raise ValueError("Audio digest does not match the contrast request")
            start = clip.get("startFrame", 0)
            rate, end, pcm = read_clip(source, start, clip.get("endFrame"))
            if end - start > 30 * rate:
                raise ValueError("A contrast must fit a Whisper window")
            raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "s16le", "-ar", str(rate),
                                  "-ac", "1", "-i", "pipe:0", "-ar", "16000", "-f", "f32le", "pipe:1"],
                                 input=pcm, capture_output=True, check=True).stdout
            waveform = np.frombuffer(raw, dtype="<f4")
            mel = log_mel_spectrogram(pad_or_trim(mx.array(waveform), 480000), n_mels=model.dims.n_mels)
            audio_features = model.embed_audio(mel[None].astype(mx.float16))
            scores = [log_likelihood(sequence, audio_features) for sequence in candidates]
            if not all(map(math.isfinite, scores)):
                raise ValueError("Non-finite model evidence")
            scored[role] = {"sourceSHA256": hashes[source], "sourceFrames": [start, end],
                            "pcmSHA256": hashlib.sha256(pcm).hexdigest(), "sourceLogP": scores[0],
                            "alternativeLogP": scores[1], "marginNats": scores[0] - scores[1]}
        positive = scored["positive"]["marginNats"]
        negative = scored["negative"]["marginNats"]
        if scored["positive"]["pcmSHA256"] == scored["negative"]["pcmSHA256"]:
            raise ValueError("Positive and negative controls must be different audio")
        rows.append({"id": case["id"], "source": case["source"], "alternative": case["alternative"],
                     "calibrated": classify(positive, negative, 0) != "uncalibrated", "clips": scored,
                     "candidateDecisions": {key: classify(positive, negative, value["marginNats"])
                                            for key, value in scored.items() if key not in ("positive", "negative")}})
        print(json.dumps({"case": case["id"], "positiveMargin": positive, "negativeMargin": negative}), flush=True)
    write_json(output, {"schemaVersion": 1, "offline": True, "method": "whisper-pinned-paired-hypothesis-log-likelihood",
                        "expectedTextProvidedToScorer": True, "minimumMarginNats": MIN_MARGIN_NATS,
                        "model": str(model_path), "cases": rows, "independentTranscription": False,
                        "perceptualAcceptanceEstablished": False, "timelineApproved": False, "readyForApp": False})


if __name__ == "__main__":
    main()
