#!/usr/bin/env python3
"""Short-passage Qwen pilot with a conservative early-EOS diagnostic guard."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import time

from local_tts_runner import LANGUAGES, text_chunks, validated_payload


def bounded_chunks(text):
    return text_chunks(text, maximum_words=45)


def validate_chunk_audio(text, frames, sample_rate):
    if type(frames) is not int or type(sample_rate) is not int or frames <= 0 or sample_rate <= 0:
        raise ValueError('Positive audio frames and sample rate are required')
    count = len(text.split())
    duration = frames / sample_rate
    rate = count * 60 / duration
    applied = count >= 12
    if applied and rate > 270:
        raise ValueError(f'Possible narration truncation: {count} expected words in {duration:.2f}s')
    return {'expectedWords': count, 'durationSeconds': duration,
            'expectedWordsPerMinute': rate, 'longPassageRateGuardApplied': applied,
            'maximumExpectedWordsPerMinute': 270, 'contentAcceptanceEstablished': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_bytes())
    payload = json.loads(args.request.read_bytes())['spec']['payload']
    locale, voice, _ = validated_payload(payload)
    chunks = bounded_chunks(payload['text'])
    mount, root, output = (Path(config['storage_mount']).resolve(),
                           Path(config['production_root']).resolve(), args.output.resolve())
    if not os.path.ismount(mount) or not root.is_relative_to(mount) or not output.is_relative_to(root):
        raise ValueError('Mounted NAS output required; no local fallback')
    if os.environ.get('LOCAL_MODEL_SESSION_TARGET') != 'h3':
        raise ValueError('Use the shared managed GPU queue')
    model_path = Path(config['model_path'])
    if not (model_path / 'deployment-manifest.json').is_file():
        raise ValueError('Pinned local model is missing; never download automatically')
    if output.exists():
        raise FileExistsError(output)
    for name in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'HF_HUB_DISABLE_TELEMETRY'):
        os.environ[name] = '1'

    import mlx.core as mx
    import numpy as np
    import soundfile as sf
    from mlx_audio.tts.utils import load_model

    started = time.monotonic()
    model = load_model(str(model_path))
    language, accent = LANGUAGES[locale]
    instruction = (f'Speak in {accent}. You are a native audiobook narrator. '
                   'Use an unhurried, warm, clear, reflective speaking voice. '
                   'Natural sentence phrasing and gentle pauses; no theatrical delivery.')
    sample_rate, frames_written, segments = 24000, 0, []
    output.parent.mkdir(parents=True, exist_ok=True)
    with sf.SoundFile(output, mode='x', samplerate=sample_rate, channels=1, subtype='PCM_16') as audio:
        for index, text in enumerate(chunks):
            begin, generated = frames_written, 0
            mx.random.seed(int(payload.get('seed', 42)) + index)
            for result in model.generate_custom_voice(
                    text=text, speaker=voice, language=language, instruct=instruction,
                    temperature=0.65, max_tokens=2048, repetition_penalty=1.05, stream=False):
                mx.eval(result.audio)
                if int(result.sample_rate) != sample_rate:
                    raise ValueError('Unexpected sample rate')
                values = np.asarray(result.audio, dtype=np.float32).reshape(-1)
                if not values.size or not np.isfinite(values).all():
                    raise ValueError('Empty or invalid generated audio')
                audio.write(values)
                frames_written += values.size
                generated += values.size
            diagnostic = validate_chunk_audio(text, int(generated), sample_rate)
            segments.append({'index': index, 'text': text, 'start': begin / sample_rate,
                             'end': frames_written / sample_rate, 'rateDiagnostic': diagnostic})
            if index != len(chunks) - 1:
                pause = np.zeros(round(sample_rate * .22), dtype=np.float32)
                audio.write(pause)
                frames_written += pause.size
            audio.flush()
            mx.clear_cache()
            print(json.dumps({'segment': index + 1, 'total': len(chunks),
                              'seconds': frames_written / sample_rate,
                              'rateDiagnostic': diagnostic}), flush=True)
    metadata = {'schemaVersion': 1, 'locale': locale, 'voice': voice,
                'model': model_path.name, 'modelLicense': 'Apache-2.0',
                'textSHA256': hashlib.sha256(payload['text'].encode()).hexdigest(),
                'sampleRate': sample_rate, 'duration': frames_written / sample_rate,
                'generationSeconds': time.monotonic() - started, 'segments': segments,
                'chunkingTargetWords': 45, 'contentAcceptanceEstablished': False,
                'status': 'generated-awaiting-content-and-listening-review'}
    output.with_suffix('.narration.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
