#!/usr/bin/env python3
"""Independent offline ASR per exact TTS chunk, with checked timestamp offsets."""

import argparse
import copy
import hashlib
import json
import math
import numbers
import os
from pathlib import Path
import re
import tempfile
import wave

from audit_audio import edit_distance, validate_runtime, words
from local_tts_runner import LANGUAGES


def finite_number(value):
    return isinstance(value, numbers.Real) and not isinstance(value, bool) and math.isfinite(value)


def chunk_ranges(metadata, frames, sample_rate):
    if type(frames) is not int or frames <= 0 or type(sample_rate) is not int or sample_rate <= 0:
        raise ValueError('Positive source frame count and sample rate required')
    duration = frames / sample_rate
    if not finite_number(metadata.get('duration')) or abs(metadata['duration'] - duration) > 1.5 / sample_rate:
        raise ValueError('Narration metadata duration does not match the audio')
    segments = metadata.get('segments')
    if not isinstance(segments, list) or not 1 <= len(segments) <= 2048:
        raise ValueError('Expected bounded nonempty narration chunks')
    result, previous_end = [], 0
    for index, segment in enumerate(segments):
        if type(segment.get('index')) is not int or segment['index'] != index \
                or not isinstance(segment.get('text'), str) or not segment['text'].strip():
            raise ValueError('Invalid narration chunk identity or text')
        start, end = segment.get('start'), segment.get('end')
        if not finite_number(start) or not finite_number(end) or start < 0 or end <= start \
                or end > duration + .5 / sample_rate or end - start > 180:
            raise ValueError('Invalid or unbounded source chunk timing')
        begin_frame, end_frame = round(start * sample_rate), round(end * sample_rate)
        if begin_frame < previous_end or end_frame > frames or end_frame <= begin_frame \
                or begin_frame - previous_end > sample_rate:
            raise ValueError('Overlapping chunks or an unexplained source gap')
        result.append({'index': index, 'text': segment['text'], 'startFrame': begin_frame,
                       'endFrame': end_frame, 'start': begin_frame / sample_rate,
                       'duration': (end_frame - begin_frame) / sample_rate})
        previous_end = end_frame
    if frames - previous_end > sample_rate:
        raise ValueError('Unexplained unexamined source tail')
    return result


def shift_result(result, offset, duration, chunk_index):
    if not finite_number(offset) or offset < 0 or not finite_number(duration) or duration <= 0:
        raise ValueError('Invalid source timestamp offset')
    if not isinstance(result.get('text'), str) or not isinstance(result.get('segments'), list):
        raise ValueError('Invalid independent ASR result')
    shifted = copy.deepcopy(result)
    for segment in shifted['segments']:
        for item in [segment] + segment.get('words', []):
            start, end = item.get('start'), item.get('end')
            if not finite_number(start) or not finite_number(end) or start < 0 \
                    or end < start or end > duration + .05:
                raise ValueError('ASR timestamps fall outside their source chunk')
            item['start'], item['end'] = float(offset) + float(start), float(offset) + float(end)
        segment['narrationChunk'] = chunk_index
    return shifted


def merge_results(ranges, results):
    if not ranges or len(ranges) != len(results):
        raise ValueError('Every source chunk requires an independent result')
    segments, chunks, texts = [], [], []
    for chunk, actual in zip(ranges, results):
        shifted = shift_result(actual, chunk['start'], chunk['duration'], chunk['index'])
        texts.append(actual['text'].strip())
        for segment in shifted['segments']:
            segment['chunkSegmentId'] = segment.get('id')
            segment['id'] = len(segments)
            segments.append(segment)
        reference, heard = words(chunk['text']), words(actual['text'])
        chunks.append({'index': chunk['index'], 'sourceFrames': [chunk['startFrame'], chunk['endFrame']],
                       'timeOffset': chunk['start'], 'duration': chunk['duration'],
                       'expected': chunk['text'], 'transcript': actual['text'],
                       'wordErrorRate': edit_distance(reference, heard) / max(1, len(reference))})
    return {'schemaVersion': 1, 'text': ' '.join(text for text in texts if text),
            'segments': segments, 'chunks': chunks, 'timestampMethod': 'exact-source-frame-offset-only',
            'expectedTextProvidedToASR': False, 'contentAcceptanceEstablished': False}


def asr_options(model, locale):
    if locale not in LANGUAGES:
        raise ValueError('Unsupported independent ASR locale')
    return {'path_or_hf_repo': str(model), 'language': locale.split('-')[0],
            'temperature': 0, 'condition_on_previous_text': False,
            'word_timestamps': True, 'verbose': False}


def load_source(audio, metadata, mount):
    audio, metadata, mount = Path(audio).resolve(), Path(metadata).resolve(), Path(mount).resolve()
    if not all(path.is_file() and path.is_relative_to(mount) for path in (audio, metadata)):
        raise ValueError('Audio and pinned narration metadata must stay on NAS')
    data = json.loads(metadata.read_bytes())
    if type(data.get('schemaVersion')) is not int or data['schemaVersion'] != 1 \
            or data.get('locale') not in LANGUAGES or not isinstance(data.get('voice'), str):
        raise ValueError('Unsupported source narration metadata')
    with wave.open(str(audio)) as source:
        params = source.getparams()
        if params.nchannels != 1 or params.sampwidth != 2 or params.comptype != 'NONE' \
                or not 8000 <= params.framerate <= 48000 or data.get('sampleRate') != params.framerate:
            raise ValueError('Bounded PCM16 mono narration source required')
    return data, chunk_ranges(data, params.nframes, params.framerate), params


