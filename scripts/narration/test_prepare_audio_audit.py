import tempfile
import unittest
from pathlib import Path

from prepare_audio_audit import build_request


class PrepareAudioAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.mount = Path(self.temp.name).resolve()
        self.jobs = []
        for voice in ('Serena', 'Vivian'):
            path = self.mount / f'{voice}.wav'
            path.touch()
            path.with_suffix('.narration.json').write_text('{}')
            self.jobs.append({'title': f'Expansion · de-DE · {voice}',
                              'status': 'completed', 'output': str(path)})

    def request(self, **kwargs):
        return build_request(self.jobs, self.mount, title_prefix='Expansion',
                             expected_count=2, asr_provider='protected-asr', **kwargs)

    def test_selects_only_exact_prefix_and_pins_metadata(self):
        self.jobs.append({'title': 'Expansion extra · fr-FR · Ryan', 'status': 'failed'})
        result = self.request()
        self.assertEqual(result['provider'], 'protected-asr')
        self.assertEqual(len(result['payload']['samples']), 2)
        self.assertEqual(result['assets']['sample00_metadata'],
                         str(self.mount / 'Serena.narration.json'))

    def test_rejects_incomplete_and_wrong_count(self):
        self.jobs[0]['status'] = 'running'
        with self.assertRaises(ValueError):
            self.request()
        with self.assertRaises(ValueError):
            build_request([], self.mount)

    def test_rejects_non_nas_and_missing_sidecar(self):
        self.jobs[0]['output'] = '/tmp/unrelated.wav'
        with self.assertRaises(ValueError):
            self.request()
        self.jobs[0]['output'] = str(self.mount / 'Serena.wav')
        (self.mount / 'Serena.narration.json').unlink()
        with self.assertRaises(ValueError):
            self.request()

    def test_quality_requires_controls_and_keeps_calibration_roles(self):
        with self.assertRaises(ValueError):
            self.request(kind='quality')
        for name in ('clean', 'degraded'):
            (self.mount / f'{name}.wav').touch()
        result = self.request(kind='quality', clean_control=self.mount / 'clean.wav',
                              degraded_control=self.mount / 'degraded.wav')
        self.assertEqual(result['provider'], 'changdao-narration-mos-v1')
        self.assertEqual([s.get('control') for s in result['payload']['samples'][-2:]],
                         ['clean', 'degraded'])


if __name__ == '__main__':
    unittest.main()
