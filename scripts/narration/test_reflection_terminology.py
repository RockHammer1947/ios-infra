import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from reflection_terminology import (
    audit_reflection_editions, check_context_decisions, reflection_occurrences,
)


class ReflectionTerminologyTests(unittest.TestCase):
    def setUp(self):
        self.chapter = {
            "number": 25, "original": ["O Caminho é grande."],
            "notes": [{"text": "Dao outside Reflection is out of scope."}],
            "interpretation": [{"index": 0, "heading": "Uma imagem do Dao",
                "quote": "O Caminho é grande.",
                "paragraphs": ["💧 O Dao alimenta os seres.", "A palavra chinesa dao designa o Caminho."]}],
        }

    def inventory(self, chapter=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            book = root / "book.json"
            book.write_text(json.dumps({"chapters": [{"number": 25}]}))
            path = root / "drafts/pt-PT/chapter-25.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(chapter or self.chapter, ensure_ascii=False))
            before = path.read_bytes()
            report = audit_reflection_editions(root / "drafts", book, ["pt-PT"], [25])
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(report["results"][0]["chapterSHA256"], hashlib.sha256(before).hexdigest())
            return report

    def decisions(self, report):
        return [{"occurrenceID": row["occurrenceID"],
                 "action": "retain-explained-term" if row["matchedText"] == "dao" else "revise-running-prose",
                 "reason": "Explicit Chinese-word explanation." if row["matchedText"] == "dao"
                     else "Use the native name already present in this edition's Text."}
                for result in report["results"] for row in result["occurrences"]]

    def test_inventory_includes_headings_quotes_and_paragraphs_but_not_notes_or_ids(self):
        item = copy.deepcopy(self.chapter)
        item["interpretation"][0]["quote"] = "Dao is discussed in this quote."
        item["interpretation"][0]["id"] = "Dao"
        rows = reflection_occurrences("pt-PT", item)
        self.assertEqual(len(rows), 4)
        self.assertEqual([r["path"][-1] for r in rows[:2]], ["heading", "quote"])
        self.assertTrue(all(r["path"][0] == "interpretation" for r in rows))

    def test_context_is_not_automatically_classified_as_wrong_or_replaced(self):
        before = copy.deepcopy(self.chapter)
        rows = reflection_occurrences("pt-PT", self.chapter)
        self.assertEqual(self.chapter, before)
        self.assertTrue(all(r["contextDecision"] == "pending-explicit-review" for r in rows))
        self.assertTrue(all(r["automaticReplacementApplied"] is False for r in rows))

    def test_occurrence_offsets_and_id_bind_the_exact_unicode_paragraph(self):
        rows = reflection_occurrences("pt-PT", self.chapter)
        row = next(r for r in rows if r["path"][-1] == 0)
        text = self.chapter["interpretation"][0]["paragraphs"][0]
        self.assertEqual(text[slice(*row["codepointRange"])], "Dao")
        self.assertEqual(row["paragraphSHA256"], hashlib.sha256(text.encode()).hexdigest())
        self.assertEqual(row["offsetUnit"], "unicode-codepoints-not-audio-cues")
        changed = copy.deepcopy(self.chapter)
        changed["interpretation"][0]["paragraphs"][0] += " More."
        self.assertNotEqual(row["occurrenceID"], reflection_occurrences("pt-PT", changed)[1]["occurrenceID"])

    def test_whole_word_boundaries_preserve_other_names_and_portuguese_tao_with_accent(self):
        item = copy.deepcopy(self.chapter)
        item["interpretation"] = [{"heading": "Daoism e Taoist", "paragraphs": ["Daoud é tão calmo. DAO e Tao."]}]
        self.assertEqual([r["matchedText"] for r in reflection_occurrences("pt-BR", item)], ["DAO", "Tao"])

    def test_partial_read_only_inventory_never_claims_full_edition_or_native_approval(self):
        report = self.inventory()
        self.assertEqual(report["chaptersChecked"], 1)
        self.assertEqual(report["occurrencesFound"], 3)
        self.assertFalse(report["completeSixLocaleCoverage"])
        self.assertFalse(report["semanticOrNativeApproval"])
        self.assertFalse(report["releaseReady"])

    def test_every_occurrence_requires_one_exact_explicit_decision(self):
        report = self.inventory()
        decisions = self.decisions(report)
        checked = check_context_decisions(report, decisions)
        self.assertEqual(checked["occurrencesReviewed"], 3)
        self.assertEqual(checked["retainedExplainedTerms"], 1)
        self.assertEqual(checked["runningProseRevisions"], 2)
        self.assertFalse(checked["releaseReady"])
        for bad in [decisions[:-1], decisions + [decisions[0]]]:
            with self.assertRaises(ValueError):
                check_context_decisions(report, bad)

    def test_stale_decisions_are_rejected_after_any_chapter_content_change(self):
        old = self.inventory()
        changed = copy.deepcopy(self.chapter)
        changed["original"][0] = "O Caminho continua grande."
        with self.assertRaises(ValueError):
            check_context_decisions(self.inventory(changed), self.decisions(old))

    def test_blank_unknown_and_approval_claiming_decisions_are_rejected(self):
        report = self.inventory()
        for updates in [{"reason": ""}, {"action": "auto-approve"}, {"releaseReady": True}]:
            decisions = self.decisions(report)
            decisions[0].update(updates)
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                check_context_decisions(report, decisions)

    def test_unsupported_locale_and_malformed_reflection_are_rejected(self):
        with self.assertRaises(ValueError):
            reflection_occurrences("en-US", self.chapter)
        for value in [None, [], "Dao", [{"heading": "Dao", "paragraphs": [None]}]]:
            item = copy.deepcopy(self.chapter)
            item["interpretation"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                reflection_occurrences("pt-PT", item)

    def test_complete_coverage_flags_cannot_be_forged_by_a_partial_report(self):
        report = self.inventory()
        report["completeSixLocaleCoverage"] = True
        with self.assertRaises(ValueError):
            check_context_decisions(report, self.decisions(report))


if __name__ == "__main__":
    unittest.main()
