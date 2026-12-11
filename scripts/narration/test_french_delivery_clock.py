from array import array
from pathlib import Path
import random
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave

from french_delivery_clock import compare
from package_reading import encode_delivery_audio
from verify_listening_pcm_clock import pcm


class FrenchDeliveryClockTests(unittest.TestCase):
    def test_offsets_are_never_ignored_when_a_second_window_matches(self):
        with patch("french_delivery_clock.match_window", side_effect=[
            {"correlation": .99, "lagSamples": 0}, {"correlation": .99, "lagSamples": 600},
            {"correlation": .48, "lagSamples": 0}, ValueError("too quiet"),
        ]) as probe:
            rows = compare(None, None, [{"start": 1, "end": 3}, {"start": 3, "end": 3.5}])
        self.assertEqual([c.args[-1] for c in probe.call_args_list], [1.5, 2, 2.5, 3.25])
        self.assertEqual([r["strongMatches"] for r in rows], [2, 0])
        self.assertFalse(any(r["offsetConfirmedWithin1ms"] for r in rows))

    def test_one_millisecond_limit_is_explicit(self):
        with patch("french_delivery_clock.match_window",
                   side_effect=[{"correlation": .95, "lagSamples": 24}, {"correlation": .97, "lagSamples": -25}]):
            rows = compare(None, None, [{"start": 1, "end": 1.6}, {"start": 2, "end": 2.6}])
        self.assertEqual([r["offsetConfirmedWithin1ms"] for r in rows], [True, False])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "AAC tooling is required")
    def test_actual_encoding_preserves_a_nonperiodic_pcm_clock(self):
        with TemporaryDirectory() as tmp:
            wav, audio = (Path(tmp)/name for name in ("input.wav", "out.m4a"))
            rng = random.Random(42)
            memory = 0
            samples = array("h")
            for _ in range(48000):
                memory = round(memory*.93 + rng.randrange(-1400, 1401))
                samples.append(memory)
            with wave.open(str(wav), "wb") as out:
                out.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                out.writeframes(samples.tobytes())
            self.assertAlmostEqual(encode_delivery_audio(wav, audio, 2.0), 2.0, places=2)
            rows = compare(pcm(wav), pcm(audio), [{"start": .3, "end": 1.7}])
            self.assertTrue(rows[0]["offsetConfirmedWithin1ms"], rows)
