import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import localize_content

from editorial_terminology import (
    audit_editions, check_primary_reading, generation_guidance, load_policy,
)


class EditorialTerminologyTests(unittest.TestCase):
    def setUp(self):
        self.policy = load_policy()
        self.chapter = {
            "number": 25,
            "original": ["O Caminho é grande."],
            "interpretation": [{"paragraphs": ["Dao é o nome chinês, aqui vertido por Caminho."]}],
        }

    def test_canonical_native_reading_has_no_surface_drift(self):
        self.assertEqual(check_primary_reading("pt-PT", self.chapter, self.policy), [])

    def test_competing_rendering_in_main_text_is_located(self):
        self.chapter["original"] = ["O Dao é grande."]
        rows = check_primary_reading("pt-PT", self.chapter, self.policy)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["path"], ["original", 0])
        self.assertEqual(rows[0]["matchedText"], "Dao")
        self.assertEqual(rows[0]["preferredReadingName"], "o Caminho")

    def test_transliteration_in_explanation_is_not_blindly_banned(self):
        self.assertEqual(check_primary_reading("pt-BR", self.chapter, self.policy), [])

    def test_title_and_note_are_not_falsely_claimed_as_primary_reading(self):
        self.chapter.update(title="Dao e Caminho", notes=[{"text": "A palavra Dao."}])
        self.assertEqual(check_primary_reading("pt-PT", self.chapter, self.policy), [])

    def test_word_boundaries_do_not_match_names_inside_longer_words(self):
        self.chapter["original"] = ["Daoism, Taoist e Daoud não são ocorrências isoladas."]
        self.assertEqual(check_primary_reading("pt-PT", self.chapter, self.policy), [])

    def test_case_variants_and_multiple_occurrences_are_reported(self):
        self.chapter["original"] = ["DAO, dao e Tao."]
        rows = check_primary_reading("pt-PT", self.chapter, self.policy)
        self.assertEqual([r["matchedText"] for r in rows], ["DAO", "dao", "Tao"])

    def test_offsets_are_named_unicode_codepoints_not_word_cues(self):
        self.chapter["original"] = ["Água 💧 e Dao."]
        row = check_primary_reading("pt-BR", self.chapter, self.policy)[0]
        start, end = row["codepointRange"]
        self.assertEqual(self.chapter["original"][0][start:end], "Dao")
        self.assertEqual(row["offsetUnit"], "unicode-codepoints-not-audio-cues")

    def test_unknown_locale_and_malformed_reading_fail_closed(self):
        with self.assertRaises(ValueError):
            check_primary_reading("en-US", self.chapter, self.policy)
        for value in [None, "O Caminho", [], [None], [""]]:
            item = copy.deepcopy(self.chapter)
            item["original"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                check_primary_reading("pt-PT", item, self.policy)

    def test_generated_guidance_uses_one_primary_name_but_allows_word_explanation(self):
        names = {"de-DE": "der Weg", "fr-FR": "la Voie", "es-ES": "el Camino",
                 "it-IT": "la Via", "pt-PT": "o Caminho", "pt-BR": "o Caminho"}
        for locale, name in names.items():
            text = generation_guidance(locale, self.policy)
            self.assertIn(name, text)
            self.assertIn("Chinese word", text)
            self.assertIn("not passivity", text)
            self.assertIn("ordinary Reflection prose", text)

    def test_policy_must_not_claim_release_approval(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "policy.json"
            bad = copy.deepcopy(self.policy)
            bad["releaseApproval"] = True
            path.write_text(json.dumps(bad))
            with self.assertRaisesRegex(ValueError, "approval"):
                load_policy(path)

    def test_partial_scan_never_becomes_full_book_or_release_approval(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            book = root / "book.json"
            book.write_text(json.dumps({"chapters": [{"number": 25}]}))
            path = root / "drafts/pt-PT/chapter-25.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(self.chapter, ensure_ascii=False))
            report = audit_editions(root / "drafts", book, ["pt-PT"], [25], self.policy)
            self.assertEqual(report["chaptersChecked"], 1)
            self.assertFalse(report["completeSixLocaleCoverage"])
            self.assertFalse(report["semanticOrNativeApproval"])
            self.assertFalse(report["releaseReady"])
            self.assertEqual(report["chineseBookSHA256"], hashlib.sha256(book.read_bytes()).hexdigest())

    def test_report_retains_drift_without_normalizing_source_or_inventing_approval(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            book = root / "book.json"
            book.write_text(json.dumps({"chapters": [{"number": 25}]}))
            path = root / "drafts/pt-PT/chapter-25.json"
            path.parent.mkdir(parents=True)
            item = copy.deepcopy(self.chapter)
            item["original"] = ["O Dao é grande."]
            path.write_text(json.dumps(item, ensure_ascii=False))
            before = path.read_bytes()
            report = audit_editions(root / "drafts", book, ["pt-PT"], [25], self.policy)
            self.assertEqual(report["surfaceDriftOccurrences"], 1)
            self.assertEqual(report["results"][0]["chapterSHA256"], hashlib.sha256(before).hexdigest())
            self.assertEqual(path.read_bytes(), before)
            self.assertFalse(report["primaryReadingSurfaceConsistent"])

    def test_localization_cache_identity_includes_actual_guidance(self):
        first = localize_content.source_identity("es-ES", self.chapter, self.chapter)
        with mock.patch.dict(localize_content.EDITIONS["es-ES"], {"terms": "A different editorial choice"}):
            second = localize_content.source_identity("es-ES", self.chapter, self.chapter)
        self.assertNotEqual(first, second)

    def test_localization_cache_identity_includes_the_loaded_term_policy(self):
        first = localize_content.source_identity("es-ES", self.chapter, self.chapter)
        policy = getattr(localize_content, "TERMINOLOGY_POLICY", {})
        with mock.patch.dict(policy, {"reflectionPolicy": "A different explanation scope"}):
            second = localize_content.source_identity("es-ES", self.chapter, self.chapter)
        self.assertNotEqual(first, second)


if __name__ == "__main__":
    unittest.main()
