"""Merge editorial selections and optionally stage the exact subset for Swift verification."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from editorial_decision_packet import get, index_packet, verify_return
from localize_content import EDITIONS
from package_reading import file_sha256
from production_preflight import MAX_JSON_BYTES, core_rows, load_json, parse_json_bytes, within
from reconcile_editorial_preview import run as reconcile_swift
from segmented_audio_audit import write_json
from stage_editorial_proposals import patch, spoken


def merge(current, older, responses):
    items = index_packet(current)
    packets = {current['packetSHA256']: (current, items)}
    for packet in older:
        old_items = index_packet(packet)
        if packet['packetSHA256'] in packets:
            raise ValueError('Duplicate trusted editorial packet')
        packets[packet['packetSHA256']] = packet, old_items
    observations = defaultdict(list)
    for ordinal, response in enumerate(responses, 1):
        fingerprint = response.get('packetSHA256') if isinstance(response, dict) else None
        if not isinstance(fingerprint, str) or fingerprint not in packets:
            raise ValueError('Selection references an unrecognized packet')
        packet, packet_items = packets[fingerprint]
        verify_return(packet, response)
        for choice in response['selections']:
            proposal = choice['id']
            if choice['choice'] == 'pending':
                continue
            if (packet_items[proposal] != items.get(proposal) or
                    packet['pins']['chineseBookSHA256'] != current['pins']['chineseBookSHA256']):
                raise ValueError(f'{proposal}: older choice is for a changed passage or source book')
            observations[proposal].append({'response': ordinal, 'choice': choice['choice'], 'notes': choice['notes'].strip()})
    result = []
    for proposal, item in items.items():
        picks = observations[proposal]
        choices = {pick['choice'] for pick in picks}
        if not choices:
            action = 'pending'
        elif len(choices) > 1:
            action = 'conflict'
        elif choices == {'adopt'}:
            # Notes can qualify adoption; never erase or interpret them automatically.
            action = 'adopt-with-notes-review' if any(pick['notes'] for pick in picks) else 'adopt-requested'
        else:
            action = 'retain-requested' if choices == {'retain'} else 'revise-requested'
        result.append({'id': proposal, 'batch': item['batch'], 'locale': item['locale'], 'chapter': item['chapter'],
                       'action': action, 'selections': picks})
    return result


def selected_impact(packet, actions, proposals, rows, preview, candidates=None):
    items = {item['id']: item for item in packet['items']}
    patch_by_id = {change['id']: change for change in proposals}
    if len(patch_by_id) != len(proposals) or patch_by_id.keys() != items.keys():
        raise ValueError('Current proposal definitions do not match the packet')
    qa = {(r['locale'], r['chapter'], r['mode']) for r in preview['readings']}
    groups = defaultdict(list)
    for action in actions:
        if action['action'] == 'adopt-requested':
            groups[(action['locale'], action['chapter'])].append(action['id'])
    touched, changed = [], []
    for (locale, chapter), ids in sorted(groups.items()):
        row = rows[f'manuscripts/{locale}/chapter-{chapter:02d}.json']
        before = row['document']
        for proposal in ids:
            change, item = patch_by_id[proposal], items[proposal]
            if row['current']['sha256'] != item['currentManuscriptSHA256'] or (
                    get(before, change['path']) != item['before'] or
                    get(patch(before, [change]), change['path']) != item['after']):
                raise ValueError(f'{proposal}: source has changed since selection')
        candidate = patch(before, [patch_by_id[p] for p in ids])
        if candidates is not None:
            candidates[(locale, chapter)] = candidate
        old, new = spoken(before, locale), spoken(candidate, locale)
        touched.append({'locale': locale, 'chapter': chapter, 'proposalIDs': ids})
        for mode in old:
            if old[mode] != new[mode]:
                changed.append({'locale': locale, 'chapter': chapter, 'mode': mode,
                                'privateQAPreviewWouldBeStale': (locale, chapter, mode) in qa})
    return touched, changed


def verify_selected_readings(readback, touched, predicted):
    keys = {(row['locale'], row['chapter'], row['mode']) for row in readback['readings']}
    expected = {(row['locale'], row['chapter'], mode) for row in touched
                for mode in ('original', 'interpretation')}
    changes = [{'locale': row['locale'], 'chapter': row['chapter'], 'mode': row['mode'],
                'privateQAPreviewWouldBeStale': row['privateQA'] == 'old-preview-would-not-match'}
               for row in readback['readings'] if row['spokenTextChanged']]
    order = lambda row: (row['locale'], row['chapter'], row['mode'])
    if keys != expected or len(readback['readings']) != len(expected) or (
            sorted(changes, key=order) != sorted(predicted, key=order)):
        raise ValueError('Swift export does not confirm the exact selected subset and playback impact')


def stage_selected(root, core, preview, directory, packet, preview_hash, response_hashes, candidates, touched,
                   predicted, proposals):
    if not candidates:
        raise ValueError('No unqualified adoptions to stage')
    # New diagnostic path only. A failed build never writes a sealed stage.json.
    directory.mkdir()
    selected = {p for row in touched for p in row['proposalIDs']}
    subset = directory/'selected-proposals.json'
    write_json(subset, {'schemaVersion': 1, 'kind': 'selected-editorial-draft-subset-not-approval',
                        'chapters': sorted({chapter for _, chapter in candidates}),
                        'patches': [p for p in proposals if p['id'] in selected]})
    core_hash = packet['pins']['coreMapSHA256']
    write_json(directory/'review.json', {'coreMapSHA256': core_hash,
               'proposalSHA256': file_sha256(subset), 'approvedForRelease': False})
    repo = Path(__file__).resolve().parents[2]
    with TemporaryDirectory(prefix='changdao-swift-editorial-') as temporary:
        exporter = Path(temporary)/'export'
        sources = [repo/'Modules/Audio/Sources/SpeechScript.swift', repo/'scripts/narration/export_scripts.swift']
        source_pins = {str(p.relative_to(repo)): file_sha256(p) for p in sources}
        subprocess.run(['/usr/bin/xcrun', 'swiftc', *map(str, sources), '-o', str(exporter)], check=True)

        def export(entry):
            (locale, chapter), candidate = entry
            stem = f'chapter-{chapter:02d}'
            manuscript = directory/locale/f'{stem}.proposal.json'
            write_json(manuscript, candidate)
            args = [exporter, '--storage-mount', '/Volumes/local', '--input', manuscript,
                    '--output', directory/'swift'/locale/stem, '--locale', locale,
                    '--quote-prefix', EDITIONS[locale]['prefix']]
            subprocess.run(list(map(str, args)), check=True, capture_output=True, text=True)
            return {'locale': locale, 'chapter': chapter, 'relativePath': str(manuscript.relative_to(directory)),
                    'sha256': file_sha256(manuscript)}

        # Create each shared locale directory before starting workers.
        for locale in sorted({locale for locale, _ in candidates}):
            (directory/locale).mkdir()
        with ThreadPoolExecutor(max_workers=3) as pool:
            manuscripts = list(pool.map(export, sorted(candidates.items())))
        if source_pins != {str(p.relative_to(repo)): file_sha256(p) for p in sources}:
            raise ValueError('Swift sources changed during export')
        exporter_sha256 = file_sha256(exporter)
    readback = reconcile_swift(root, core, preview, [(subset, directory)])
    if readback['coreMapSHA256'] != core_hash or readback['privateQAPlanSHA256'] != preview_hash:
        raise ValueError('Pinned core or QA plan changed while exporting')
    verify_selected_readings(readback, touched, predicted)
    write_json(directory/'swift-readback.json', readback)
    write_json(directory/'stage.json', {'schemaVersion': 1, 'kind': 'selected-editorial-stage-not-approval',
        'packetSHA256': packet['packetSHA256'], 'responseSHA256s': response_hashes, 'coreMapSHA256': core_hash,
        'privateQAPlanSHA256': preview_hash,
        'selectedProposalSHA256': file_sha256(subset), 'swiftSourceSHA256s': source_pins,
        'swiftExporterSHA256': exporter_sha256, 'swiftReadbackSHA256': file_sha256(directory/'swift-readback.json'),
        'manuscripts': manuscripts, 'selectedSubsetSwiftVerified': True,
        'verifiedReadings': len(readback['readings']), 'spokenReadingsThatWouldChange': len(predicted),
        'releaseApproval': False, 'changesApplied': False})
    return directory/'stage.json'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('root', 'book', 'core-map', 'preview', 'reconciliation', 'packet', 'output'):
        parser.add_argument('--'+field, type=Path, required=True)
    parser.add_argument('--older-packet', type=Path, action='append', default=[])
    parser.add_argument('--response', type=Path, action='append', required=True)
    parser.add_argument('--proposal', type=Path, action='append', required=True)
    parser.add_argument('--candidate-directory', type=Path, help='Optional, fresh NAS path for verified draft files')
    args = parser.parse_args()
    if not Path('/Volumes/local').is_mount():
        raise ValueError('Mounted NAS required')
    root = within(args.root, ['/Volumes/local'], 'project root')
    core, preview, reconciliation, current_file = (within(p, [root], 'current editorial evidence') for p in
                                                    (args.core_map, args.preview, args.reconciliation, args.packet))
    trusted = [within(p, [root], 'prior local review packet') for p in args.older_packet]
    current = load_json(current_file)
    expected = current['pins']
    preview_hash = file_sha256(preview)
    if (expected['coreMapSHA256'] != file_sha256(core) or expected['chineseBookSHA256'] != file_sha256(args.book)
            or expected['proposalSHA256s'] != [file_sha256(p) for p in args.proposal]
            or expected['reconciliationSHA256'] != file_sha256(reconciliation)
            or load_json(reconciliation)['privateQAPlanSHA256'] != preview_hash):
        raise ValueError('Current source pins no longer match the review packet')
    raw, response_hashes = [], []
    for response_file in args.response:
        with response_file.open('rb') as stream:
            data = stream.read(MAX_JSON_BYTES + 1)
        if len(data) > MAX_JSON_BYTES:
            raise ValueError('Selection JSON exceeds the bounded metadata size')
        raw.append(parse_json_bytes(data))
        response_hashes.append(sha256(data).hexdigest())
    actions = merge(current, [load_json(p) for p in trusted], raw)
    proposals = [row for p in args.proposal for row in load_json(p)['patches']]
    output = args.output.resolve()
    if output.exists():
        raise ValueError('Choose a fresh plan output path')
    candidates = {} if args.candidate_directory else None
    touched, changed = selected_impact(current, actions, proposals, core_rows(core, root), load_json(preview), candidates)
    stage = None
    if args.candidate_directory:
        directory = within(args.candidate_directory, [root], 'candidate stage')
        if output == directory or output.is_relative_to(directory):
            raise ValueError('Intake plan output must be separate from candidate files')
        stage = stage_selected(root, core, preview, directory, current, preview_hash, response_hashes,
                               candidates, touched, changed, proposals)
    counts = dict(Counter(row['action'] for row in actions))
    write_json(output, {'schemaVersion': 1, 'kind': 'editorial-selection-intake-plan-not-approval',
                        'packetSHA256': current['packetSHA256'], 'previewPlanSHA256': preview_hash,
                        'responseSHA256s': response_hashes, 'counts': counts,
                        'actions': actions, 'touchedManuscriptsIfAdopted': touched,
                        'predictedSpokenChanges': changed, 'selectedSubsetSwiftVerified': stage is not None,
                        **({'candidateStageSHA256': file_sha256(stage)} if stage is not None else {}),
                        'releaseApproval': False, 'changesApplied': False})
    print(counts)


if __name__ == '__main__':
    main()
