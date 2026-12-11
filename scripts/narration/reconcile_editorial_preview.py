"""Read back editorial drafts against the exact audio currently in private QA."""

import argparse
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from hashlib import sha256
from pathlib import Path

from guarded_tts_runner import bounded_chunks
from local_tts_runner import text_chunks
from package_reading import canonical_text, file_sha256
from production_preflight import load_json, within
from segmented_audio_audit import write_json
from stage_editorial_proposals import patch, spoken


def reading_key(item):
    return item['locale'], item['chapter'], item['mode']


def index(rows, key):
    result = {key(row): row for row in rows}
    if len(result) != len(rows):
        raise ValueError('Duplicate source or preview identity')
    return result


def chunk_forecast(a, b):
    by_text = defaultdict(list)
    for i, text in enumerate(a):
        by_text[text].append(i)
    same = [i for i, text in enumerate(b) if i < len(a) and a[i] == text]
    different = [i for i in range(len(b)) if i not in same]
    return {'oldChunkCount': len(a), 'newChunkCount': len(b),
            # Qwen seeds per chunk index. Shifted text is not equivalent.
            'sameIndexTextMatches': same, 'differentOrNewChunkIndices': different,
            'sameTextOnlyAtOtherIndices': {str(i): by_text[b[i]] for i in different if b[i] in by_text},
            'chunkIndicesAreZeroBased': True, 'needsFullReadingAlignmentReview': True, 'reuseApproved': False}


def spoken_work_scope(current, proposed):
    """Local planning only; a same-index match is not approved PCM reuse."""
    old, new = current['segments'], proposed['segments']
    changes = []
    for action, start, end, first, last in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if action != 'equal':
            changes.append({'action': action, 'oldIndex': start, 'newIndex': first,
                            'oldSegments': old[start:end], 'newSegments': new[first:last]})
    a, b = ('\n'.join(script['lines']) for script in (current, proposed))
    def forecast(split):
        try:
            return {'available': True, **chunk_forecast(split(a), split(b))}
        except ValueError as error:
            # Render feasibility is separate from accepting editorial text.
            return {'available': False, 'reason': str(error), 'reuseApproved': False}

    return {'swiftSegmentChanges': changes,
            'guardedQwenChunkForecast': forecast(bounded_chunks),
            'legacyQwenChunkForecast': forecast(text_chunks)}


def compare_reading(current, proposed, before, after, qa_hash):
    if reading_key(current) != reading_key(proposed) or (current['lines'], proposed['lines']) != (before, after):
        raise ValueError('Swift exports do not match their manuscript or reading identity')
    old_hash, new_hash = current['scriptSHA256'], proposed['scriptSHA256']
    for script in (current, proposed):
        text = canonical_text(script['lines'])
        if canonical_text(script['segments']) != text or sha256(text.encode()).hexdigest() != script['scriptSHA256']:
            raise ValueError('Swift segment text or spoken digest is not independently reproducible')
    changed = old_hash != new_hash
    if not changed and current['segments'] != proposed['segments']:
        raise ValueError('Swift line, segment or digest comparison is inconsistent')
    if qa_hash is not None and qa_hash != old_hash:
        raise ValueError('Private QA preview is already stale for this reading')
    preview = ('not-in-private-qa' if qa_hash is None else
               'old-preview-would-not-match' if changed else 'preview-spoken-text-unchanged')
    return {'currentSpokenSHA256': old_hash, 'proposedSpokenSHA256': new_hash,
            'spokenTextChanged': changed, 'privateQA': preview,
            **({'localWorkScope': spoken_work_scope(current, proposed)} if changed else {})}


