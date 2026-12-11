import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

from independent_qwen_asr import read_clip
import review_independent_asr as review


class IndependentReviewTests(unittest.TestCase):
    def test_controls_catch_omission_and_hallucinated_continuation(self):
        self.assertTrue(review.control_matches(review.CONTROL_FIRST.replace("sechs", "6"), review.CONTROL_FIRST))
        self.assertFalse(review.control_matches(review.CONTROL_FIRST, review.CONTROL_FULL))
        self.assertFalse(review.control_matches(review.CONTROL_FULL, review.CONTROL_FIRST))

    def test_spelling_and_real_word_discrepancies_remain_visible(self):
        self.assertEqual(review.word_differences("Han-Kaiser.", "Han Kaiser!"), [])
        self.assertTrue(review.word_differences("Seidenhandschriften", "Seitenhandschriften"))
        self.assertTrue(review.word_differences("Laozi", "Laut sie"))
        self.assertTrue(review.word_differences("fünftausend", "5000"))

    def test_result_must_match_exact_frame_slice_and_input_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "sample.wav"
            pcm = b"\x12\x01" * 12000
            with wave.open(str(path), "wb") as wav:
                wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
                wav.writeframes(pcm)
            with self.assertRaises(ValueError):
                read_clip(path, 0, 12001)
            rate, end, cropped = read_clip(path, 1000, 5000)
            self.assertEqual((rate, end, cropped), (8000, 5000, pcm[2000:10000]))
            request = {"assets": {"a": str(path)}, "payload": {"clips": [
                {"id": "a", "asset": "a", "firstFrame": 1000, "endFrame": 5000}]}}
            row = {"id": "a", "sourceSHA256": hashlib.sha256(path.read_bytes()).hexdigest(),
                   "pcmSHA256": hashlib.sha256(cropped).hexdigest(), "sourceFrames": [1000, 5000],
                   "duration": .5, "text": "Synthetic."}
            output = {"offline": True, "expectedTextProvidedToASR": False, "wordTimestamps": False,
                      "language": "German", "clips": [row]}
            with patch.object(review, "NAS", root):
                self.assertEqual(review.read_verified(request, output), {"a": row})
                for field, invalid in (("sourceSHA256", "0"*64), ("pcmSHA256", "1"*64),
                                       ("sourceFrames", [999, 4999])):
                    with self.subTest(field=field):
                        with self.assertRaisesRegex(ValueError, "pinned PCM"):
                            review.read_verified(request, {**output, "clips": [{**row, field: invalid}]})
                with self.assertRaises(ValueError):
                    review.read_verified(request, {**output, "expectedTextProvidedToASR": True})


if __name__ == "__main__":
    unittest.main()
