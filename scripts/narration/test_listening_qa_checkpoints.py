import unittest

from listening_qa_checkpoints import compare, page, surface


class ListeningQACheckpointTests(unittest.TestCase):
    def test_cue_offsets_are_utf16(self):
        self.assertEqual(surface({"text": "🌙 Wer?"}, {"utf16Offset": 3, "utf16Length": 4}), "Wer?")
        with self.assertRaises(UnicodeDecodeError):
            surface({"text": "🌙"}, {"utf16Offset": 1, "utf16Length": 1})

    def test_exact_timestamp_disambiguates_repeated_words(self):
        cue = {"segments": [{"text": "Wer Wer", "words": [
            {"utf16Offset": 0, "utf16Length": 3, "start": 1, "end": 1.2},
            {"utf16Offset": 4, "utf16Length": 3, "start": 1.5, "end": 1.8},
        ]}]}
        calibration = {"rows": [{"index": 2, "control": False, "wordCandidates": [
            {"text": "Wer", "comparison": "timingDisagreement", "candidateStart": 1.7},
        ]}]}
        old = {"rows": [{"chunk": 2, "word": "Wer", "ctcStart": 1.7, "whisperStart": 1.5}]}
        extra = {"onsetFindings": [{"chunk": 2, "word": "Wer", "ctcStart": 1.7,
                                    "sustainedWaveformStartBracket": [1.66, 1.68]}]}
        rows = compare(calibration, old, extra, cue)
        self.assertEqual((rows[0]["qaStart"], rows[0]["waveformBracket"]), (1.5, [1.66, 1.68]))
        self.assertIsNone(compare(calibration, {"rows": []}, extra, cue)[0]["qaStart"])

    def test_local_page_escapes_untrusted_source_text(self):
        html = page([{"word": "<word>", "excerpt": "<script>", "state": "start-open",
                      "qaStart": 0.5, "ctcStart": .7, "waveformBracket": None}], "../a&b.m4a")
        self.assertIn('src="../a&amp;b.m4a"', html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn('data-time="0.000"', html)
