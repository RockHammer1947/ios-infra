from array import array
from math import sin
from random import Random
import unittest

from verify_listening_pcm_clock import RATE, match_window


class ListeningPCMClockTests(unittest.TestCase):
    def test_detects_signed_delay_even_with_changed_gain(self):
        rng = Random(42)
        source = array("h", (int(3000*sin(i*.07) + 1300*sin(i*i*.000002) + rng.randrange(-220, 221))
                             for i in range(RATE)))
        for shift in (91, -79):
            with self.subTest(shift=shift):
                if shift > 0:
                    delayed = array("h", [0]*shift) + source[:-shift]
                else:
                    delayed = source[-shift:] + array("h", [0]*-shift)
                decoded = array("h", (int(x*.8) + 12 for x in delayed))
                observed = match_window(source, decoded, .5)
                self.assertEqual(observed["lagSamples"], shift)
                self.assertGreater(observed["correlation"], .99)

    def test_silence_does_not_become_a_positive_match(self):
        silence = array("h", [0]*RATE)
        with self.assertRaisesRegex(ValueError, "acoustic activity"):
            match_window(silence, silence, .5)
