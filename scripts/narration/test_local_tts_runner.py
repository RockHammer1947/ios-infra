import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("local_tts_runner", Path(__file__).with_name("local_tts_runner.py"))
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class NarrationInputTests(unittest.TestCase):
    def test_regional_portuguese_is_not_collapsed(self):
        self.assertNotEqual(runner.LANGUAGES["pt-PT"][1], runner.LANGUAGES["pt-BR"][1])
        self.assertEqual(runner.LANGUAGES["pt-PT"][0], runner.LANGUAGES["pt-BR"][0])

    def test_split_keeps_every_sentence_and_paragraph(self):
        text = "One short sentence. Another short sentence.\nThe next paragraph."
        chunks = runner.text_chunks(text, maximum_words=4)
        self.assertEqual(chunks, ["One short sentence.", "Another short sentence.", "The next paragraph."])

    def test_unsupported_locale_and_unpunctuated_long_text_fail(self):
        with self.assertRaises(ValueError):
            runner.validated_payload({"locale": "zh-CN", "text": "sample"})
        with self.assertRaises(ValueError):
            runner.text_chunks(" ".join(["word"] * 181))


if __name__ == "__main__":
    unittest.main()
