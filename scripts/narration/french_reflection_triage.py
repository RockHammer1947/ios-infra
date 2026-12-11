"""Turn retained French ASR differences into a prioritized, local-only listen queue."""
import argparse
from collections import Counter
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import wave

from review_independent_asr import word_differences
from screen_preview_intelligibility import edit_distance, tokens


# Exact observed pairs, not a phonetic normalizer. Even an expected homophone
# can behave differently at a boundary; keep these visible in the evidence.
SPELLING = {
    ('voie', 'voix'), ('au', 'aux'), ('où', 'ou'), ('soie', 'soi'),
    ('mère', 'mer'), ('caché', 'cacher'), ('quatrevingts', '80'),
}
CONTEXT = {
    ('aux mots', 'au mot'), ('ils proposent', 'il propose'),
    ('toutes choses', 'toute chose'), ('quelque', 'quelques'),
    ('images', 'image'), ('rapprochements', 'rapprochement'),
    ('du nonêtre', 'dû non être'), ('tous', 'tout'),
    ('mystère mystère', 'mystères mystères'), ('restent', 'reste'),
    ('saisit', 'saisie'), ('jusquaux trous', 'jusquau trou'),
}
TERMS = {'laozi', 'chang', 'heng', 'wen des han', 'you', 'ming', 'anshi',
         'miao', 'yu', 'de he shang gong', 'xuan'}


def classify(expected, heard):
    pair = (expected, heard)
    if pair in SPELLING:
        return 'spelling-or-number'
    if pair in CONTEXT:
        return 'context-dependent'
    if expected in TERMS and heard:
        return 'romanized-term'
    return 'priority-listen'


def compare_second_engine(references, pcm_rows, transcript):
    if (transcript.get('schemaVersion'), transcript.get('language'), transcript.get('offline'),
            transcript.get('expectedTextProvidedToASR'), transcript.get('wordTimestamps')) \
            != (1, 'French', True, False, False) \
            or Path(transcript.get('model', '')).name != 'Qwen3-ASR-0.6B-4bit':
        raise ValueError('Expected a blind local second recognizer, without timestamps')
    clips = {row['id']: row for row in transcript['clips']}
    if len(clips) != len(transcript['clips']) or set(clips) != set(references):
        raise ValueError('Independent ASR clips must match the pinned set')
    differences, controls = {}, {}
    for identifier, row in references.items():
        clip = clips[identifier]
        rate, pcm = pcm_rows[identifier]
        for field in ('sourceFrames', 'sourceSHA256', 'pcmSHA256'):
            if row[field] != clip[field]:
                raise ValueError('Independent ASR clip is not bound to the source PCM')
        if abs(clip['duration'] - len(pcm)/2/rate) > 1e-8:
            raise ValueError('Independent ASR duration does not match the source PCM')
        expected = tokens(row['expected'])
        heard = tokens(clip['text'])
        if row['role'] == 'control':
            controls[identifier] = bool(expected) and edit_distance(expected, heard) * 5 <= len(expected)
        else:
            differences[identifier] = word_differences(row['expected'], clip['text'])
    if len(controls) != 2:
        raise ValueError('Expected the two original French controls')
    decisions = {}
    for identifier, changes in differences.items():
        first = word_differences(references[identifier]['expected'], references[identifier]['whisper'])
        shared = [p for p in first if p in changes and classify(p['expected'], p['heard']) == 'priority-listen']
        outcome = ('controls-failed' if not all(controls.values()) else
                   'second-engine-supports-wording' if not changes else
                   'both-engines-flag-same-change-listen' if shared else 'different-or-uncertain-listen')
        decisions[identifier] = {'outcome': outcome, 'secondEngineDifferences': changes,
                                 'sharedPriorityDifferences': shared}
    return {'kind': 'private-french-blind-comparison', 'controlsAtOrAbove80': controls,
            'comparisons': decisions, 'confirmedMisreadCount': None,
            'timingAccepted': False, 'productionApproval': False}


