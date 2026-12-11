import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave

from prepare_reflection_review import bind_clip, review_html


class ReflectionReviewTests(unittest.TestCase):
    def test_bind_clip_requires_exact_bytes_and_nas_scope(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "speech.wav"
            pcm = b"\x19\x00" * 8000
            with wave.open(str(source), "wb") as wav:
                wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
                wav.writeframes(pcm)
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            expected = hashlib.sha256(pcm[2000:6000]).hexdigest()
            self.assertEqual(bind_clip(root, source, digest, 1000, 3000, expected)[1], pcm[2000:6000])
            for parent, sha, pcm_sha in [(root / "elsewhere", digest, expected),
                                          (root, "0" * 64, expected), (root, digest, "0" * 64)]:
                with self.subTest(parent=parent, sha=sha, pcm_sha=pcm_sha):
                    with self.assertRaises(ValueError):
                        bind_clip(parent, source, sha, 1000, 3000, pcm_sha)

    def test_reviewer_page_has_no_provenance_and_escapes_script(self):
        page = review_html([{"index": 7, "text": "<script>private & locked</script>",
                             "takes": [{"label": "A", "path": "clips/07-A.wav",
                                        "source": "/private/wav", "role": "rebuilt"}]}])
        self.assertIn("clips/07-A.wav", page)
        self.assertIn("&lt;script&gt;private &amp; locked&lt;/script&gt;", page)
        self.assertNotIn("<script>", page)
        self.assertNotIn("/private/wav", page)
        self.assertNotIn("rebuilt", page)
