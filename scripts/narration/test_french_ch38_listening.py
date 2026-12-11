import unittest
from unittest.mock import patch

from french_ch38_listening import READING, timing_findings


class FrenchChapter38ListeningTests(unittest.TestCase):
    def compare(self, starts=(1.30, 1.302, 1.304), word_end=1.6, visible_start=1.05):
        cues = {'duration': 4, 'segments': [{'words': [{'start': 1., 'end': word_end}]}]}
        findings = [{'reading': READING, 'segment': 1, 'word': 'quand', 'segmentSwitchSeconds': 1.,
                     'firstHighlightSeconds': visible_start, 'quietEndsSeconds': 1.301},
                    {'reading': {**READING, 'chapter': 1}}]
        with patch('french_ch38_listening.detect', side_effect=[[(0.9, end)] for end in starts]):
            return timing_findings('unused.wav', cues, findings)

    def test_support_is_diagnostic_and_does_not_edit_word(self):
        result = self.compare()
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['decision'], 'eligible-for-separate-ab-review')
        self.assertEqual(result[0]['cueStart'], 1.)

    def test_uncertain_window_or_nearby_word_is_not_retimed(self):
        self.assertEqual(self.compare(starts=(1.13, 1.302, 1.304))[0]['decision'], 'raw-boundary-uncertain')
        self.assertEqual(self.compare(word_end=1.4)[0]['decision'], 'insufficient-word-window-for-an-isolated-edit')
        self.assertEqual(self.compare(visible_start=1.17)[0]['decision'], 'below-lead-review-threshold')
