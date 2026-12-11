"""Render a German narration audition with pinned Piper/Thorsten on the local CPU."""

import argparse
import hashlib
import json
from pathlib import Path
import time
import wave

from guarded_tts_runner import bounded_chunks, validate_chunk_audio
from segmented_audio_audit import write_json


def parse_payload(payload):
    text = payload.get("text")
    if payload.get("locale") != "de-DE" or not isinstance(text, str) or not text.strip() or len(text) > 20000:
        raise ValueError("Bounded German-only text required")
    if any(key in payload for key in ("voice", "instruct", "reference", "seed")):
        raise ValueError("The matched audition has a fixed speaker and no caller-controlled seed")
    return bounded_chunks(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "request", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    mount = Path("/Volumes/local")
    root = mount / "agents/changdao-multilingual-20261105"
    output = args.output.resolve()
    model = args.model.resolve(strict=True)
    if not mount.is_mount() or root not in output.parents or output.exists():
        raise ValueError("Fresh output under the mounted Chang Dao NAS root required")
    if model.name != "de_DE-thorsten-high.onnx" or not model.with_suffix(".onnx.json").is_file():
        raise ValueError("Expected the installed Thorsten high model and config; do not download in the runner")
    request = json.loads(args.request.read_bytes())
    payload = request["spec"]["payload"]
    chunks = parse_payload(payload)

    from piper import PiperVoice, SynthesisConfig

    started = time.monotonic()
    voice = PiperVoice.load(model, use_cuda=False)
    synthesis = SynthesisConfig(volume=0.8, length_scale=1.1)
    sample_rate, frames = 22050, 0
    segments = []
    with output.open("xb") as file, wave.open(file, "wb") as wav:
        wav.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
        for index, text in enumerate(chunks):
            begin = frames
            for part in voice.synthesize(text, syn_config=synthesis):
                pcm = part.audio_int16_bytes
                if (part.sample_rate, part.sample_width, part.sample_channels) != (sample_rate, 2, 1) \
                        or not pcm or len(pcm) % 2:
                    raise ValueError("Unexpected or empty Piper PCM")
                wav.writeframesraw(pcm)
                frames += len(pcm) // 2
            guard = validate_chunk_audio(text, frames - begin, sample_rate)
            segments.append({"index": index, "text": text, "start": begin / sample_rate,
                             "end": frames / sample_rate, "rateDiagnostic": guard})
            if index + 1 < len(chunks):
                pause = round(sample_rate * .22)
                wav.writeframesraw(b"\0\0" * pause)
                frames += pause
            print(json.dumps({"segment": index + 1, "total": len(chunks), "seconds": frames / sample_rate}), flush=True)
    write_json(output.with_suffix(".narration.json"), {
        "schemaVersion": 1, "locale": "de-DE", "voice": "Piper-Thorsten-high", "model": model.name,
        "sampleRate": sample_rate, "duration": frames / sample_rate, "segments": segments,
        "generationSeconds": time.monotonic() - started, "lengthScale": synthesis.length_scale,
        "volume": synthesis.volume, "textSHA256": hashlib.sha256(payload["text"].encode()).hexdigest(),
        "status": "generated-awaiting-content-and-listening-review", "contentAcceptanceEstablished": False,
    })


if __name__ == "__main__":
    main()
