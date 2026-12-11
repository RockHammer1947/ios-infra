"""Bind the two existing French guarded outputs and prepare unsubmitted local ASR."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

from guarded_tts_runner import bounded_chunks, validate_chunk_audio
from production_capacity import MODEL, queue_artifact
from production_preflight import PinnedJSONReader, inventory, load_json, pin, within
from segmented_audio_audit import load_source, write_json
from stage_qwen_runtime_candidates import queue_rows
from supplement_guarded_chapter_review import attempt_spec


LOCALE = 'fr-FR'
IDS = {8: '16e4303933fc', 38: '760a9e6c461d'}
TTS_PROVIDER = 'changdao-narration-qwen-short-24gib-v3'
ASR_PROVIDER = 'changdao-narration-segment-audit-24gib-v5'


def validate_guarded_audio(audio, metadata, storage, text):
    sidecar, ranges, params = load_source(audio, metadata, storage)
    expected = bounded_chunks(text)
    if (sidecar['locale'], sidecar['voice'], sidecar['model'], sidecar['textSHA256'],
            sidecar['chunkingTargetWords'], params.framerate, sidecar['contentAcceptanceEstablished']) != (
            LOCALE, 'Aiden', MODEL, sha256(text.encode()).hexdigest(), 45, 24_000, False) \
            or sidecar.get('status') != 'generated-awaiting-content-and-listening-review' \
            or [r['text'] for r in ranges] != expected:
        raise ValueError('Guarded output does not match its requested voice, text and chunking')
    with wave.open(str(audio), 'rb') as wav:
        previous = 0
        for index, r in enumerate(ranges):
            start, end = r['startFrame'], r['endFrame']
            gap = start-previous
            if gap != (5280 if index else 0) or wav.readframes(gap) != b'\0' * (2*gap):
                raise ValueError('Unexpected gap or non-silent audio between guarded passages')
            raw = wav.readframes(end-start)
            if len(raw) != 2*(end-start) or not any(raw):
                raise ValueError('Guarded passage is truncated or silent')
            tested = validate_chunk_audio(r['text'], end-start, params.framerate)
            diagnostic = sidecar['segments'][index].get('rateDiagnostic')
            if diagnostic != tested:
                raise ValueError('Recorded rate diagnostic does not match the PCM')
            previous = end
        if previous != params.nframes:
            raise ValueError('Unexpected PCM tail after final passage')
    return {**params._asdict(), 'duration': sidecar['duration'], 'passages': len(ranges),
            'longPassages': [{'passage': r['index']+1, 'firstFrame': r['startFrame'], 'endFrame': r['endFrame'],
                              'words': len(r['text'].split())} for r in ranges if len(r['text'].split()) > 45]}


def original_inputs(batch, edition):
    if batch.get('schema_version') != 1 or len(batch['jobs']) != 2:
        raise ValueError('Use the exact existing two-job diagnostic batch')
    items = {item['chapter']: item for item in edition['items'] if item['locale'] == LOCALE
             and item['mode'] == 'interpretation' and item['chapter'] in IDS}
    requests = {}
    for job in batch['jobs']:
        spec, chap = job['request'], job['request']['payload']['chapter']
        item = items[chap]
        text = '\n'.join(item['lines'])
        expected = {'locale': LOCALE, 'voice': 'Aiden', 'seed': 42, 'chapter': chap, 'mode': 'interpretation',
                    'sourceSHA256': item['sourceSHA256'], 'scriptSHA256': item['scriptSHA256'],
                    'text': text, 'purpose': 'editorial-pilot-not-for-publication'}
        if spec['payload'] != expected or spec['provider'] != TTS_PROVIDER or spec['profile'] != 'default' \
                or spec['assets'] != {'app_script': item['script']['path'], 'manuscript': item['manuscript']['path']} \
                or chap in requests:
            raise ValueError('Batch does not describe the exact current French diagnostic reading')
        requests[chap] = (spec, item)
    return requests


def stage(storage, edition, batch, rows, provider, asr_provider, output):
    if (provider['id'], provider['resources'], asr_provider['id'], asr_provider['resources']) != (
            TTS_PROVIDER, {'device': 'gpu', 'min_available_gib': 24},
            ASR_PROVIDER, {'device': 'gpu', 'min_available_gib': 24}):
        raise ValueError('Both local profiles must retain their registered 24 GiB reserve')
    jobs = original_inputs(batch, edition)
    if set(rows) != set(IDS.values()):
        raise ValueError('Both designated French jobs must have completed')
    reader = PinnedJSONReader()
    inputs, samples, records = {}, [], []
    for chapter, job in IDS.items():
        row, (expected, item) = rows[job], jobs[chapter]
        audio = queue_artifact(row, storage, 'audio.wav')
        spec, request_pin = attempt_spec(row, audio, reader, storage)
        if any(spec.get(k) != expected[k] for k in ('provider', 'profile', 'assets', 'payload')) \
                or spec.get('manifest') != provider:
            raise ValueError('Archived render used different inputs or guard')
        for role, name in [('app_script', 'script'), ('manuscript', 'manuscript')]:
            enrolled = spec['input_assets'][role]
            if enrolled['sha256'] != item[name]['sha256'] or enrolled['path'] != item[name]['path']:
                raise ValueError('Archived render was admitted against different source bytes')
        audio_path = Path(audio['path'])
        sidecar = pin(audio_path.with_suffix('.narration.json'), storage)
        result = validate_guarded_audio(audio_path, sidecar['path'], storage, expected['payload']['text'])
        if audio != pin(audio_path, storage) or sidecar != pin(sidecar['path'], storage):
            raise ValueError('Render or sidecar changed while being inspected')
        key = f'fr-ch{chapter:02d}-reflection'
        inputs.update({key: audio['path'], key+'_metadata': sidecar['path']})
        samples.append({'asset': key, 'id': key})
        records.append({'chapter': chapter, 'jobID': job, 'attemptID': row['attempt_id'],
                        'scriptSHA256': item['scriptSHA256'], 'archivedRequest': request_pin,
                        'audio': audio, 'metadata': sidecar, 'measuredWallSeconds': row['elapsed'], **result})
    reader.verify_unchanged()
    summary = {'kind': 'private-french-guarded-handoff', 'locale': LOCALE,
               'editionSHA256': edition['editionSHA256'], 'tracks': records,
               'asrExecuted': False, 'pronunciationAccepted': False, 'timingAccepted': False,
               'readyForApp': False, 'queueSubmitted': False}
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    with TemporaryDirectory(prefix='.fr-guarded-audit-', dir=output.parent) as temp:
        dest = Path(temp)/'handoff'
        dest.mkdir(mode=0o700)
        write_json(dest/'evidence.json', summary)
        write_json(dest/'asr-request-unsubmitted.json', {'schema_version': 1, 'provider': ASR_PROVIDER,
                   'profile': 'default', 'assets': inputs, 'payload': {'samples': samples}})
        dest.rename(output)
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('book', 'core-map', 'storage', 'queue-db', 'batch', 'provider', 'asr-provider', 'output'):
        parser.add_argument('--'+field, type=Path, required=True)
    args = parser.parse_args()
    mount = Path('/Volumes/local')
    if not mount.is_mount():
        raise ValueError('Mount NAS first')
    storage = within(args.storage, [mount], 'private project')
    rows = queue_rows(args.queue_db, set(IDS.values()))
    source = inventory(args.book, within(args.core_map, [storage], 'current core map'), storage)
    result = stage(storage, source['editions'][LOCALE], load_json(within(args.batch, [storage], 'existing batch')),
                   rows, load_json(args.provider), load_json(args.asr_provider),
                   within(args.output, [storage], 'private audit handoff'))
    print(json.dumps({'output': str(args.output), 'tracks': len(result['tracks']), 'queueSubmitted': False}))
