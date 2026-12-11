import unittest
from unittest.mock import patch

from screen_preview_intelligibility import edit_distance, report, summarize, tokens


class PreviewWordScreenTests(unittest.TestCase):
    def test_unicode_punctuation_and_word_edits(self):
        self.assertEqual(tokens("L’Esprit, e\u0301té — TÃO!"), ["l'esprit", "été", "tão"])
        self.assertEqual(edit_distance(tokens("un deux trois"), tokens("un vingt deux quatre")), 2)
        self.assertEqual(edit_distance(tokens("nicht sein"), tokens("nichts")), 2)

    def test_good_aggregate_does_not_hide_a_bad_chunk(self):
        long = "un deux trois quatre cinq six sept huit neuf dix"
        summary = summarize({"chunks": [
            {"index": 0, "expected": long, "timeOffset": 0},
            {"index": 1, "expected": "mot important", "timeOffset": 10}], "segments": [
            {"narrationChunk": 0, "text": long, "words": []},
            {"narrationChunk": 1, "text": "mot", "words": []}]})
        self.assertTrue(summary["clearsWholeReadingScreen"])
        self.assertEqual(summary["wordEdits"], 1)
        self.assertEqual(summary["belowScreenChunks"][0]["startSeconds"], 10)

    def test_threshold_is_inclusive_but_never_an_approval(self):
        transcript = {"chunks": [{"index": 0, "expected": "one two three four five", "timeOffset": 0}],
                      "segments": [{"narrationChunk": 0, "text": "one two three four"}]}
        reading = {"locale": "de-DE", "chapter": 1, "mode": "original", "scriptSHA256": "s", "source": {"wav": "a"}}
        preview = {"kind": "private-listening-qa-only", "readyForAppStore": False, "readings": [reading]}
        rows = {("de-DE", 1, "original"): reading}
        with patch("screen_preview_intelligibility.index_source", return_value=rows), \
                patch("screen_preview_intelligibility.index_attempts", return_value=rows), \
                patch("screen_preview_intelligibility.source_evidence", return_value=(
                    None, None, {"voice": "local"}, transcript, None, {"wav": "a"})) as evidence:
            result = report({}, {}, preview, None)
            self.assertEqual(result["readings"][0]["lexicalAgreement"], .8)
            self.assertTrue(result["readings"][0]["clearsWholeReadingScreen"])
            self.assertFalse(result["timingAccepted"])
            self.assertFalse(result["readyForApp"])
            self.assertIsNone(result["confirmedMisreadCount"])
            evidence.return_value = (None, None, {"voice": "local"}, transcript, None, {"wav": "b"})
            with self.assertRaisesRegex(ValueError, "different take"):
                report({}, {}, preview, None)
