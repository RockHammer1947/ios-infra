"""Stage an isolated, offline French iOS listening pilot, never a store candidate."""

import argparse
import json
from pathlib import Path
import re
import shutil
import tempfile

from private_qa_origin_outage import assemble_replay_content, digest, verify_replay_media


def stage(source, template, evidence, output, book_sha):
    if not re.fullmatch(r'[a-f0-9]{64}', book_sha):
        raise ValueError('Expected an independently pinned French edition SHA-256')
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    bodies, manifest, proof = verify_replay_media(source, evidence, 'fr-FR')
    with tempfile.TemporaryDirectory(prefix='.private-fr-pilot-', dir=output.parent) as temporary:
        draft = Path(temporary) / 'build'
        draft.mkdir(mode=0o700)
        assemble_replay_content(source, template, draft/'content', 'fr-FR')
        if digest((draft/'content/chapters-fr-FR.json').read_bytes()) != book_sha:
            raise ValueError('French edition does not match the reviewed book pin')
        app = draft/'app'
        app.mkdir(mode=0o700)
        for name in ['narration-qa-fr-FR.json', 'narration-qa-book-review.json']:
            shutil.copyfile(source/'app'/name, app/name)
        (app/'narration-qa-french-pilot.json').write_text(json.dumps({
            'kind': 'private-offline-listening-pilot', 'locale': 'fr-FR', 'chapter': 1,
        }))
        for reading in manifest['assets']:
            if reading['chapter'] != 1:
                continue
            mode = reading['mode']
            for kind, ext in [('audio', 'm4a'), ('timeline', 'json')]:
                target = app/f'narration-qa-offline-fr-ch01-{mode}.{ext}'
                target.write_bytes(bodies['/'+reading[kind]['path']])
        for item in app.iterdir():
            item.chmod(0o600)
        receipt = {**proof, 'kind': 'private-french-listening-pilot-stage',
                   'bookSHA256': book_sha, 'contentLocales': ['en-US', 'fr-FR'],
                   'embeddedChapter': 1, 'storeEligible': False}
        (draft/'verified-input.json').write_text(json.dumps(receipt, indent=2)+'\n')
        draft.rename(output)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'template', 'evidence', 'output']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--reviewed-book-sha256', required=True)
    args = parser.parse_args()
    result = stage(args.source, args.template, args.evidence, args.output, args.reviewed_book_sha256)
    print(json.dumps(result, indent=2))
