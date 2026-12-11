"""Bounded, offline second-engine transcription of pinned PCM clips."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import wave


NAS = Path("/Volumes/local")
LANGUAGES = ("German", "French", "Spanish", "Italian", "Portuguese")


def read_clip(path, first, last):
    with wave.open(str(path), "rb") as wav:
        rate, frames = wav.getframerate(), wav.getnframes()
        last = frames if last is None else last
        if (wav.getnchannels(), wav.getsampwidth(), wav.getcomptype()) != (1, 2, "NONE") \
                or not 8000 <= rate <= 48000:
            raise ValueError("PCM16 mono WAV required")
        if type(first) is not int or type(last) is not int \
                or not 0 <= first < last <= frames or not .1 <= (last-first)/rate <= 60:
            raise ValueError("Invalid or oversized source clip")
        wav.setpos(first)
        audio = wav.readframes(last-first)
        if len(audio) != 2 * (last-first):
            raise ValueError("Source PCM is truncated")
    return rate, last, audio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--language", choices=LANGUAGES)
    args = parser.parse_args()
    if os.environ.get("LOCAL_MODEL_SESSION_TARGET") != "h3":
        raise ValueError("Use the shared managed GPU queue")
    if not NAS.is_mount() or not args.output.resolve().is_relative_to(NAS):
        raise ValueError("Mounted NAS output required")
    if args.output.exists() or not (args.model / "model.safetensors").is_file():
        raise ValueError("Require a fresh output and already installed model")
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        os.environ[key] = "1"
    spec = json.loads(args.request.read_bytes())["spec"]
    language = args.language or spec["payload"].get("language", "German")
    if language not in LANGUAGES:
        raise ValueError("Unsupported narration recognition language")
    clips = spec["payload"]["clips"]
    if not isinstance(clips, list) or not 1 <= len(clips) <= 48:
        raise ValueError("Expected 1–48 clips")
    ids = [clip["id"] for clip in clips]
    if len(set(ids)) != len(ids) or any(not re.fullmatch(r"[A-Za-z0-9_-]{1,70}", name) for name in ids):
        raise ValueError("Unique safe clip IDs required")
    from mlx_audio.stt.utils import load_model
    model = load_model(str(args.model.resolve(strict=True)))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    rows, hashes = [], {}
    with tempfile.TemporaryDirectory(prefix=".independent-asr-", dir=args.output.parent) as tmp:
        for clip in clips:
            source = Path(spec["assets"][clip["asset"]]).resolve(strict=True)
            if not source.is_relative_to(NAS):
                raise ValueError("Only pinned NAS sources are allowed")
            if source not in hashes:
                with source.open("rb") as file:
                    hashes[source] = hashlib.file_digest(file, "sha256").hexdigest()
            first = clip.get("firstFrame", 0)
            rate, last, pcm = read_clip(source, first, clip.get("endFrame"))
            path = Path(tmp) / "input.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
                wav.writeframes(pcm)
            result = model.generate(str(path), language=language, temperature=0.0, max_tokens=1024,
                                    stream=False, verbose=False)
            rows.append({"id": clip["id"], "sourceSHA256": hashes[source], "sourceFrames": [first, last],
                         "pcmSHA256": hashlib.sha256(pcm).hexdigest(), "duration": (last-first)/rate,
                         "text": result.text.strip()})
            print(json.dumps({"clip": clip["id"], "finished": len(rows), "total": len(clips)}), flush=True)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump({"schemaVersion": 1, "model": str(args.model), "language": language, "offline": True,
                   "expectedTextProvidedToASR": False, "wordTimestamps": False,
                   "perceptualAcceptanceEstablished": False, "clips": rows}, out, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
