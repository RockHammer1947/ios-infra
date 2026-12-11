from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from verify_private_qa_catalog_playback import verify


class PrivateCatalogPlaybackTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.cache = Path(temporary.name)
        self.paths = []
        assets = []
        for name, content in [('audio.m4a', b'compressed-audio'), ('cues.json', b'word-cues')]:
            digest = sha256(content).hexdigest()
            file = self.cache/f'asset-{digest}'/'asset'
            file.parent.mkdir()
            file.write_bytes(content)
            self.paths.append(file)
            assets.append({'path': f'v1/de-DE/ch01-original/{name}', 'sha256': digest, 'bytes': len(content)})
        reading = {'locale': 'de-DE', 'chapter': 1, 'mode': 'original', 'audio': assets[0], 'timeline': assets[1]}
        self.plan = {'kind': 'private-listening-qa-only', 'readyForAppStore': False, 'readings': [reading], 'assets': assets}
        self.receipt = {'kind': 'private-listening-qa-transport', 'readyForAppStore': False,
                        'objects': [{**row, 'rangeReadback': 206, 'unauthorized': 404} for row in assets]}
        self.log = 'CHANGDAO_PRIVATE_QA_READING_PASS de-DE 1 original\n'

    def test_readback_binds_both_files(self):
        result = verify(self.plan, self.receipt, [self.log], [self.cache])
        self.assertEqual((result['verifiedReadings'], result['verifiedObjects']), (1, 2))
        self.paths[1].write_bytes(b'word-cuez')
        with self.assertRaisesRegex(ValueError, 'Installed cache'):
            verify(self.plan, self.receipt, [self.log], [self.cache])

    def test_assets_alone_do_not_prove_playback(self):
        for log in ('', self.log*2, self.log.replace('original', 'interpretation')):
            with self.subTest(log=log), self.assertRaisesRegex(ValueError, 'Playback matrix differs'):
                verify(self.plan, self.receipt, [log], [self.cache])
