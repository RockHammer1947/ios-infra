#!/usr/bin/env python3
"""Task-scoped MLX narration provider; run only inside the local compute queue."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import time


LANGUAGES = {
    "de-DE": ("German", "standard German as spoken in Germany"),
    "fr-FR": ("French", "standard French as spoken in France"),
    "es-ES": ("Spanish", "Spanish as spoken in Spain"),
    "it-IT": ("Italian", "standard Italian as spoken in Italy"),
    "pt-PT": ("Portuguese", "European Portuguese as spoken in Portugal, never Brazilian Portuguese"),
    "pt-BR": ("Portuguese", "Brazilian Portuguese as spoken in Brazil, never European Portuguese"),
}


def text_chunks(text: str, maximum_words: int = 90) -> list[str]:
    """Keep sentences intact and bound each inference to a short audiobook passage."""
    paragraphs = [p.strip() for p in text.splitlines() if p.strip()]
    result: list[str] = []
    for paragraph in paragraphs:
        sentences = re.split(r"(?<=[.!?…])\s+", paragraph)
        chunk: list[str] = []
        words = 0
        for sentence in sentences:
            count = len(sentence.split())
            if chunk and words + count > maximum_words:
                result.append(" ".join(chunk))
                chunk, words = [], 0
            if count > maximum_words * 2:
                raise ValueError("An unpunctuated passage is too long; edit it before narration")
            chunk.append(sentence)
            words += count
        if chunk:
            result.append(" ".join(chunk))
    return result


def validated_payload(payload: dict) -> tuple[str, str, list[str]]:
    locale = payload.get("locale")
    if locale not in LANGUAGES:
        raise ValueError("Unsupported narration locale")
    voice = payload.get("voice", "Ryan")
    if voice not in {"Ryan", "Aiden", "Serena", "Vivian"}:
        raise ValueError("Unsupported audition voice")
    text = payload.get("text")
    if not isinstance(text, str) or not text.strip() or len(text) > 24000:
        raise ValueError("Supply 1–24000 characters of approved narration text")
    return locale, voice, text_chunks(text)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    request = json.loads(args.request.read_text(encoding="utf-8"))
    payload = request["spec"]["payload"]
    locale, voice, chunks = validated_payload(payload)
    mount = Path(config["storage_mount"])
    root = Path(config["production_root"]).resolve()
    output = args.output.resolve()
    if not os.path.ismount(mount) or root not in output.parents:
        raise RuntimeError("Mounted NAS output is required; local fallback is disabled")
    if os.environ.get("LOCAL_MODEL_SESSION_TARGET") != "h3":
        raise RuntimeError("Run through the compute queue's managed GPU session")
    model_path = Path(config["model_path"])
    if not (model_path / "deployment-manifest.json").is_file():
        raise RuntimeError("Pinned local model is unavailable; do not download automatically")
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"

    import mlx.core as mx
    import numpy as np
    import soundfile as sf
    from mlx_audio.tts.utils import load_model

    started = time.monotonic()
    model = load_model(str(model_path))
    language, accent = LANGUAGES[locale]
    instruction = (
        f"Speak in {accent}. You are a native audiobook narrator. "
        "Use an unhurried, warm, clear, reflective speaking voice. "
        "Natural sentence phrasing and gentle pauses; no theatrical delivery."
    )
    sample_rate = 24000
    frames_written = 0
    segments = []
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    with sf.SoundFile(output, mode="x", samplerate=sample_rate, channels=1, subtype="PCM_16") as audio_file:
        for index, text in enumerate(chunks):
            begin = frames_written
            generated = 0
            mx.random.seed(int(payload.get("seed", 42)) + index)
            for result in model.generate_custom_voice(
                text=text,
                speaker=voice,
                language=language,
                instruct=instruction,
                temperature=0.65,
                max_tokens=2048,
                repetition_penalty=1.05,
                stream=False,
            ):
                mx.eval(result.audio)
                if int(result.sample_rate) != sample_rate:
                    raise ValueError("Unexpected sample rate")
                values = np.asarray(result.audio, dtype=np.float32).reshape(-1)
                if values.size == 0 or not np.isfinite(values).all():
                    raise ValueError("Empty or invalid generated audio")
                audio_file.write(values)
                frames_written += values.size
                generated += values.size
            if not generated:
                raise ValueError("The model returned no audio")
            segments.append({
                "index": index, "text": text,
                "start": begin / sample_rate, "end": frames_written / sample_rate,
            })
            if index != len(chunks) - 1:
                silence = np.zeros(int(sample_rate * 0.22), dtype=np.float32)
                audio_file.write(silence)
                frames_written += silence.size
            audio_file.flush()
            print(json.dumps({"segment": index + 1, "total": len(chunks), "seconds": frames_written / sample_rate}), flush=True)
    metadata = {
        "schemaVersion": 1, "locale": locale, "voice": voice,
        "model": model_path.name, "modelLicense": "Apache-2.0",
        "textSHA256": hashlib.sha256(payload["text"].encode()).hexdigest(),
        "sampleRate": sample_rate, "duration": frames_written / sample_rate,
        "generationSeconds": time.monotonic() - started,
        "segments": segments,
        "status": "generated-awaiting-content-and-listening-review",
    }
    output.with_suffix(".narration.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
