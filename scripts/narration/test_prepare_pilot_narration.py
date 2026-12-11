import copy
import hashlib
import unittest

from prepare_pilot_narration import pilot_payload


class PreparePilotNarrationTests(unittest.TestCase):
    def setUp(self):
        self.script = {'schemaVersion': 1, 'locale': 'de-DE', 'chapter': 1,
                       'mode': 'original', 'sourceSHA256': 'a' * 64,
                       'lines': ['Ein Satz.', 'Noch einer.'],
                       'segments': ['Ein Satz.', 'Noch einer.'],
                       'scriptSHA256': hashlib.sha256(b'Ein Satz. Noch einer.').hexdigest()}

    def test_uses_exact_app_lines_and_pins_identity_without_approval(self):
        payload = pilot_payload(self.script, 'Serena')
        self.assertEqual(payload['text'], 'Ein Satz.\nNoch einer.')
        self.assertEqual(payload['scriptSHA256'], self.script['scriptSHA256'])
        self.assertEqual(payload['sourceSHA256'], self.script['sourceSHA256'])
        self.assertEqual(payload['purpose'], 'editorial-pilot-not-for-publication')

    def test_rejects_changed_hash_or_incomplete_segments(self):
        for field, value in (('scriptSHA256', 'b' * 64), ('segments', ['Ein Satz.'])):
            script = copy.deepcopy(self.script)
            script[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                pilot_payload(script, 'Serena')

    def test_rejects_outside_pilot_or_invalid_script_identity(self):
        for field, value in (('chapter', 2), ('chapter', True), ('mode', 'unknown'),
                             ('locale', 'en'), ('schemaVersion', 2), ('sourceSHA256', 'wrong')):
            script = {**self.script, field: value}
            with self.subTest(field=field), self.assertRaises(ValueError):
                pilot_payload(script, 'Serena')

    def test_rejects_non_nfc_source_before_synthesis(self):
        lines = ['Cafe\u0301.']
        script = {**self.script, 'lines': lines, 'segments': lines,
                  'scriptSHA256': hashlib.sha256(lines[0].encode()).hexdigest()}
        with self.assertRaises(ValueError):
            pilot_payload(script, 'Serena')


if __name__ == '__main__':
    unittest.main()
