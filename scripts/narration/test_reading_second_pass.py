import unittest

from reading_second_pass import build_request, compare_chunks


class WholeReadingBlindReviewTests(unittest.TestCase):
    def setUp(self):
        self.chunks = [{"index": 0, "sourceFrames": [0, 16000], "expected": "Eine Quelle."},
                       {"index": 1, "sourceFrames": [18000, 34000], "expected": "Das Geheimnis."}]
        self.template = {"schema_version": 1, "provider": "changdao-de-independent-qwen-asr-24gib-v1",
                         "profile": "default", "assets": {"control": "/nas/control.wav", "obsolete": "/nas/other.wav"},
                         "payload": {"clips": [{"id": "control-full", "asset": "control"},
                                                {"id": "control-truncated", "asset": "control", "endFrame": 8000},
                                                {"id": "old-clip", "asset": "obsolete"}]}}

    def test_request_is_blind_and_retains_exact_offsets(self):
        request = build_request("/nas/audio.wav", self.chunks, self.template)
        self.assertEqual(request["assets"], {"control": "/nas/control.wav", "reading": "/nas/audio.wav"})
        self.assertEqual(request["payload"]["clips"][3],
                         {"id": "chunk-0001", "asset": "reading", "firstFrame": 18000, "endFrame": 34000})
        self.assertNotIn("Das Geheimnis", str(request))

    def test_compare_checks_hash_and_frame_binding_before_considering_content(self):
        heard = {f"chunk-{c['index']:04}": {"sourceSHA256": "right", "sourceFrames": c["sourceFrames"],
                                           "text": c["expected"]} for c in self.chunks}
        heard["chunk-0001"]["text"] = "Das Geheimnis fehlt."
        rows = compare_chunks(self.chunks, heard, "right")
        self.assertEqual([row["exact"] for row in rows], [True, False])
        heard["chunk-0000"]["sourceSHA256"] = "wrong"
        with self.assertRaisesRegex(ValueError, "source hash or frames"):
            compare_chunks(self.chunks, heard, "right")

    def test_blind_review_cannot_match_crossed_german_word_boundaries(self):
        chunks = [{"index": 0, "sourceFrames": [0, 16000], "expected": "Nichtsein lesen."}]
        heard = {"chunk-0000": {"sourceSHA256": "right", "sourceFrames": [0, 16000],
                                "text": "Nichts einlesen."}}
        rows = compare_chunks(chunks, heard, "right")
        self.assertFalse(rows[0]["exact"])
        self.assertTrue(rows[0]["differences"])


if __name__ == "__main__":
    unittest.main()
