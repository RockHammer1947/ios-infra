"""Task-scoped offline Ming German audition, not an app release provider."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import time

from guarded_tts_runner import bounded_chunks, validate_chunk_audio
from segmented_audio_audit import write_json


def input_chunks(payload):
    text = payload.get("text")
    seed = payload.get("seed")
    if payload.get("locale") != "de-DE" or type(seed) is not int or not 0 <= seed < 2**32 - 2048:
        raise ValueError("Explicit German locale and bounded integer seed required")
    if not isinstance(text, str) or not text.strip() or len(text) > 20000:
        raise ValueError("Bounded nonempty narration text required")
    if any(key in payload for key in ("voice", "instruct", "ref_audio", "ref_text")):
        raise ValueError("Matched audition uses the default synthetic narrator without a reference")
    return bounded_chunks(text)


def pronunciation_overlay(chunks, payload, allowed=False):
    """Three bounded render-only alternatives; cue text stays the approved source."""
    variant = payload.get("prosodyVariant")
    if variant is None:
        return chunks, None
    replacements = {"hyphen": "Nicht-Sein lesen", "pause": "Nichtsein – lesen",
                    "hyphen-pause": "Nicht-Sein, lesen"}
    target = "Nichtsein lesen"
    if not allowed or variant not in replacements or sum(text.count(target) for text in chunks) != 1:
        raise ValueError("Only one exact German key term may use this audition overlay")
    rendered = replacements[variant]
    return [text.replace(target, rendered) for text in chunks], {
        "variant": variant, "source": target, "rendered": rendered, "changesManuscript": False,
    }


def repair_batch_plan(payload, enabled=False):
    """Bounded, orthographic-only edits to synthesis input for chapter repair."""
    style = payload.get("repairBatchStyle")
    if style is None:
        return None
    if not enabled or payload.get("prosodyVariant") is not None or style not in (
            "sentence", "concept", "name", "name-and-concept"):
        raise ValueError("Use an explicit, isolated German repair batch profile")
    text = payload["text"]
    if len(text.split()) > 50 or "\n" in text:
        raise ValueError("Repair batch expects one bounded locked chapter chunk")
    chunks = re.split(r"(?<=[.!?]) +(?=\S)", text)
    if " ".join(chunks) != text:
        raise ValueError("Sentence grouping changed the manuscript")
    replacements = {}
    if style in ("concept", "name-and-concept"):
        replacements["Nichtsein"] = "Nicht-Sein"
    if style in ("name", "name-and-concept"):
        replacements.update({"Laozi": "Lao-zi", "Laozis": "Lao-zis"})
    observed = set()

    def replacement(match):
        term = match[0]
        observed.add(term)
        return replacements[term]

    if replacements:
        pattern = re.compile(r"(?<![\w-])(?:" + "|".join(map(re.escape, replacements)) + r")(?![\w-])")
        rendered = [pattern.sub(replacement, segment) for segment in chunks]
        if not observed:
            raise ValueError("The requested repair has no exact source anchor")
    else:
        rendered = list(chunks)
    return chunks, rendered, {"variant": style, "changesManuscript": False,
                               "orthographicOverlays": {term: replacements[term] for term in sorted(observed)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "request", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--allow-prosody-overlay", action="store_true")
    parser.add_argument("--allow-repair-batch", action="store_true")
    args = parser.parse_args()
    model_path, output = args.model.resolve(strict=True), args.output.resolve()
    mount = Path("/Volumes/local")
    root = mount / "agents/changdao-multilingual-20261105"
    if not mount.is_mount() or root not in output.parents or output.exists():
        raise ValueError("Fresh output under the mounted Chang Dao NAS root required")
    if os.environ.get("LOCAL_MODEL_SESSION_TARGET") != "h3":
        raise ValueError("Use the shared managed GPU queue")
    if not (model_path / "model.safetensors").is_file() or not (model_path / "deployment-manifest.json").is_file():
        raise ValueError("Use the retained installed Ming model; no automatic download")
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        os.environ[key] = "1"
    payload = json.loads(args.request.read_bytes())["spec"]["payload"]
    chunks = input_chunks(payload)
    batch = repair_batch_plan(payload, enabled=args.allow_repair_batch)
    if batch is None:
        render_chunks, overlay = pronunciation_overlay(chunks, payload, allowed=args.allow_prosody_overlay)
    else:
        chunks, render_chunks, overlay = batch

    import mlx.core as mx
    from mlx_audio.tts.utils import load_model
    import numpy as np
    import soundfile as sf

    started = time.monotonic()
    model = load_model(str(model_path))
    sample_rate, frames, segments = 44100, 0, []
    with sf.SoundFile(output, mode="x", samplerate=sample_rate, channels=1, subtype="PCM_16") as audio:
        for index, (text, spoken_input) in enumerate(zip(chunks, render_chunks)):
            mx.random.seed(payload["seed"] + index)
            begin = frames
            for result in model.generate(text=spoken_input, lang_code="de", temperature=0.0, stream=False):
                mx.eval(result.audio)
                values = np.asarray(result.audio, dtype=np.float32)
                if int(result.sample_rate) != sample_rate or values.ndim != 1 or not values.size \
                        or not np.isfinite(values).all() or np.max(np.abs(values)) >= 1:
                    raise ValueError("Invalid or clipped Ming PCM")
                audio.write(values)
                frames += len(values)
            guard = validate_chunk_audio(text, frames - begin, sample_rate)
            segments.append({"index": index, "text": text, "start": begin / sample_rate,
                             "end": frames / sample_rate, "rateDiagnostic": guard})
            if index + 1 < len(chunks):
                pause = np.zeros(round(sample_rate * .22), dtype=np.float32)
                audio.write(pause)
                frames += len(pause)
            audio.flush()
            mx.clear_cache()
            print(json.dumps({"segment": index + 1, "total": len(chunks), "seconds": frames / sample_rate}), flush=True)
    write_json(output.with_suffix(".narration.json"), {
        "schemaVersion": 1, "locale": "de-DE", "voice": "Ming-default-synthetic", "model": model_path.name,
        "sampleRate": sample_rate, "duration": frames / sample_rate, "segments": segments,
        "generationSeconds": time.monotonic() - started, "seed": payload["seed"],
        "textSHA256": hashlib.sha256(payload["text"].encode()).hexdigest(),
        "renderInputSHA256": hashlib.sha256("\n".join(render_chunks).encode()).hexdigest(),
        "pronunciationOverlay": overlay,
        "status": "generated-awaiting-content-and-listening-review", "contentAcceptanceEstablished": False,
    })


if __name__ == "__main__":
    main()
