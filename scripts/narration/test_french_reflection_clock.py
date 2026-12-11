import unittest

from french_reflection_clock import calibrate


def source():
    return {"duration": 9, "segments": [{"start": 1.0, "end": 3.0, "text": "Bonjour à tous",
        "words": [{"start": 1.0, "end": 1.6, "utf16Offset": 0, "utf16Length": 7},
                  {"start": 1.7, "end": 2.0, "utf16Offset": 8, "utf16Length": 1},
                  {"start": 2.2, "end": 3.0, "utf16Offset": 10, "utf16Length": 4}]}]}


def flag(word, start, end):
    return {"paragraph": 1, "word": word, "cueSeconds": start, "quietEnds": end,
            "wordCharactersHighlightedBeforeQuietEnds": 1}


class FrenchClockTests(unittest.TestCase):
    def test_move_only_supported_word_starts_and_leave_waveform_unchanged(self):
        base = source()
        quiet = {db: [(0.8, 1.35 + shift), (2.1, 2.55 + shift)]
                 for db, shift in ((-54, -.007), (-48, 0), (-42, .006))}
        proposed, applied, held = calibrate(base, [flag(1, 1.0, 1.35), flag(3, 2.2, 2.55)], quiet)
        for word, expected in zip(proposed["segments"][0]["words"], [1.356, 1.7, 2.556], strict=True):
            self.assertAlmostEqual(word["start"], expected)
        self.assertEqual(proposed["segments"][0]["start"], 1.0)
        self.assertEqual([w["end"] for w in proposed["segments"][0]["words"]], [1.6, 2.0, 3.0])
        self.assertEqual(applied[0]["text"], "Bonjour")
        self.assertEqual(applied[1]["text"], "tous")
        self.assertEqual(held, [])
        self.assertEqual(base, source())

    def test_insufficient_room_and_disagreeing_boundaries_are_not_retimed(self):
        base = source()
        quiet = {-54: [(.7, 1.46), (2.1, 2.49)],
                 -48: [(.7, 1.49), (2.1, 2.58)],
                 -42: [(.7, 1.505), (2.1, 2.61)]}
        proposed, applied, held = calibrate(base, [flag(1, 1.0, 1.49), flag(3, 2.2, 2.58)], quiet)
        self.assertEqual(proposed, base)
        self.assertEqual(applied, [])
        self.assertTrue(all(row["reason"] == "inconsistent-waveform-end" for row in held))
        quiet = {d: [(.7, 1.49)] for d in quiet}
        proposed, applied, held = calibrate(base, [flag(1, 1.0, 1.49)], quiet)
        self.assertEqual(proposed, base)
        self.assertEqual(held[0]["reason"], "insufficient-time-before-word-end")

    def test_mismatched_or_duplicate_findings_fail_closed(self):
        quiet = {db: [(.7, 1.35)] for db in (-54, -48, -42)}
        with self.assertRaises(ValueError):
            calibrate(source(), [flag(1, 1.01, 1.35)], quiet)
        row = flag(1, 1.0, 1.35)
        with self.assertRaises(ValueError):
            calibrate(source(), [row, row], quiet)
