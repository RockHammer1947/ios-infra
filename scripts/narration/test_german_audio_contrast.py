import unittest

from german_audio_contrast import classify


class GermanContrastTests(unittest.TestCase):
    def test_model_bias_cannot_pass_without_correct_both_controls(self):
        self.assertEqual(classify(12, 2, 25), "uncalibrated")
        self.assertEqual(classify(-.1, -5, -3), "uncalibrated")

    def test_calibrated_hypotheses_can_still_be_indeterminate(self):
        self.assertEqual(classify(4, -5, 0.2), "indeterminate")
        self.assertEqual(classify(4, -5, 2), "supports-source-phrase")
        self.assertEqual(classify(4, -5, -2), "supports-alternative-phrase")

    def test_rejects_non_finite_scores(self):
        with self.assertRaises(ValueError):
            classify(4, -5, float("nan"))
