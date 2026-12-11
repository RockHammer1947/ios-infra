from array import array
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave

from delivery_pcm_check import RATE, check_delivery_pcm


class DeliveryPCMCheckTest(unittest.TestCase):
    def check(self, original, decoded):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.wav"
            with wave.open(str(source), "wb") as stream:
                stream.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                stream.writeframes(original.tobytes())
            with patch("delivery_pcm_check.subprocess.check_output", return_value=decoded.tobytes()):
                return check_delivery_pcm(source, Path(tmp) / "delivery.m4a", [
                    {"startFrame": 0, "endFrame": len(original)},
                ])

    def test_offset_outside_one_millisecond_does_not_enter_delivery(self):
        rng = Random(42)
        raw = array("h", (rng.randint(-3100, 3100) for _ in range(RATE)))
        for shift in (-25, -24, 24, 25):
            with self.subTest(shift=shift):
                altered = array("h", [0] * abs(shift))
                shifted = altered + raw[:-shift] if shift > 0 else raw[-shift:] + altered
                if abs(shift) == 24:
                    self.assertEqual(self.check(raw, shifted)["matchedWindows"], 5)
                else:
                    with self.assertRaisesRegex(ValueError, "does not match"):
                        self.check(raw, shifted)

    def test_silence_has_no_positive_evidence(self):
        quiet = array("h", [0] * RATE)
        with self.assertRaisesRegex(ValueError, "no active window"):
            self.check(quiet, quiet)
