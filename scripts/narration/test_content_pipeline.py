import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("localize_content", Path(__file__).with_name("localize_content.py"))
pipeline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pipeline)


class ContentPipelineTests(unittest.TestCase):
    def test_rejects_missing_paragraph_and_changed_chapter_identity(self):
        source = {"number": 8, "original": ["one", "two"], "quote": None}
        for draft in ({"number": 8, "original": ["uno"], "quote": None},
                      {"number": 9, "original": ["uno", "dos"], "quote": None}):
            with self.assertRaises(ValueError):
                pipeline.same_shape(source, draft)

    def test_accepts_native_rewriting_but_rejects_untranslated_han(self):
        pipeline.same_shape({"title": "Water", "index": 1}, {"title": "L’eau", "index": 1})
        with self.assertRaises(ValueError):
            pipeline.same_shape({"title": "Water"}, {"title": "水"})

    def test_decodes_fenced_json_without_accepting_trailing_junk(self):
        self.assertEqual(pipeline.decode_json('```json\n{"number": 8}\n```'), {"number": 8})
        with self.assertRaises(ValueError):
            pipeline.decode_json('{"number": 8} incomplete')

    def test_native_notes_can_explain_the_chinese_source_without_changing_reading_structure(self):
        pipeline.same_shape({"notes": []}, {"notes": [{"index": 0, "ref": "Dao", "text": "Der Weg."}]})
        with self.assertRaises(ValueError):
            pipeline.same_shape({"notes": []}, {"notes": [{"index": 0, "ref": "道", "text": "Chinese left over"}]})

    def test_source_identity_includes_the_chinese_manuscript_and_locale(self):
        source = {"number": 1, "title": "The Way"}
        chinese = {"number": 1, "title": "道"}
        baseline = pipeline.source_identity("de-DE", source, chinese)
        self.assertNotEqual(baseline, pipeline.source_identity("fr-FR", source, chinese))
        self.assertNotEqual(baseline, pipeline.source_identity("de-DE", source, {**chinese, "title": "常道"}))

    def test_only_complete_responses_can_be_reused(self):
        response = {"choices": [{"finish_reason": "stop", "message": {"content": '{"number": 1}'}}]}
        self.assertEqual(pipeline.chapter_from_response(response), {"number": 1})
        response["choices"][0]["finish_reason"] = "length"
        with self.assertRaises(ValueError):
            pipeline.chapter_from_response(response)

    def test_english_layout_length_is_not_a_semantic_limit_for_chinese_philology(self):
        pipeline.same_shape({"paragraph": "English coverage. " * 8},
                            {"paragraph": "Eine Erläuterung zur chinesischen Lesart. " * 20})

    def test_correction_must_match_the_original_at_its_path(self):
        draft = {"paragraphs": ["First paragraph.", "Wrong number: fifty."]}
        wrong = {"path": ["paragraphs", 0], "originalText": "Wrong number: fifty.",
                 "replacement": "Correct number: five thousand."}
        self.assertFalse(pipeline.apply_correction(draft, wrong))
        self.assertEqual(draft["paragraphs"][0], "First paragraph.")
        self.assertTrue(pipeline.apply_correction(draft, {**wrong, "path": ["paragraphs", 1]}))
        self.assertEqual(draft["paragraphs"][1], "Correct number: five thousand.")

    def test_passage_reconstruction_preserves_identity_and_reuses_exact_quotes(self):
        source = {"number": 8, "original": ["上善若水。"], "interpretation": [{"index": 0, "quote": "上善若水。", "paragraphs": ["解读。"]}], "other": None}
        passages = pipeline.extract_passages(source)
        self.assertEqual(len(passages), 2)
        translated = {"passages": [{"id": p["id"], "text": "Water." if p["source"] == "上善若水。" else "Reflection."} for p in passages]}
        result = pipeline.localized_chapter(source, translated)
        self.assertEqual(result["number"], 8)
        self.assertIsNone(result["other"])
        self.assertEqual(result["original"][0], result["interpretation"][0]["quote"])
        with self.assertRaises(ValueError):
            pipeline.localized_chapter(source, {"passages": translated["passages"][:-1]})


if __name__ == "__main__":
    unittest.main()
