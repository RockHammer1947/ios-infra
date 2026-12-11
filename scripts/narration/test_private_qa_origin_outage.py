from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import private_qa_origin_outage as replay


def fixture(root):
    stage = root / 'stage'
    qa = root / 'qa'
    (stage / 'app').mkdir(parents=True)
    qa.mkdir()
    rows, receipts = [], []
    for mode in ('original', 'interpretation'):
        script = sha256(mode.encode()).hexdigest()
        row = {'locale': 'de-DE', 'chapter': 1, 'mode': mode, 'duration': 1.0, 'scriptSHA256': script}
        for kind in ('audio', 'timeline'):
            path = mode + '-' + kind
            data = ((mode + ' voice').encode() if kind == 'audio' else
                    json.dumps({'scriptSHA256': script, 'duration': 1.0}).encode())
            (qa / path).write_bytes(data)
            asset = {'path': path, 'bytes': len(data), 'sha256': sha256(data).hexdigest()}
            row[kind] = {**asset, 'chunks': [{'offset': 0, 'size': len(data), 'sha256': asset['sha256']}]}
            receipts.append({**asset, 'rangeReadback': 206, 'unauthorized': 404})
        rows.append(row)
    catalogs = [{k: v for k, v in row.items() if k != 'locale'} for row in rows]
    plan = {'kind': 'private-listening-qa-only', 'readyForAppStore': False, 'readings': rows}
    receipt = {'kind': 'private-listening-qa-transport', 'readyForAppStore': False,
               'bucket': 'changdao-narration-qa', 'objects': receipts}
    catalog = {'publicationStatus': 'private-listening-qa-only',
               'manifest': {'locale': 'de-DE', 'assets': catalogs}}
    return stage, qa, plan, receipt, catalog


def store(stage, qa, plan, receipt, catalog):
    for path, value in ((stage / 'app/narration-qa-de-DE.json', catalog),
                        (qa / 'preview-plan.json', plan), (qa / 'cloudflare-receipt.json', receipt)):
        path.write_text(json.dumps(value))


class VerifyOriginOutageInputTests(unittest.TestCase):
    def test_french_replay_keeps_exact_french_and_english_only(self):
        with TemporaryDirectory() as temp:
            private, template, output = [Path(temp) / name for name in ('private', 'template', 'output')]
            for directory in (private, template):
                (directory/'content').mkdir(parents=True)
            english = b'{"chapters": []}'
            french = json.dumps({'chapters': [{'number': n} for n in range(1, 82)]}).encode()
            (template/'content/chapters-en.json').write_bytes(english)
            (private/'content/chapters-fr-FR.json').write_bytes(french)
            (private/'content/chapters-de-DE.json').write_bytes(b'{}')
            (private/'content/content-manifest.json').write_text(json.dumps({
                'editions': [{'locale': 'de-DE'}, {'locale': 'fr-FR', 'speech': {'quotePrefix': 'Le texte dit : '}}]
            }))
            (template/'content/content-manifest.json').write_text(json.dumps({
                'editions': [{'locale': 'en-US', 'sha256': sha256(english).hexdigest()}]
            }))
            with patch.object(replay, 'ENGLISH_BOOK_SHA256', sha256(english).hexdigest()):
                replay.assemble_replay_content(private, template, output, 'fr-FR')
            self.assertEqual((output/'chapters-en.json').read_bytes(), english)
            self.assertEqual((output/'chapters-fr-FR.json').read_bytes(), french)
            self.assertFalse((output/'chapters-de-DE.json').exists())
            self.assertEqual([e['locale'] for e in json.loads((output/'content-manifest.json').read_bytes())['editions']],
                             ['en-US', 'fr-FR'])

    def test_replay_adds_pinned_english_without_mutating_private_stage(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            private, template, output = [root / name for name in ('private', 'template', 'output')]
            (private / 'content').mkdir(parents=True)
            (template / 'content').mkdir(parents=True)
            english = b'{"chapters": []}'
            (template / 'content/chapters-en.json').write_bytes(english)
            with patch.object(replay, 'ENGLISH_BOOK_SHA256', sha256(english).hexdigest()):
                replay.assemble_replay_content(private, template, output)
            self.assertEqual((output / 'chapters-en.json').read_bytes(), english)
            self.assertFalse((private / 'content/chapters-en.json').exists())

    def test_unpinned_template_english_fails_before_copy(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            private, template, output = [root / name for name in ('private', 'template', 'output')]
            (private / 'content').mkdir(parents=True)
            (template / 'content').mkdir(parents=True)
            (template / 'content/chapters-en.json').write_bytes(b'edited English')
            with self.assertRaisesRegex(ValueError, 'shipped English'):
                replay.assemble_replay_content(private, template, output)
            self.assertFalse(output.exists())

    def test_exact_catalog_bytes_and_readback(self):
        with TemporaryDirectory() as temp:
            stage, qa, plan, receipt, catalog = fixture(Path(temp))
            store(stage, qa, plan, receipt, catalog)
            report = replay.verify_replay_media(stage, qa)[2]
            self.assertEqual(report['locale'], 'de-DE')
            self.assertEqual(report['chapter'], 1)
            self.assertEqual(report['assetsChecked'], 4)
            self.assertEqual(report['chunksChecked'], 4)
            self.assertFalse(report['iosUIExecuted'])

    def test_same_catalog_path_does_not_authorize_stale_asset(self):
        with TemporaryDirectory() as temp:
            stage, qa, plan, receipt, catalog = fixture(Path(temp))
            # Copy out so the known plan does not change as well.
            first = catalog['manifest']['assets'][0]
            first['audio'] = {**first['audio'], 'sha256': '0' * 64}
            store(stage, qa, plan, receipt, catalog)
            with self.assertRaisesRegex(ValueError, 'catalog.*exact'):
                replay.verify_replay_media(stage, qa)

    def test_corrupt_chunk_hash_and_wrong_range_status_rejected(self):
        for defect in ('chunk', 'range'):
            with self.subTest(defect=defect), TemporaryDirectory() as temp:
                stage, qa, plan, receipt, catalog = fixture(Path(temp))
                if defect == 'chunk':
                    plan['readings'][0]['audio']['chunks'][0]['sha256'] = '0' * 64
                else:
                    receipt['objects'][0]['rangeReadback'] = 200
                store(stage, qa, plan, receipt, catalog)
                with self.assertRaisesRegex(ValueError, 'chunk|receipt'):
                    replay.verify_replay_media(stage, qa)


if __name__ == '__main__':
    unittest.main()
