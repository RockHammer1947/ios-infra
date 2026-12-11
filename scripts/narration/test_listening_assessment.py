import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("assess_recordings", Path(__file__).with_name("assess_recordings.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ListeningAssessmentTests(unittest.TestCase):
    def test_empty_chat_tokens_are_not_an_acoustic_assessment(self):
        with self.assertRaises(ValueError):
            module.parse_assessment("<|im_start|>\n<|endoftext|>")

    def test_parses_a_complete_assessment_after_reasoning(self):
        raw = '<think>Ignore this.</think>```json\n{"heardWords":"Water nourishes things.","pace":"comfortable","naturalness":4,"pronunciation":4,"phrasing":3,"observations":"The short pauses follow the sentences.","regionalAccent":"uncertain","accentConfidence":"low"}\n```'
        self.assertEqual(module.parse_assessment(raw)["naturalness"], 4)

    def test_scores_cannot_replace_speech_evidence(self):
        with self.assertRaises(ValueError):
            module.parse_assessment('{"pace":"comfortable","naturalness":5,"pronunciation":5,"phrasing":5}')

    def test_bounded_analysis_keeps_model_output_text_only(self):
        class Model:
            has_talker = True
            def disable_talker(self):
                self.has_talker = False
        model = Model()
        module.prepare_text_analysis_model(model)
        self.assertFalse(model.has_talker)
        options = module.analysis_generation_options()
        self.assertEqual(options["prefill_step_size"], 256)
        self.assertLessEqual(options["max_tokens"], 1024)
        self.assertNotIn("min_available_gib", options)

    def test_unknown_model_cannot_silently_skip_working_set_reduction(self):
        with self.assertRaises(ValueError):
            module.prepare_text_analysis_model(object())

    def test_scores_need_audible_details_and_accent_uncertainty(self):
        with self.assertRaises(ValueError):
            module.parse_assessment('{"heardWords":"Water nourishes things.","pace":"comfortable","naturalness":4,"pronunciation":4,"phrasing":3}')

    def test_region_and_voice_labels_are_not_leaked_to_the_accent_observer(self):
        prompt = module.assessment_prompt("pt-PT")
        self.assertIn("Portuguese", prompt)
        self.assertNotIn("pt-PT", prompt)
        self.assertNotIn("Portugal", prompt)
        self.assertNotIn("Brazil", prompt)
        self.assertEqual(prompt, module.assessment_prompt("pt-BR"))


if __name__ == "__main__":
    unittest.main()
