import unittest

from rough_asr_review import score, summarize


class RoughASRReviewTests(unittest.TestCase):
    def test_normalization_and_exact_threshold(self):
        result = score("Écoute, l’homme voit la mer.", "ÉCOUTE l'homme voit la terre")
        self.assertEqual(result["editCount"], 1)
        self.assertTrue(summarize([{"index": 0, **result}])["roughPass"])

    def test_chapter_average_does_not_hide_dropped_chunk(self):
        words = "eins zwei drei vier fünf sechs sieben acht neun zehn " * 3
        good = score(words, words)
        missing = score("ein ganzer Satz fehlt", "")
        result = summarize([{"index": 0, **good}, {"index": 1, **missing}])
        self.assertTrue(result["readingMeets80"])
        self.assertFalse(result["roughPass"])
        self.assertEqual(result["flaggedChunks"], [1])

    def test_long_deletion_is_flagged_even_in_high_scoring_chunk(self):
        prefix = "un deux trois quatre cinq six sept huit neuf dix " * 2
        result = score(prefix + "la phrase ne revient pas", prefix + "pas")
        self.assertGreater(result["score"], .8)
        self.assertEqual(result["possibleOmissions"], ["la phrase ne revient"])
        self.assertFalse(summarize([{"index": 0, **result}])["roughPass"])
