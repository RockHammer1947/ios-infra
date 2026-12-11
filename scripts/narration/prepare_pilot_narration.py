#!/usr/bin/env python3
"""Prepare complete, source-pinned pilot narrations, never publication assets."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import unicodedata

from local_tts_runner import LANGUAGES, validated_payload
from validate_editorial_pilots import canonical, text_list, verify_pending_pilot, version_one


def pilot_payload(script, voice):
    version_one(script.get('schemaVersion'), 'script')
    if script.get('locale') not in LANGUAGES or type(script.get('chapter')) is not int \
            or script['chapter'] not in (1, 8, 38) \
            or script.get('mode') not in ('original', 'interpretation'):
        raise ValueError('Only current six-locale chapter 1/8/38 pilot scripts are accepted')
    if not isinstance(script.get('sourceSHA256'), str) \
            or not re.fullmatch(r'[0-9a-f]{64}', script['sourceSHA256']):
        raise ValueError('A pinned manuscript hash is required')
    lines = text_list(script.get('lines'), 'script lines')
    segments = text_list(script.get('segments'), 'script segments')
    text = canonical(lines)
    if canonical(segments) != text or hashlib.sha256(text.encode()).hexdigest() != script.get('scriptSHA256'):
        raise ValueError('Complete app speech coverage and its exact hash are required')
    if any(line != unicodedata.normalize('NFC', line) for line in lines):
        raise ValueError('Normalize the editorial source to NFC before synthesis')
    payload = {'locale': script['locale'], 'voice': voice, 'text': '\n'.join(lines),
               'seed': 42, 'chapter': script['chapter'], 'mode': script['mode'],
               'sourceSHA256': script['sourceSHA256'], 'scriptSHA256': script['scriptSHA256'],
               'purpose': 'editorial-pilot-not-for-publication'}
    validated_payload(payload)
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--book', type=Path, required=True)
    parser.add_argument('--drafts-root', type=Path, required=True)
    parser.add_argument('--scripts-root', type=Path, required=True)
    parser.add_argument('--narrators', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--mount', type=Path, required=True)
    parser.add_argument('--mode', nargs='+', choices=('original', 'interpretation'),
                        default=('original', 'interpretation'))
    args = parser.parse_args()
    mount = args.mount.resolve()
    if not os.path.ismount(mount) or not args.output.resolve().is_relative_to(mount):
        raise SystemExit('Mounted NAS output required; no local fallback')
    for path in (args.drafts_root, args.scripts_root, args.narrators):
        if not path.resolve().is_relative_to(mount):
            raise ValueError('Pilot manuscripts, scripts and narrator record must stay on NAS')
    selection = json.loads(args.narrators.read_bytes())
    if selection.get('narratorApproved') is not False or selection.get('readyForApp') is not False \
            or set(selection['voices']) != set(LANGUAGES):
        raise ValueError('Supply the explicit pending six-locale pilot baseline')
    comparison = Path(selection['diagnosticComparison']).resolve()
    if not comparison.is_file() or not comparison.is_relative_to(mount):
        raise ValueError('The source comparison must be pinned on NAS')
    if len(set(args.mode)) != len(args.mode):
        raise ValueError('Duplicate reading mode')
    checks, jobs = [], []
    for locale, voice in selection['voices'].items():
        for chapter in (1, 8, 38):
            manuscript = args.drafts_root / locale / f'chapter-{chapter:02d}.json'
            review = manuscript.with_name(f'chapter-{chapter:02d}.review.json')
            checks.append(verify_pending_pilot(args.book, manuscript, review, args.scripts_root))
            record = json.loads(review.read_bytes())
            directory = record.get('scriptsDirectory', f'{locale}-agent-ch{chapter:02d}-v1')
            for mode in args.mode:
                script_path = args.scripts_root / directory / f'chapter-{chapter:02d}-{mode}.script.json'
                payload = pilot_payload(json.loads(script_path.read_bytes()), voice)
                label = 'Text' if mode == 'original' else 'Reflection'
                jobs.append({
                    'title': f'Chang Dao pilot narration v1 · {locale} · ch{chapter:02d} · {label} · {voice}',
                    'request': {'assets': {'manuscript': str(manuscript.resolve()),
                                           'editorial_review': str(review.resolve()),
                                           'app_script': str(script_path.resolve())}, 'payload': payload}})
    batch = {'schema_version': 1,
             'defaults': {'provider': 'changdao-narration-qwen-24gib-v2', 'profile': 'default',
                          'assets': {'narrators': str(args.narrators.resolve()),
                                     'comparison': str(comparison),
                                     'chinese_source': str(args.book.resolve())}}, 'jobs': jobs}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    preflight = {'schemaVersion': 1, 'mechanicalChecks': checks, 'jobs': len(jobs),
                 'narratorApproved': False, 'readyForApp': False, 'fullBookSynthesis': False,
                 'comparisonSHA256': hashlib.sha256(comparison.read_bytes()).hexdigest(),
                 'narratorsSHA256': hashlib.sha256(args.narrators.read_bytes()).hexdigest()}
    with args.output.with_suffix('.preflight.json').open('x') as output:
        json.dump(preflight, output, ensure_ascii=False, indent=2)
    with args.output.open('x') as output:
        json.dump(batch, output, ensure_ascii=False, indent=2)
    print(json.dumps({'batch': str(args.output), 'jobs': len(jobs),
                      'manuscriptsChecked': len(checks), 'readyForApp': False}))


if __name__ == '__main__':
    main()
