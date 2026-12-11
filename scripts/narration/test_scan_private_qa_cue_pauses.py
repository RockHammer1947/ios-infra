import unittest

from scan_private_qa_cue_pauses import pause_flags, quiet_intervals


def segment(t, word="Écoute"):
    return {"text": word, "words": [
        {"start": t, "utf16Offset": 0, "utf16Length": len(word.encode("utf-16-le"))//2}
    ]}


class CuePauseTests(unittest.TestCase):
    def test_detector_treats_end_of_file_as_trailing_quiet(self):
        log = ("silence_start: -2.0e-05\nsilence_end: 0.4 | silence_duration: 0.4\n"
               "silence_start: 2.8\nsilence_end: 3 | silence_duration: 0.2")
        self.assertEqual(quiet_intervals(log, 3), [(0, .4)])

    def test_only_quiet_gap_flags_not_preceding_or_late_cues(self):
        segments = [segment(t) for t in (.8, 1.01, 1.10, 1.40, 1.55)]
        self.assertEqual(pause_flags(segments, [(1, 1.5)]), [
            {"segment": 3, "word": "Écoute", "cueSeconds": 1.1, "quietStarts": 1,
             "quietEnds": 1.5, "secondsUntilQuietEnds": .4}
        ])

    def test_leading_quiet_flags_first_word_and_preserves_utf16(self):
        result = pause_flags([segment(0, "𣏹"), segment(1)], [(0, .5), (.8, 1.25)])
        self.assertEqual([row["word"] for row in result], ["𣏹", "Écoute"])
        self.assertEqual([row["secondsUntilQuietEnds"] for row in result], [.5, .25])

    def test_malformed_pair_is_rejected(self):
        with self.assertRaises(ValueError):
            quiet_intervals("silence_end: 0.8", 1)