def run(root, core_path, preview_path, batches):
    core, preview = load_json(core_path), load_json(preview_path)
    core_hash = file_sha256(core_path)
    files, qa = index(core['files'], lambda r: r['key']), index(preview['readings'], reading_key)

    def pinned(key):
        file = files[key]
        path = within(file['currentPath'], [root], 'current core source')
        if file_sha256(path) != file['sha256']:
            raise ValueError(f'Current core source changed: {key}')
        return load_json(path), file['sha256']

    rows, patches_seen, chapters_seen, evidence = [], set(), set(), []
    for proposal_path, directory in batches:
        proposal, review = load_json(proposal_path), load_json(directory/'review.json')
        if (review['coreMapSHA256'] != core_hash or review['proposalSHA256'] != file_sha256(proposal_path)
                or review['approvedForRelease'] is not False):
            raise ValueError('Draft review is not pinned to this proposal and core map')
        groups = defaultdict(list)
        for change in proposal['patches']:
            if change['id'] in patches_seen:
                raise ValueError('Duplicate proposal ID')
            patches_seen.add(change['id'])
            groups[(change['locale'], change['chapter'])].append(change)
        evidence.append({'proposalSHA256': file_sha256(proposal_path), 'reviewSHA256': file_sha256(directory/'review.json')})
        for (locale, chapter), changes in groups.items():
            if (locale, chapter) in chapters_seen:
                raise ValueError('Overlapping batches require a fresh combined draft')
            chapters_seen.add((locale, chapter))
            stem = f'chapter-{chapter:02d}'
            current, current_hash = pinned(f'manuscripts/{locale}/{stem}.json')
            candidate_file = within(directory/locale/f'{stem}.proposal.json', [directory], 'candidate manuscript')
            candidate, candidate_hash = load_json(candidate_file), file_sha256(candidate_file)
            if patch(current, changes) != candidate:
                raise ValueError('Draft manuscript is not the exact proposed patch')
            old_lines, new_lines = spoken(current, locale), spoken(candidate, locale)
            for mode in old_lines:
                name = f'{stem}-{mode}.script.json'
                current_script, _ = pinned(f'scripts/{locale}/{name}')
                locations = [p for p in [directory/'swift'/locale/stem/name,
                                         directory/locale/f'{stem}-draft-speech'/name] if p.is_file()]
                if len(locations) != 1:
                    raise ValueError(f'Expected one draft Swift export: {locale}/{name}')
                draft_path = within(locations[0], [directory], 'candidate Swift export')
                draft = load_json(draft_path)
                if (current_script['sourceSHA256'], draft['sourceSHA256']) != (current_hash, candidate_hash):
                    raise ValueError('Swift exports belong to different manuscript bytes')
                key = locale, chapter, mode
                status = compare_reading(current_script, draft, old_lines[mode], new_lines[mode],
                                         qa.get(key, {}).get('scriptSHA256'))
                rows.append({'locale': locale, 'chapter': chapter, 'mode': mode,
                             'proposalIDs': [p['id'] for p in changes], 'draftSwiftSHA256': file_sha256(draft_path), **status})

    counts = Counter(row['privateQA'] for row in rows)
    return {'schemaVersion': 1, 'kind': 'editorial-private-preview-impact-dry-run', 'accepted': False,
            'coreMapSHA256': core_hash, 'privateQAPlanSHA256': file_sha256(preview_path), 'evidence': evidence,
            'proposals': len(patches_seen), 'draftManuscripts': len(chapters_seen), 'readings': rows,
            'spokenReadingsThatWouldChange': sum(r['spokenTextChanged'] for r in rows),
            'privateQACountsAmongProposedManuscripts': dict(counts), 'privateQATotal': len(qa),
            'privateQAStillMatchingIfAllAccepted': len(qa)-counts['old-preview-would-not-match']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('root', 'core-map', 'private-preview', 'output'):
        parser.add_argument('--'+field, type=Path, required=True)
    parser.add_argument('--batch', nargs=2, type=Path, required=True, action='append', metavar=('PROPOSALS', 'ARTIFACTS'))
    args = parser.parse_args()
    if not Path('/Volumes/local').is_mount():
        raise ValueError('Mounted NAS required')
    root = within(args.root, ['/Volumes/local'], 'project root')
    core, preview, output = (within(p, [root], 'project evidence') for p in
                             (args.core_map, args.private_preview, args.output))
    if output.exists():
        raise ValueError('Choose a fresh output path')
    report = run(root, core, preview, [(p, within(d, [root], 'draft artifacts')) for p, d in args.batch])
    write_json(output, report)
    print({k: v for k, v in report.items() if k in ('proposals', 'draftManuscripts', 'spokenReadingsThatWouldChange',
                                                   'privateQAStillMatchingIfAllAccepted')})


if __name__ == '__main__':
    main()
