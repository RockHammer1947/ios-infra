"""Compare competing German spellings against an offline acoustic CTC model."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import unicodedata

from german_audio_contrast import MIN_MARGIN_NATS, classify
from independent_qwen_asr import NAS, read_clip
from package_reading import file_sha256
from segmented_audio_audit import write_json


def encode(text, vocab):
    """Keep word delimiters and German characters; never silently drop an unknown letter."""
    if not isinstance(text, str):
        raise ValueError("CTC hypothesis must be text")
    chars = []
    for ch in unicodedata.normalize("NFC", text).upper():
        if ch.isalpha() or ch.isnumeric() or ch in ("'", "-"):
            chars.append(ch)
        elif ch == "’":
            chars.append("'")
        elif ch.isspace() or unicodedata.category(ch).startswith("P"):
            chars.append(" ")
        else:
            raise ValueError("Unsupported CTC hypothesis character")
    normalized = "|".join("".join(chars).split())
    if not normalized or any(ch not in vocab for ch in normalized):
        raise ValueError("CTC hypothesis contains unknown or no characters")
    return [vocab[ch] for ch in normalized]


def greedy_decode(tokens, vocab, blank):
    inverse = {value: token for token, value in vocab.items()}
    collapsed = [value for index, value in enumerate(tokens)
                 if value != blank and (index == 0 or tokens[index - 1] != value)]
    return "".join(inverse[value] for value in collapsed).replace("|", " ").strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("model", "request", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    model_path = args.model.resolve(strict=True)
    if not NAS.is_mount() or NAS not in output.parents or output.exists():
        raise ValueError("A fresh NAS output is required")
    if not (model_path / "pytorch_model.bin").is_file():
        raise ValueError("Pinned local CTC weights required")
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        os.environ[key] = "1"
    spec = json.loads(args.request.read_bytes())["spec"]
    cases = spec["payload"]["cases"]
    if not isinstance(cases, list) or not 1 <= len(cases) <= 6:
        raise ValueError("Use a small calibrated contrast set")
    vocab = json.loads((model_path / "vocab.json").read_bytes())

    import numpy as np
    import torch
    from torch.nn import functional as F
    from transformers import Wav2Vec2ForCTC

    torch.set_num_threads(6)
    model, loading = Wav2Vec2ForCTC.from_pretrained(
        str(model_path), local_files_only=True, weights_only=True, output_loading_info=True,
    )
    if any(loading.get(key) for key in ("missing_keys", "mismatched_keys", "error_msgs")):
        raise ValueError("CTC model did not load the complete pinned weights")
    model.eval()
    blank = vocab["<pad>"]
    if model.config.pad_token_id != blank or model.config.vocab_size != len(vocab):
        raise ValueError("CTC blank or vocabulary does not match the pinned checkpoint")

    hashes, rows = {}, []
    with torch.inference_mode():
        for case in cases:
            hypotheses = [encode(case[key], vocab) for key in ("source", "alternative")]
            if hypotheses[0] == hypotheses[1]:
                raise ValueError("Alternatives must be distinct in the actual CTC vocabulary")
            scores = {}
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
                    raise ValueError("Contrast audio must not exceed 30 seconds")
                raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "s16le", "-ar", str(rate),
                                      "-ac", "1", "-i", "pipe:0", "-ar", "16000", "-f", "f32le", "pipe:1"],
                                     input=pcm, capture_output=True, check=True).stdout
                wav = np.frombuffer(raw, dtype="<f4").copy()
                wav = (wav - wav.mean()) / np.sqrt(wav.var() + 1e-7)
                logits = model(torch.from_numpy(wav)[None]).logits[0]
                logp = logits.float().log_softmax(-1)[:, None, :]
                likelihood = [-F.ctc_loss(logp, torch.tensor(target, dtype=torch.long),
                                          [len(logits)], [len(target)], blank=blank,
                                          reduction="sum", zero_infinity=False).item()
                              for target in hypotheses]
                if not all(map(math.isfinite, likelihood)):
                    raise ValueError("Non-finite CTC hypothesis likelihood")
                scores[role] = {"sourceSHA256": hashes[source], "sourceFrames": [start, end],
                                "pcmSHA256": hashlib.sha256(pcm).hexdigest(),
                                "sourceLogP": likelihood[0], "alternativeLogP": likelihood[1],
                                "marginNats": likelihood[0] - likelihood[1],
                                "greedyWithoutLM": greedy_decode(logits.argmax(-1).tolist(), vocab, blank)}
            positive, negative = scores["positive"], scores["negative"]
            if positive["pcmSHA256"] == negative["pcmSHA256"]:
                raise ValueError("Contrast controls must be different audio")
            p, n = positive["marginNats"], negative["marginNats"]
            rows.append({"id": case["id"], "calibrated": classify(p, n, 0) != "uncalibrated", "clips": scores,
                         "candidateDecisions": {key: classify(p, n, row["marginNats"])
                                                for key, row in scores.items() if key not in ("positive", "negative")}})
            print(json.dumps({"case": case["id"], "positiveMargin": p, "negativeMargin": n}), flush=True)
    write_json(output, {"schemaVersion": 1, "offline": True, "method": "german-wav2vec2-ctc-acoustic-no-language-model",
                        "expectedTextProvidedToScorer": True, "minimumMarginNats": MIN_MARGIN_NATS,
                        "model": str(model_path), "cases": rows, "perceptualAcceptanceEstablished": False,
                        "timelineApproved": False, "readyForApp": False})


if __name__ == "__main__":
    main()
