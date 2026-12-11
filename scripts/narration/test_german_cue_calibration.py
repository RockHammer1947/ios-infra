import unittest

from german_cue_calibration import compare_anchors, viterbi, word_groups


class GermanCueCalibrationTests(unittest.TestCase):
    def test_repeated_ctc_tokens_require_blank(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("Requires the local acoustic runtime")
        self.assertEqual(viterbi(np.array([[-6, 0], [0, -6], [-6, 0]]), [1, 1], 0), [[0], [2]])
        with self.assertRaisesRegex(ValueError, "No finite CTC path"):
            viterbi(np.array([[-6, 0], [-6, 0]]), [1, 1], 0)

    def test_word_groups_keep_compound(self):
        vocab = {letter: i for i, letter in enumerate("HAN-KISER|W")}
        self.assertEqual(word_groups("Han-Kaiser Wen.", vocab), ["Han-Kaiser", "Wen"])

    def test_anchor_comparison_does_not_bless_mismatching_words(self):
        result = compare_anchors(
            ["Sein", "Nichtsein", "bleibt"],
            [{"word": "Sein", "start": 10, "end": 10.2},
             {"word": "Nichts", "start": 10.4, "end": 10.6},
             {"word": "bleibt", "start": 10.8, "end": 11.2}],
            [{"start": .01, "end": .21}, {"start": .39, "end": .65}, {"start": 1.1, "end": 1.25}], 10)
        self.assertEqual([(row["wordIndex"], row["within250ms"]) for row in result], [(0, True), (2, False)])
