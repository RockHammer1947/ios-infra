#!/usr/bin/env python3
"""Compare same-text narration diagnostics without claiming listening approval."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import wave

from audit_audio import edit_distance, words
from local_tts_runner import LANGUAGES, text_chunks, validated_payload

VOICES = ('Ryan', 'Aiden', 'Serena', 'Vivian')


def compile_comparison(texts, reports):
    if not texts or set(texts) - set(LANGUAGES):
        raise ValueError('Supply current audition texts for supported locales')
    for locale, text in texts.items():
        validated_payload({'locale': locale, 'text': text, 'voice': 'Ryan'})
    grouped = {locale: {} for locale in texts}
    for report in reports:
        for original in report['samples']:
            row = dict(original)
            locale, voice = row['locale'], row['voice']
            if locale not in grouped or voice not in VOICES or voice in grouped[locale]:
                raise ValueError('Unexpected or duplicate audition identity')
            expected = ' '.join(text_chunks(texts[locale]))
            if row['expected'] != expected:
                raise ValueError('Candidates must use the exact same current text')
            reference = words(expected)
            computed_wer = edit_distance(reference, words(row['transcript'])) / max(1, len(reference))
            for key in ('duration', 'wordsPerMinute', 'wordErrorRate', 'clippedFraction'):
                if not isinstance(row[key], (int, float)) or not math.isfinite(row[key]):
                    raise ValueError('Non-finite diagnostic')
            if row['duration'] <= 0 or not 0 <= row['clippedFraction'] <= 1:
                raise ValueError('Invalid audio duration or clipping measure')
            if abs(row['wordErrorRate'] - computed_wer) > 1e-8:
                raise ValueError('Stale or inconsistent ASR word error measure')
            wpm = len(reference) * 60 / row['duration']
            if abs(row['wordsPerMinute'] - wpm) > 1e-5:
                raise ValueError('Stale or inconsistent speaking-rate measure')
            flags = []
            if computed_wer:
                flags.append('ASR-text-difference')
            if row['clippedFraction']:
                flags.append('measured-clipping')
            if not 100 <= wpm <= 180:
                flags.append('pace-outside-exploratory-100-180-wpm-band')
            if row.get('longestASRWordGapSeconds', 0) > 1.5:
                flags.append('long-ASR-word-gap')
            row.update(exactASRMatch=computed_wer == 0, diagnosticFlags=flags)
            grouped[locale][voice] = row
    if any(set(candidates) != set(VOICES) for candidates in grouped.values()):
        raise ValueError('Every locale requires all four distinct voice candidates')
    return {
        'schemaVersion': 1, 'assessment': 'same-text-ASR-and-acoustic-comparison',
        'warning': 'ASR, pace and clipping do not establish naturalness or native regional accent.',
        'narratorApproved': False, 'readyForApp': False, 'accentAssessment': 'not-established',
        'locales': [{'locale': locale,
                     'referenceTextSHA256': hashlib.sha256(texts[locale].encode()).hexdigest(),
                     'candidates': [grouped[locale][voice] for voice in VOICES]}
                    for locale in texts],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--texts', type=Path, required=True)
    parser.add_argument('--report', type=Path, action='append', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--mount', type=Path, required=True)
    args = parser.parse_args()
    mount = args.mount.resolve()
    if not os.path.ismount(mount) or not args.output.resolve().is_relative_to(mount):
        raise SystemExit('Mounted NAS output required; no local fallback')
    texts = json.loads(args.texts.read_text())
    reports = [json.loads(path.read_text()) for path in args.report]
    for report in reports:
        for row in report['samples']:
            path = Path(row['audio']).resolve()
            if not path.is_relative_to(mount):
                raise ValueError('Audition recordings must stay on the NAS')
            if hashlib.sha256(path.read_bytes()).hexdigest() != row['audioSHA256']:
                raise ValueError('Audio changed since independent ASR')
            metadata = json.loads(path.with_suffix('.narration.json').read_text())
            if metadata['textSHA256'] != hashlib.sha256(texts[row['locale']].encode()).hexdigest():
                raise ValueError('Narration source text changed')
            if (metadata['locale'], metadata['voice']) != (row['locale'], row['voice']):
                raise ValueError('Narration identity mismatch')
            with wave.open(str(path)) as audio:
                duration = audio.getnframes() / audio.getframerate()
            if abs(duration - row['duration']) > 1e-6:
                raise ValueError('Audio duration changed')
            asr = json.loads(path.with_suffix('.asr.json').read_text())
            timestamps = [word for segment in asr['segments'] for word in segment.get('words', [])]
            row['longestASRWordGapSeconds'] = max(
                (max(0, right['start'] - left['end']) for left, right in zip(timestamps, timestamps[1:])),
                default=0)
    result = compile_comparison(texts, reports)
    result['sourceReports'] = [{'path': str(path.resolve()),
                               'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
                              for path in args.report]
    with args.output.open('x', encoding='utf-8') as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write('\n')
    print(json.dumps({'report': str(args.output), 'locales': len(result['locales']),
                      'candidates': sum(len(row['candidates']) for row in result['locales']),
                      'narratorApproved': False}))


if __name__ == '__main__':
    main()
