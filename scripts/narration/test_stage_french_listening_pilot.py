from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import stage_french_listening_pilot as pilot
from test_private_qa_origin_outage import fixture, store


class FrenchListeningPilotTests(unittest.TestCase):
    def make_stage(self, root):
        source, evidence, plan, receipt, catalog = fixture(root)
        for row in plan['readings']:
            row['locale'] = 'fr-FR'
        catalog['manifest']['locale'] = 'fr-FR'
        store(source, evidence, plan, receipt, catalog)
        (source/'app/narration-qa-de-DE.json').rename(source/'app/narration-qa-fr-FR.json')
        (source/'app/narration-qa-de-DE.json').write_bytes(b'excluded')
        (source/'app/narration-qa-book-review.json').write_bytes(b'{}')
        (source/'content').mkdir()
        french = json.dumps({'chapters': [{'number': n} for n in range(1, 82)]}).encode()
        (source/'content/chapters-fr-FR.json').write_bytes(french)
        (source/'content/chapters-de-DE.json').write_bytes(b'excluded')
        (source/'content/content-manifest.json').write_text(json.dumps({'editions': [{'locale': 'fr-FR'}, {'locale': 'de-DE'}]}))
        template = root/'template'
        (template/'content').mkdir(parents=True)
        english = b'{"chapters": []}'
        english_sha = sha256(english).hexdigest()
        (template/'content/chapters-en.json').write_bytes(english)
        (template/'content/content-manifest.json').write_text(json.dumps({'editions': [{'locale': 'en-US', 'sha256': english_sha}]}))
        return source, template, evidence, english_sha, sha256(french).hexdigest()

    def test_only_french_samples_and_two_books(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, template, evidence, english, french = self.make_stage(root)
            output = root/'result'
            with patch('private_qa_origin_outage.ENGLISH_BOOK_SHA256', english):
                receipt = pilot.stage(source, template, evidence, output, french)
                with self.assertRaises(FileExistsError):
                    pilot.stage(source, template, evidence, output, french)
            self.assertFalse(receipt['productionApproval'])
            self.assertFalse(receipt['storeEligible'])
            self.assertEqual(receipt['assetsChecked'], 4)
            self.assertEqual({p.name for p in (output/'content').iterdir()},
                             {'chapters-en.json', 'chapters-fr-FR.json', 'content-manifest.json'})
            self.assertEqual({p.name for p in (output/'app').glob('*.m4a')}, {
                f'narration-qa-offline-fr-ch01-{mode}.m4a' for mode in ('original', 'interpretation')})
            self.assertFalse((output/'app/narration-qa-de-DE.json').exists())
            self.assertEqual((output/'app/narration-qa-offline-fr-ch01-interpretation.m4a').read_bytes(),
                             (evidence/'interpretation-audio').read_bytes())

    def test_changed_book_or_media_cannot_leave_partial_stage(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, template, evidence, english, french = self.make_stage(root)
            output = root/'result'
            with patch('private_qa_origin_outage.ENGLISH_BOOK_SHA256', english):
                with self.assertRaisesRegex(ValueError, 'reviewed book pin'):
                    pilot.stage(source, template, evidence, output, '0'*64)
                self.assertFalse(output.exists())
                (evidence/'original-audio').write_bytes(b'corrupt')
                with self.assertRaisesRegex(ValueError, 'match their receipt'):
                    pilot.stage(source, template, evidence, output, french)
                self.assertFalse(output.exists())
