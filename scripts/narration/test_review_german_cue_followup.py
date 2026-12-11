import struct
import unittest

from review_german_cue_followup import onset_bracket


class ReviewGermanCueFollowupTests(unittest.TestCase):
    def test_sustained_transition_after_quiet_is_bracketed(self):
        pcm = struct.pack("<10000h", *([0] * 2400 + [5000] * 7600))
        self.assertEqual(onset_bracket(pcm, 10000, 0, .30, .43), [.23, .25])

    def test_connected_speech_does_not_get_a_new_onset(self):
        pcm = struct.pack("<10000h", *([1500] * 2400 + [5000] * 7600))
        self.assertIsNone(onset_bracket(pcm, 10000, 0, .30, .43))

    def test_a_click_does_not_count_as_speech(self):
        pcm = struct.pack("<10000h", *([0] * 1800 + [5000] * 100 + [0] * 1100 + [5000] * 7000))
        self.assertEqual(onset_bracket(pcm, 10000, 0, .30, .43), [.29, .31])
