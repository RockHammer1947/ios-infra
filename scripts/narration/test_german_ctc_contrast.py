import unittest

from german_ctc_contrast import encode, greedy_decode


class GermanCTCContrastTests(unittest.TestCase):
    def test_hypotheses_preserve_meaningful_word_boundary_and_umlaut(self):
        chars = "NICHTSE LÄ".replace(" ", "") + "|"
        vocab = {c: i for i, c in enumerate(chars)}
        self.assertNotEqual(encode("Nichtsein lesen.", vocab), encode("Nichts einlesen.", vocab))
        self.assertNotEqual(encode("LÄ", vocab), encode("LE", vocab))

    def test_unknown_characters_are_not_silently_discarded(self):
        for value in ("12", "漢", "?", "A🙂"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                encode(value, {"A": 1, "|": 2})

    def test_greedy_decode_collapses_repeats_but_blank_breaks_them(self):
        self.assertEqual(greedy_decode([1, 1, 0, 1, 2, 3, 3], {"<pad>": 0, "A": 1, "|": 2, "B": 3}, 0),
                         "AA B")
