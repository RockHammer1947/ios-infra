from copy import deepcopy
import unittest

from stage_qa_pause_comparisons import isolated_candidate
from stage_onset_comparison import page


class PrivatePauseComparisonsTests(unittest.TestCase):
    def setUp(self):
        self.original = {"segments": [{"text": "Il mare", "start": 3, "end": 5, "words": [
            {"utf16Offset": 0, "utf16Length": 2, "start": 3, "end": 4},
            {"utf16Offset": 3, "utf16Length": 4, "start": 4, "end": 5},
        ]}]}
        self.finding = {"segment": 1, "word": "Il", "segmentSwitchSeconds": 3,
                        "quietEndsSeconds": 3.7, "charactersBeforeQuietEnds": 1}

    def test_moves_only_first_word_start_without_mutating_source(self):
        revised, change = isolated_candidate(self.original, self.finding, 3.702)
        expected = deepcopy(self.original)
        expected["segments"][0]["words"][0]["start"] = 3.7
        self.assertEqual(revised, expected)
        self.assertEqual(self.original["segments"][0]["words"][0]["start"], 3)
        self.assertEqual(change[0]["end"], 4)

    def test_refuses_missing_waveform_match_or_no_early_characters(self):
        with self.assertRaises(ValueError):
            isolated_candidate(self.original, self.finding, 3.71)
        with self.assertRaises(ValueError):
            isolated_candidate(self.original, {**self.finding, "charactersBeforeQuietEnds": 0}, 3.7)

    def test_escapes_localized_page_content(self):
        revised, change = isolated_candidate(self.original, self.finding, 3.7)
        html = page('sound"a.m4a', self.original, revised, change, title="<test>", description="A & B")
        self.assertIn("sound&quot;a.m4a", html)
        self.assertIn("&lt;test&gt;", html)
        self.assertIn("A &amp; B", html)
