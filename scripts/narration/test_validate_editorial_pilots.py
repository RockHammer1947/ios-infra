import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from validate_editorial_pilots import verify_pending_pilot


class EditorialPilotValidationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.book = self.root / "book.json"
        self.draft = self.root / "drafts/it-IT/chapter-01.json"
        self.review = self.draft.with_name("chapter-01.review.json")
        self.scripts = self.root / "scripts"
        self.directory = self.scripts / "it-IT-agent-ch01-v1"
        self.chapter = {
            "number": 1, "title": "L'acqua",
            "original": ["L'acqua è vicina alla Via."],
            "vernacular": ["L'acqua aiuta a capire la Via."],
            "pairs": [],
            "notes": [{"index": 0, "ref": "L'acqua", "text": "Un'immagine concreta."}],
            "interpretation": [{"index": 0, "heading": "Una riflessione",
                                "quote": "L'acqua è vicina alla Via.",
                                "paragraphs": ["Il cuore rimane calmo."]}],
        }
        self.save(self.book, {"chapters": [copy.deepcopy(self.chapter)]})
        self.save(self.draft, self.chapter)
        self.write_review_and_scripts()

    @staticmethod
    def save(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False) + "\n", encoding="utf-8")

    @staticmethod
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def write_review_and_scripts(self):
        chapter = json.loads(self.draft.read_text(encoding="utf-8"))
        lines_by_mode = {
            "original": chapter["original"],
            "interpretation": [line for section in chapter["interpretation"]
                               for line in [section["heading"],
                                            "Il testo dice: " + section["quote"],
                                            *section["paragraphs"]]],
        }
        records = {}
        for mode, label in (("original", "Text"), ("interpretation", "Reflection")):
            lines = lines_by_mode[mode]
            text = " ".join(" ".join(lines).split())
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            script = {"schemaVersion": 1, "chapter": 1, "locale": "it-IT", "mode": mode,
                      "sourceSHA256": self.digest(self.draft), "scriptSHA256": digest,
                      "lines": lines, "segments": lines}
            self.save(self.directory / f"chapter-01-{mode}.script.json", script)
            records[label] = {"segments": len(lines), "sha256": digest}
        self.save(self.review, {
            "schemaVersion": 1, "locale": "it-IT", "chapter": 1,
            "status": "agent-edited-awaiting-cross-edition-and-audio-acceptance",
            "humanApproval": False, "readyForApp": False,
            "chapterSHA256": self.digest(self.draft),
            "chineseBookSHA256": self.digest(self.book),
            "scriptsDirectory": self.directory.name, "scripts": records,
        })

    def verify(self):
        return verify_pending_pilot(self.book, self.draft, self.review, self.scripts)

    def test_valid_unicode_draft_and_exact_exports_pass(self):
        result = self.verify()
        self.assertEqual((result["locale"], result["chapter"]), ("it-IT", 1))
        self.assertEqual(result["scripts"]["Text"]["segments"], 1)
        self.assertFalse(result["releaseReady"])

    def test_case_mismatched_note_anchor_fails(self):
        self.chapter["notes"][0]["ref"] = "l'acqua"
        self.save(self.draft, self.chapter)
        self.write_review_and_scripts()
        with self.assertRaisesRegex(ValueError, r"notes\[0\]\.ref"):
            self.verify()

    def test_unquoted_reading_passage_fails(self):
        self.chapter["interpretation"][0]["quote"] = "A different reading."
        self.save(self.draft, self.chapter)
        self.write_review_and_scripts()
        with self.assertRaisesRegex(ValueError, "quote"):
            self.verify()

    def test_stale_manuscript_hash_fails(self):
        self.chapter["title"] = "A new title"
        self.save(self.draft, self.chapter)
        with self.assertRaisesRegex(ValueError, "chapter hash"):
            self.verify()

    def test_replayed_old_script_fails_after_source_edit(self):
        path = self.directory / "chapter-01-interpretation.script.json"
        previous = path.read_bytes()
        self.chapter["interpretation"][0]["paragraphs"][0] = "Una riflessione diversa."
        self.save(self.draft, self.chapter)
        self.write_review_and_scripts()
        path.write_bytes(previous)
        with self.assertRaisesRegex(ValueError, "source hash"):
            self.verify()

    def test_matching_forged_hashes_cannot_hide_missing_segment_words(self):
        path = self.directory / "chapter-01-original.script.json"
        script = json.loads(path.read_text(encoding="utf-8"))
        script["segments"] = ["L'acqua."]
        digest = hashlib.sha256(b"L'acqua.").hexdigest()
        script["scriptSHA256"] = digest
        self.save(path, script)
        review = json.loads(self.review.read_text(encoding="utf-8"))
        review["scripts"]["Text"]["sha256"] = digest
        self.save(self.review, review)
        with self.assertRaisesRegex(ValueError, "segment coverage"):
            self.verify()

    def test_source_paragraph_loss_fails_even_with_new_hashes(self):
        self.chapter["interpretation"][0]["paragraphs"] = []
        self.save(self.draft, self.chapter)
        self.write_review_and_scripts()
        with self.assertRaisesRegex(ValueError, "count changed"):
            self.verify()

    def test_review_cannot_redirect_script_reading_outside_root(self):
        review = json.loads(self.review.read_text(encoding="utf-8"))
        review["scriptsDirectory"] = "../../other"
        self.save(self.review, review)
        with self.assertRaisesRegex(ValueError, "scriptsDirectory"):
            self.verify()

    def test_mechanical_check_cannot_accept_release_approval(self):
        review = json.loads(self.review.read_text(encoding="utf-8"))
        review["humanApproval"] = True
        self.save(self.review, review)
        with self.assertRaisesRegex(ValueError, "approval"):
            self.verify()


if __name__ == "__main__":
    unittest.main()