def write_json(path, value):
    with Path(path).open('x', encoding='utf-8') as output:
        json.dump(value, output, ensure_ascii=False, indent=2, allow_nan=False)
        output.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_bytes())
    model = validate_runtime(config, args.output)
    if os.environ.get('LOCAL_MODEL_SESSION_TARGET') != 'h3':
        raise ValueError('Use the shared managed GPU queue')
    for name in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'HF_HUB_DISABLE_TELEMETRY'):
        os.environ[name] = '1'
    spec = json.loads(args.request.read_bytes())['spec']
    samples = spec['payload']['samples']
    if not isinstance(samples, list) or not 1 <= len(samples) <= 48:
        raise ValueError('Supply 1–48 pinned recordings')
    ids = [sample.get('id') for sample in samples]
    if any(not isinstance(item, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', item) for item in ids) \
            or len(set(ids)) != len(ids):
        raise ValueError('Unique safe sample identifiers required')
    if args.output.exists():
        raise FileExistsError(args.output)
    args.output.parent.mkdir(parents=True, exist_ok=True)

    import mlx_whisper
    import numpy as np
    import soundfile as sf

    rows = []
    for sample in samples:
        asset = sample['asset']
        audio = Path(spec['assets'][asset]).resolve()
        # Sidecars are explicit assets so the queue pins them at admission.
        metadata_path = Path(spec['assets'][asset + '_metadata']).resolve()
        metadata, ranges, params = load_source(audio, metadata_path, config['storage_mount'])
        directory = args.output.parent / sample['id']
        directory.mkdir()
        results, provenance = [], []
        with tempfile.TemporaryDirectory(prefix='.chunk-asr-', dir=args.output.parent) as temporary, \
                wave.open(str(audio)) as source:
            for chunk in ranges:
                clip = Path(temporary) / f"chunk-{chunk['index']:04d}.wav"
                source.setpos(chunk['startFrame'])
                raw = source.readframes(chunk['endFrame'] - chunk['startFrame'])
                if len(raw) != (chunk['endFrame'] - chunk['startFrame']) * params.sampwidth:
                    raise ValueError('Source PCM is truncated')
                with wave.open(str(clip), 'wb') as output:
                    output.setnchannels(1)
                    output.setsampwidth(2)
                    output.setframerate(params.framerate)
                    output.writeframes(raw)
                # Neither source text nor voice/narrator labels enter the recognizer.
                actual = mlx_whisper.transcribe(str(clip), **asr_options(model, metadata['locale']))
                write_json(directory / f"chunk-{chunk['index']:04d}.asr.json", actual)
                provenance.append({'index': chunk['index'], 'sourceFrames': [chunk['startFrame'], chunk['endFrame']],
                                   'clipSHA256': hashlib.sha256(clip.read_bytes()).hexdigest()})
                results.append(actual)
                print(json.dumps({'sample': sample['id'], 'chunk': chunk['index'] + 1,
                                  'chunks': len(ranges)}), flush=True)
        merged = merge_results(ranges, results)
        merged['language'] = metadata['locale'].split('-')[0]
        merged['sourceAudioSHA256'] = hashlib.sha256(audio.read_bytes()).hexdigest()
        merged['sourceMetadataSHA256'] = hashlib.sha256(metadata_path.read_bytes()).hexdigest()
        merged['clipProvenance'] = provenance
        transcript = directory / 'merged.asr.json'
        write_json(transcript, merged)
        values, rate = sf.read(audio, dtype='float32')
        if len(values) != params.nframes or rate != params.framerate:
            raise ValueError('Decoded source frame count changed')
        expected = ' '.join(chunk['text'] for chunk in ranges)
        reference, heard = words(expected), words(merged['text'])
        duration = params.nframes / params.framerate
        rms = float(np.sqrt(np.mean(np.square(values))))
        rows.append({'locale': metadata['locale'], 'voice': metadata['voice'],
                     'audio': str(audio), 'audioSHA256': merged['sourceAudioSHA256'],
                     'metadata': str(metadata_path), 'metadataSHA256': merged['sourceMetadataSHA256'],
                     'expected': expected, 'transcript': merged['text'], 'transcriptFile': str(transcript),
                     'wordErrorRate': edit_distance(reference, heard) / max(1, len(reference)),
                     'duration': duration, 'wordsPerMinute': len(reference) * 60 / duration,
                     'rmsDBFS': float(20 * np.log10(max(rms, 1e-10))),
                     'clippedFraction': float(np.mean(np.abs(values) >= .999)),
                     'chunks': len(ranges), 'expectedTextProvidedToASR': False,
                     'subjectiveListening': 'not-performed-by-this-ASR-check'})
        print(json.dumps({key: rows[-1][key] for key in ('locale', 'voice', 'wordErrorRate', 'chunks')}), flush=True)
    write_json(args.output, {'schemaVersion': 1, 'assessment': 'independent-chunk-ASR-and-acoustic-diagnostics',
                            'warning': 'ASR is not a naturalness or regional-accent listening verdict.',
                            'model': str(model), 'modelRevision': config.get('model_revision'),
                            'offline': True, 'expectedTextProvidedToASR': False,
                            'narratorApproved': False, 'readyForApp': False, 'samples': rows})


if __name__ == '__main__':
    main()
