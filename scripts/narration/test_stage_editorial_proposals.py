import unittest

from stage_editorial_proposals import patch, spoken


class StageEditorialProposalsTests(unittest.TestCase):
    def setUp(self):
        self.doc = {"number": 38, "original": ["Tugend", "Altes Wort"], "vernacular": ["Sinn"],
                    "pairs": [], "notes": [],
                    "interpretation": [{"heading": "Deutung", "quote": "Altes Wort", "paragraphs": ["Folgerung"]}]}

    def test_meaning_only_patch_does_not_change_recordings(self):
        edited = patch(self.doc, [{"id": "a", "path": ["vernacular", 0], "before": "Sinn", "after": "Bedeutung"}])
        self.assertEqual(spoken(self.doc, "de-DE"), spoken(edited, "de-DE"))
        self.assertEqual(self.doc["vernacular"], ["Sinn"])

    def test_changed_text_needs_exact_linked_quote(self):
        edit = {"id": "a", "path": ["original", 1], "before": "Altes", "after": "Neues"}
        with self.assertRaisesRegex(ValueError, "stale text reference"):
            patch(self.doc, [edit])
        result = patch(self.doc, [{**edit, "syncQuote": 0}])
        self.assertEqual(result["interpretation"][0]["quote"], "Neues Wort")
        self.assertNotEqual(spoken(self.doc, "de-DE")["interpretation"], spoken(result, "de-DE")["interpretation"])

    def test_locked_variant_is_not_changed(self):
        with self.assertRaisesRegex(ValueError, "Preserve"):
            patch(self.doc, [{"id": "a", "path": ["original", 0], "before": "Tugend", "after": "Weg"}])