def packet(references, pcm_rows, output):
    summaries, queue = {}, []
    for identifier, row in references.items():
        changes = [{**diff, 'class': classify(diff['expected'], diff['heard'])}
                   for diff in word_differences(row['expected'], row['whisper'])]
        if row['role'] == 'control':
            if changes:
                raise ValueError('A reference control no longer matches the retained transcript')
            status = 'control'
        else:
            if row['role'] != 'unresolved' or not changes:
                raise ValueError('Unexpected role or empty difference in unresolved input')
            classes = {change['class'] for change in changes}
            status = next(c for c in ('priority-listen', 'romanized-term', 'context-dependent',
                                      'spelling-or-number') if c in classes)
        summaries[identifier] = {**row, 'differences': changes, 'triage': status, 'confirmedMisread': None}
        if status == 'priority-listen':
            queue.append(identifier)
    if not queue:
        raise ValueError('No unresolved difference eligible for listening')
    output.mkdir(mode=0o700)
    for identifier in queue:
        rate, pcm = pcm_rows[identifier]
        with wave.open(str(output/f'{identifier}.wav'), 'wb') as clip:
            clip.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
            clip.writeframes(pcm)
    sections = []
    for identifier in queue:
        row = summaries[identifier]
        rate, _ = pcm_rows[identifier]
        start = row['sourceFrames'][0]/rate
        ref = escape(row['expected'])
        comparison = escape(row['whisper'])
        sections.append(f'<section><h2>{start//60:.0f}:{start%60:05.2f}</h2>'
                        f'<audio controls preload="none" src="{escape(identifier)}.wav"></audio>'
                        f'<p><b>稿件：</b>{ref}</p><details><summary>查看自动转写结果</summary>'
                        f'<p>{comparison}</p></details></section>')
    (output/'index.html').write_text('<!doctype html><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>法语第 1 章 · 优先试听</title><style>body{max-width:48rem;margin:2rem auto;padding:0 1rem;'
        'font:17px/1.55 system-ui;color:#252321}section{padding:1rem 0;border-top:1px solid #ccc}'
        'audio{width:100%}</style><h1>法语第 1 章 · 解读</h1>'
        '<p>先听，再展开自动转写对照。这里是原始录音的片段，不是重录；任何差异都还没有被判定为误读。</p>'
        + ''.join(sections), encoding='utf-8')
    report = {'kind': 'private-french-asr-priority-listening',
              'counts': dict(Counter(row['triage'] for row in summaries.values())),
              'priorityOrder': queue, 'clips': summaries, 'confirmedMisreadCount': None,
              'timingAccepted': False, 'productionApproval': False}
    (output/'review.json').write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    return report


def load_bound(request_path, references_path, storage):
    storage = storage.resolve(strict=True)
    request, references = [json.loads(p.read_bytes()) for p in (request_path, references_path)]
    payload = request['payload']
    clips = payload['clips']
    if payload['language'] != 'French' or len(clips) != len(references) \
            or {c['id'] for c in clips} != set(references):
        raise ValueError('Expected the exact French blind clip list')
    result, audio_hashes = {}, {}
    for item in clips:
        identifier = item['id']
        row = references[identifier]
        source = Path(request['assets'][item['asset']]).resolve(strict=True)
        if not source.is_relative_to(storage) or not identifier.isascii() \
                or not identifier.replace('-', '').isalnum() \
                or (row['locale'], row['chapter'], row['mode']) != ('fr-FR', 1, 'interpretation'):
            raise ValueError('Clip outside the private Chapter 1 Reflection scope')
        if source not in audio_hashes:
            audio_hashes[source] = sha256(source.read_bytes()).hexdigest()
        frames = (item['firstFrame'], item['endFrame'])
        if list(frames) != row['sourceFrames'] or audio_hashes[source] != row['sourceSHA256']:
            raise ValueError('Source audio or range differs from blind review pin')
        with wave.open(str(source), 'rb') as raw:
            first, last = frames
            rate = raw.getframerate()
            if raw.getnchannels() != 1 or raw.getsampwidth() != 2 \
                    or not 0 <= first < last <= raw.getnframes() or (last-first)/rate > 60:
                raise ValueError('Invalid bounded PCM clip')
            raw.setpos(first)
            pcm = raw.readframes(last-first)
            if len(pcm) != (last-first)*2 or sha256(pcm).hexdigest() != row['pcmSHA256']:
                raise ValueError('PCM differs from blind review pin')
            result[identifier] = rate, pcm
    return references, result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('request', 'references', 'storage', 'output'):
        parser.add_argument('--'+key, required=True, type=Path)
    parser.add_argument('--second-transcript', type=Path)
    args = parser.parse_args()
    storage = args.storage.resolve(strict=True)
    if not Path('/Volumes/local').is_mount() or not storage.is_relative_to(Path('/Volumes/local')) \
            or any(not path.resolve().is_relative_to(storage) for path in
                   (args.request, args.references, args.output) + ((args.second_transcript,) if args.second_transcript else ())):
        raise ValueError('Use mounted private narration storage')
    refs, rows = load_bound(args.request, args.references, storage)
    if args.second_transcript:
        report = compare_second_engine(refs, rows, json.loads(args.second_transcript.read_bytes()))
        with args.output.open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, ensure_ascii=False)
        print(json.dumps(Counter(row['outcome'] for row in report['comparisons'].values())))
    else:
        result = packet(refs, rows, args.output)
        print(json.dumps(result['counts']))
