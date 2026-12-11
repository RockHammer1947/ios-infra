"""Produce a non-executable French-only worklist from the pinned book and QA ledger."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from audit_audio import words
from guarded_tts_runner import bounded_chunks
from production_capacity import MODEL, SCENARIOS, project_group
from production_preflight import inventory, load_json, pin, within
from segmented_audio_audit import write_json


LOCALE = 'fr-FR'
MODES = ('original', 'interpretation')
EXPECTED = {(chapter, mode) for chapter in range(1, 82) for mode in MODES}
PILOT = (1, 8, 38)


def reading_key(row):
    if row.get('locale') != LOCALE or type(row.get('chapter')) is not int:
        raise ValueError('Only explicit French chapter readings are allowed')
    return row['chapter'], row.get('mode')


def index(rows, label):
    result = {reading_key(row): row for row in rows}
    if len(result) != len(rows) or set(result) != EXPECTED:
        raise ValueError(f'{label} must cover the exact 162 French readings')
    return result


def make_worklist(source, qa, capacity, queued):
    edition = source['editions'][LOCALE]
    current = index(edition['items'], 'Current inventory')
    samples = index(qa['readings'], 'Technical QA')
    if qa.get('kind') != 'narration-technical-qa-report' or qa['sourceEditions'] != {LOCALE: edition['editionSHA256']}:
        raise ValueError('Rebuild the technical QA ledger for the current edition')
    if capacity['kind'] != 'narration-capacity-estimate-not-approval':
        raise ValueError('Expected retained diagnostic timing only')
    if qa.get('readyForApp') is not False or capacity.get('readyForApp') is not False \
            or queued.get('productionApproval') is not False:
        raise ValueError('Do not confuse diagnostic inputs with approved release material')
    existing = {reading_key({**r, 'locale': LOCALE}): r for r in queued['readings']}
    if queued['locale'] != LOCALE or queued['voice'] != 'Aiden' or queued['seed'] != 42 \
            or queued['minimumAvailableGiB'] < 24 or queued['frEditionSHA256'] != edition['editionSHA256'] \
            or set(existing) != {(8, 'interpretation'), (38, 'interpretation')} or len(queued['readings']) != 2:
        raise ValueError('Use just the existing guarded French diagnostic pair')
    rows = []
    for k in sorted(EXPECTED, key=lambda item: (item[0], MODES.index(item[1]))):
        item, sample = current[k], samples[k]
        text = '\n'.join(item['lines'])
        text_hash = hashlib.sha256(text.encode()).hexdigest()
        if text_hash != item['textSHA256'] or sample['scriptSHA256'] != item['scriptSHA256']:
            raise ValueError('A worklist entry mixes revisions')
        chunks = bounded_chunks(text)
        if not chunks or ' '.join(' '.join(chunks).split()) != ' '.join(text.split()):
            raise ValueError('Guarded chunking did not preserve the word sequence')
        state = sample['state']
        if state not in ('alignment-review', 'technical-package-pass', 'missing-input'):
            raise ValueError(f'{k}: unexpected QA state; investigate before transferring work')
        if k in existing:
            pair = existing[k]
            if pair['scriptSHA256'] != item['scriptSHA256'] or pair['chunks'] != len(chunks) or state != 'missing-input':
                raise ValueError('An already queued reading needs fresh reconciliation')
            action = 'existing-guarded-diagnostic-do-not-duplicate'
        elif state != 'missing-input':
            action = 'verify-retained-diagnostic-before-possible-reuse'
        else:
            action = 'no-current-audio-in-verified-ledger'
        lengths = [len(c.split()) for c in chunks]
        rows.append({'chapter': k[0], 'mode': k[1], 'scriptSHA256': item['scriptSHA256'],
                     'textSHA256': text_hash, 'sourceSHA256': item['sourceSHA256'],
                     'normalizedWordTokens': len(words(text)), 'guardedPassages': len(chunks),
                     'maximumWhitespaceWordsInPassage': max(lengths),
                     'passagesAboveTarget': [{'passage': i, 'words': count} for i, count in enumerate(lengths, 1)
                                             if count > 45],
                     'diagnosticState': state, 'nextAction': action})
    waves = []
    remaining = [n for n in range(1, 82) if n not in PILOT]
    for chapters in [list(PILOT)] + [remaining[i:i+10] for i in range(0, len(remaining), 10)]:
        scoped = [r for r in rows if r['chapter'] in chapters]
        waves.append({'step': len(waves)+1, 'chapters': chapters, 'readings': len(scoped),
                      'guardedPassages': sum(r['guardedPassages'] for r in scoped),
                      'nextActions': dict(Counter(r['nextAction'] for r in scoped))})
    estimates = {}
    for mode in MODES:
        observed = [r for r in capacity['pilotSamples'] if r['locale'] == LOCALE and r['mode'] == mode and r['voice'] == 'Aiden']
        if len({r['chapter'] for r in observed}) != len(observed):
            raise ValueError('Timing references must not double-count a chapter')
        estimates[mode] = project_group(sum(r['normalizedWordTokens'] for r in rows if r['mode'] == mode), observed)
    total_audio = {k: sum(r['audioSeconds'][k] for r in estimates.values()) for k in SCENARIOS}
    return {'schemaVersion': 1, 'kind': 'french-first-worklist-never-enqueue', 'locale': LOCALE,
            'editionSHA256': edition['editionSHA256'], 'coreMapSHA256': source['coreMap']['sha256'],
            'modelSpeedReference': MODEL, 'readings': rows, 'waves': waves,
            'normalizedWordTokens': sum(r['normalizedWordTokens'] for r in rows),
            'guardedPassages': sum(r['guardedPassages'] for r in rows),
            'wave1OnlyExistingDiagnosticPair': True, 'runtimeAccepted': False, 'queueSubmitted': False,
            'readyForApp': False, 'nominalEstimates': {'perMode': estimates, 'totalAudioSeconds': total_audio,
                'rawPCMBytes': {k: round(n*48_000) for k, n in total_audio.items()},
                'aac48kbpsBytes': {k: round(n*6000) for k, n in total_audio.items()},
                'limitations': 'Historical whole-reading rates only; guarded passage overhead, rechecks, QA and queue waits excluded.'}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('book', 'core-map', 'storage', 'qa', 'capacity', 'guarded-pair', 'out'):
        parser.add_argument('--'+field, type=Path, required=True)
    args = parser.parse_args()
    mount = Path('/Volumes/local')
    if not mount.is_mount():
        raise ValueError('Mount NAS first; do not create a local replacement')
    root = within(args.storage, [mount], 'French workspace')
    core, qa, capacity, pair, out = (within(getattr(args, k), [root], k) for k in
                                      ('core_map', 'qa', 'capacity', 'guarded_pair', 'out'))
    inputs = {p.name: pin(p, root) for p in (core, qa, capacity, pair)}
    doc = make_worklist(inventory(args.book, core, root), *(load_json(p) for p in (qa, capacity, pair)))
    if any(pin(p, root) != inputs[p.name] for p in (core, qa, capacity, pair)):
        raise ValueError('Inputs changed while preparing the diagnostic worklist')
    doc['inputs'] = inputs
    write_json(out, doc)
    print(json.dumps({k: doc[k] for k in ('locale', 'normalizedWordTokens', 'guardedPassages', 'queueSubmitted')}))
