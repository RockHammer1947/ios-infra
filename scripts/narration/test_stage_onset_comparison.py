import unittest

from stage_onset_comparison import candidate


class StageOnsetComparisonTests(unittest.TestCase):
    def setUp(self):
        self.cues = {"segments": [{"text": "Wer hört", "start": 0.0, "end": 2.0, "words": [
            {"start": .1, "end": 1, "utf16Offset": 0, "utf16Length": 3},
            {"start": 1, "end": 2, "utf16Offset": 4, "utf16Length": 4},
        ]}]}
        self.item = {"state": "waveform-onset-supported", "word": "Wer", "chunk": 2,
                     "excerpt": "Wer hört", "qaStart": .1, "qaEnd": 1, "waveformBracket": [.3, .32]}

    def test_changes_only_an_exact_start(self):
        result, applied = candidate(self.cues, [self.item])
        self.assertEqual(result["segments"][0]["words"][0]["start"], .31)
        self.assertEqual(result["segments"][0]["words"][1], self.cues["segments"][0]["words"][1])
        self.assertEqual(self.cues["segments"][0]["words"][0]["start"], .1)
        self.assertEqual(len(applied), 1)

    def test_rejects_unproven_or_too_late_changes(self):
        with self.assertRaisesRegex(ValueError, "No supported"):
            candidate(self.cues, [{**self.item, "state": "start-open"}])
        with self.assertRaisesRegex(ValueError, "consumes the original word"):
            candidate(self.cues, [{**self.item, "waveformBracket": [.99, 1.0]}])

    def test_rejects_stale_identity(self):
        with self.assertRaisesRegex(ValueError, "one exact source cue"):
            candidate(self.cues, [{**self.item, "qaEnd": .9}])
