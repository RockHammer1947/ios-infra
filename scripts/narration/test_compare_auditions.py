import copy
import unittest

from compare_auditions import compile_comparison


class CompareAuditionsTests(unittest.TestCase):
    def setUp(self):
        self.texts = {'de-DE': 'Ein ruhiger Satz.'}
        self.samples = [{'locale': 'de-DE', 'voice': voice, 'expected': 'Ein ruhiger Satz.',
                         'transcript': 'Ein ruhiger Satz.', 'wordErrorRate': 0,
                         'duration': 1.25, 'wordsPerMinute': 144, 'clippedFraction': 0}
                        for voice in ('Ryan', 'Aiden', 'Serena', 'Vivian')]

    def test_complete_same_text_comparison_never_approves_a_narrator(self):
        result = compile_comparison(self.texts, [{'samples': self.samples}])
        self.assertEqual(len(result['locales'][0]['candidates']), 4)
        self.assertFalse(result['narratorApproved'])
        self.assertFalse(result['readyForApp'])
        self.assertEqual(result['accentAssessment'], 'not-established')

    def test_rejects_missing_or_duplicate_candidates(self):
        for samples in (self.samples[:-1], self.samples + [self.samples[0]]):
            with self.subTest(count=len(samples)), self.assertRaises(ValueError):
                compile_comparison(self.texts, [{'samples': samples}])

    def test_rejects_different_source_text_or_inconsistent_metrics(self):
        for field, value in (('expected', 'Different text.'), ('wordErrorRate', .5),
                             ('wordsPerMinute', 20), ('duration', 0),
                             ('clippedFraction', float('nan'))):
            samples = copy.deepcopy(self.samples)
            samples[0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                compile_comparison(self.texts, [{'samples': samples}])

    def test_transcript_difference_is_retained_and_flagged(self):
        samples = copy.deepcopy(self.samples)
        samples[0].update(transcript='Ein anderer Satz.', wordErrorRate=1 / 3)
        result = compile_comparison(self.texts, [{'samples': samples}])
        ryan = next(row for row in result['locales'][0]['candidates'] if row['voice'] == 'Ryan')
        self.assertIn('ASR-text-difference', ryan['diagnosticFlags'])
        self.assertEqual(ryan['transcript'], 'Ein anderer Satz.')
        self.assertFalse(ryan['exactASRMatch'])

    def test_rejects_empty_or_malformed_reference_text(self):
        for text in ('', '   ', None, 'x' * 24001):
            with self.subTest(textType=type(text).__name__), self.assertRaises(ValueError):
                compile_comparison({'de-DE': text}, [{'samples': self.samples}])


if __name__ == '__main__':
    unittest.main()
