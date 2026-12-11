"""Task-scoped MOSS comparison; never run outside the protected GPU queue."""

import argparse
from array import array
import gc
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import wave

from local_tts_runner import LANGUAGES, text_chunks


def validated_payload(payload):
    locale, text, seed = payload.get('locale'), payload.get('text'), payload.get('seed', 42)
    if locale not in LANGUAGES:
        raise ValueError('Unsupported audition locale')
    if not isinstance(text, str) or not text.strip() or len(text) > 24000:
        raise ValueError('Supply 1-24000 characters of audition text')
    if type(seed) is not int or not 0 <= seed <= 2**32 - 1:
        raise ValueError('Invalid seed')
    return locale, text_chunks(text), seed


def generation_options(locale, codes, tokenizer_path):
    language = LANGUAGES[locale][0]
    # The restored checkpoint spoke parts of an English style instruction.
    # Reference + language conditioning keeps control prose out of its input.
    return {'prompt_audio_codes': codes, 'mode': 'generation', 'language': language,
            'stream': False, 'max_tokens': 1500,
            'audio_tokenizer_source': str(tokenizer_path)}


def validate_runtime(config, output, reference, session_target, mounted=os.path.ismount):
    if session_target != 'h3':
        raise ValueError('Use the shared managed GPU session')
    mount = Path(config['storage_mount']).resolve()
    root = Path(config['production_root']).resolve()
    output, reference = Path(output).resolve(), Path(reference).resolve()
    if not mounted(mount) or not root.is_relative_to(mount) or not output.is_relative_to(root):
        raise ValueError('Mounted NAS output is required; no local fallback')
    model, codec = Path(config['model_path']), Path(config['tokenizer_path'])
    if not all(path.is_dir() and path.resolve().is_relative_to(mount)
               and (path / 'deployment-manifest.json').is_file() for path in (model, codec)):
        raise ValueError('Verified local model/tokenizer paths are required; never download')
    if not (model / 'audio_tokenizer').is_dir() or (model / 'audio_tokenizer').resolve() != codec.resolve():
        raise ValueError('The restored audio tokenizer link is missing or mismatched')
    record_path = Path(config['restore_record']).resolve()
    if not record_path.is_relative_to(root):
        raise ValueError('The restoration record must be on the NAS production root')
    record = json.loads(record_path.read_bytes())
    if record.get('restored') is not True or record.get('method') != 'NAS-backed-original-path-symlinks':
        raise ValueError('Successful authorized restoration is required')
    items = {item['item']: item for item in record['items']}
    for key, path in (('tts-moss8b-1', model), ('tts-moss8b-2', codec)):
        item = items[key]
        if str(path) != item['originalPath'] or path.resolve() != Path(item['archivePath']).resolve():
            raise ValueError('Restored model/tokenizer roots changed')
    # Full SHA-256 verification precedes restoration and its report is pinned in
    # the provider dependencies. These checks detect subsequent ordinary changes
    # without rereading 17.6 GB for every short audition; they are not new hashes.
    for entry in record['files']:
        path = Path(entry['path'])
        if not path.resolve().is_relative_to(mount):
            raise ValueError('Restored dependency is outside the NAS')
        info = path.stat()
        if info.st_size != entry['bytes'] or info.st_mtime_ns != entry['mtime_ns']:
            raise ValueError(f'Restored dependency changed: {path}')
    if not reference.is_relative_to(root) or not reference.is_file():
        raise ValueError('A NAS-backed synthetic reference is required')
    with wave.open(str(reference), 'rb') as audio:
        duration = audio.getnframes() / audio.getframerate()
        if audio.getnchannels() != 1 or audio.getsampwidth() != 2 \
                or not 8000 <= audio.getframerate() <= 48000 or not 0.1 <= duration <= 15:
            raise ValueError('Invalid or unbounded PCM16 mono reference')
        raw = audio.readframes(audio.getnframes())
        if len(raw) != audio.getnframes() * 2:
            raise ValueError('Truncated reference audio')
    samples = array('h', raw)
    if sys.byteorder != 'little':
        samples.byteswap()
    if max((abs(value) for value in samples), default=0) <= 16:
        raise ValueError('Silent reference audio')
    return model, codec


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_bytes())
    request = json.loads(args.request.read_bytes())['spec']
    payload = request['payload']
    locale, chunks, seed = validated_payload(payload)
    reference = Path(request['assets']['reference_audio'])
    model_path, tokenizer_path = validate_runtime(
        config, args.output, reference, os.environ.get('LOCAL_MODEL_SESSION_TARGET'))
    if args.output.exists():
        raise FileExistsError(args.output)
    for name in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'HF_HUB_DISABLE_TELEMETRY'):
        os.environ[name] = '1'
    import mlx.core as mx
    import numpy as np
    import soundfile as sf
    from mlx_audio.tts.utils import load_model

    started = time.monotonic()
    model = load_model(str(model_path))
    sample_rate = int(model.sample_rate)
    codes = model.encode_reference_audio(
        str(reference), num_quantizers=model.config.n_vq, source=str(tokenizer_path))
    mx.eval(codes)
    mx.clear_cache()
    frames_written, segments = 0, []
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with sf.SoundFile(args.output, mode='x', samplerate=sample_rate,
                      channels=1, subtype='PCM_16') as output:
        for index, text in enumerate(chunks):
            begin, generated = frames_written, 0
            mx.random.seed(seed + index)
            for result in model.generate(text=text, **generation_options(locale, codes, tokenizer_path)):
                mx.eval(result.audio)
                if int(result.sample_rate) != sample_rate:
                    raise ValueError('Unexpected MOSS sample rate')
                values = np.asarray(result.audio, dtype=np.float32).reshape(-1)
                if not values.size or not np.isfinite(values).all():
                    raise ValueError('MOSS returned empty or invalid audio')
                output.write(values)
                frames_written += values.size
                generated += values.size
            if not generated:
                raise ValueError('MOSS returned no audio')
            segments.append({'index': index, 'text': text,
                             'start': begin / sample_rate, 'end': frames_written / sample_rate})
            if index != len(chunks) - 1:
                silence = np.zeros(round(sample_rate * 0.22), dtype=np.float32)
                output.write(silence)
                frames_written += silence.size
            output.flush()
            del result, values
            gc.collect()
            mx.clear_cache()
            print(json.dumps({'segment': index + 1, 'total': len(chunks),
                              'seconds': frames_written / sample_rate}), flush=True)
    metadata = {
        'schemaVersion': 1, 'locale': locale, 'voice': 'MOSS-Aiden-synthetic-reference',
        'model': model_path.name, 'modelLicense': 'Apache-2.0',
        'conditioning': 'synthetic-reference-and-language-only',
        'referenceAudioSHA256': hashlib.sha256(reference.read_bytes()).hexdigest(),
        'textSHA256': hashlib.sha256(payload['text'].encode('utf-8')).hexdigest(),
        'sampleRate': sample_rate, 'duration': frames_written / sample_rate,
        'generationSeconds': time.monotonic() - started, 'segments': segments,
        'status': 'generated-awaiting-content-and-listening-review',
    }
    args.output.with_suffix('.narration.json').write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
