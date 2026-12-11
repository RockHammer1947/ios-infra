from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import stage_listening_book_review as review


class ListeningBookReviewTests(unittest.TestCase):
    def test_cue_matches_exact_layout_even_with_the_same_spoken_hash(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            timeline = {"scriptSHA256": "1" * 64, "segments": [{"text": "One."}, {"text": "Two."}]}
            path = root / "cues.json"
            blob = json.dumps(timeline).encode()
            path.write_bytes(blob)
            reference = {"scriptSHA256": "1" * 64, "timeline": {
                "path": "cues.json", "sha256": sha256(blob).hexdigest(), "bytes": len(blob)}}
            script = {"scriptSHA256": "1" * 64, "segments": ["One.", "Two."]}
            review.check_reading(root, reference, script)
            with self.assertRaisesRegex(ValueError, "layout"):
                review.check_reading(root, reference, {**script, "segments": ["One. Two."]})
            path.write_bytes(blob + b" ")
            with self.assertRaisesRegex(ValueError, "changed"):
                review.check_reading(root, reference, script)

    def test_only_the_pinned_private_catalog_can_be_reused(self):
        assets = [{"chapter": 1, "mode": "original", "audio": {"sha256": "2" * 64}}]
        envelope = {"publicationStatus": "private-listening-qa-only", "manifest": {
            "locale": "de-DE", "baseURL": f"https://changdao-narration-qa.blurjin.workers.dev/qa/{'a' * 64}",
            "assets": assets}}
        review.check_catalog(envelope, "de-DE", assets)
        for change in (
            lambda value: value.update(publicationStatus="approved-for-release"),
            lambda value: value["manifest"].update(baseURL="https://example.com"),
            lambda value: value["manifest"]["assets"][0].update(chapter=2),
        ):
            changed = deepcopy(envelope)
            change(changed)
            with self.assertRaises(ValueError):
                review.check_catalog(changed, "de-DE", assets)
