from copy import deepcopy
import unittest

from french_reflection_pause_ab import build_candidate


class FrenchReflectionPauseABTests(unittest.TestCase):
    def setUp(self):
        self.original = {"segments": [{"text": "Cette voie", "start": 3, "end": 5, "words": [
            {"utf16Offset": 0, "utf16Length": 5, "start": 3, "end": 4},
            {"utf16Offset": 6, "utf16Length": 4, "start": 4, "end": 5},
        ]}]}
        self.finding = {"segment": 1, "word": "Cette", "segmentSwitchSeconds": 3,
                        "firstHighlightSeconds": 3.2, "quietEndsSeconds": 3.6, "charactersBeforeQuietEnds": 2}
        self.quiet = {-54: [(2.5, 3.59)], -48: [(2.5, 3.602)], -42: [(2.5, 3.605)]}

    def test_only_first_word_moves_when_three_thresholds_agree(self):
        new, edits = build_candidate(self.original, [self.finding], self.quiet)
        expected = deepcopy(self.original)
        expected["segments"][0]["words"][0]["start"] = 3.6
        self.assertEqual(new, expected)
        self.assertEqual(self.original["segments"][0]["words"][0]["start"], 3)
        self.assertEqual(edits[0]["rawQuietEnds"]["-48"], 3.602)

    def test_rejects_uncertain_first_word_or_too_short_remainder(self):
        for defect in ("spread", "duration", "lead"):
            cues, finding, quiet = deepcopy(self.original), dict(self.finding), dict(self.quiet)
            if defect == "spread":
                quiet[-54] = [(2.5, 3.54)]
            elif defect == "duration":
                cues["segments"][0]["words"][0]["end"] = 3.69
            else:
                finding["firstHighlightSeconds"] = 3.44
            with self.subTest(defect=defect), self.assertRaisesRegex(ValueError, "No localized candidate"):
                build_candidate(cues, [finding], quiet)
