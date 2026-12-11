from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave

from prepare_french_release_listen import clip


class FrenchReleaseListenTests(unittest.TestCase):
    def test_local_excerpt_preserves_the_exact_pcm_and_rejects_stale_ranges(self):
        with TemporaryDirectory() as directory:
            wav, dest = (Path(directory)/name for name in ("full.wav", "local.wav"))
            audio = bytes(range(120)) * 100
            with wave.open(str(wav), "wb") as dst:
                dst.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                dst.writeframes(audio)
            start, end = 50, 900
            expected = audio[2*start:2*end]
            record = clip(wav, dest, [start, end], sha256(expected).hexdigest())
            self.assertEqual(record["sourceFrames"], [start, end])
            with wave.open(str(dest), "rb") as src:
                self.assertEqual(src.readframes(src.getnframes()), expected)
            with self.assertRaises(ValueError):
                clip(wav, dest, [start, end], "0"*64)
            with self.assertRaises(ValueError):
                clip(wav, dest, [start, 70_000])
