import unittest

from package_reading import canonical_text
from piper_german_runner import parse_payload


class PiperGermanRequestTests(unittest.TestCase):
    def test_german_passages_keep_canonical_manuscript(self):
        text = "Nichtsein ist hier ein Begriff.\nDas Wort steht im Kapitel."
        result = parse_payload({"locale": "de-DE", "text": text})
        self.assertEqual(result, text.splitlines())
        self.assertEqual(canonical_text(result), canonical_text([text]))

    def test_cannot_silently_switch_locale_voice_or_seed(self):
        request = {"locale": "de-DE", "text": "Nichtsein lesen."}
        for invalid in ({"locale": "en-US"}, {"text": ""}, {"text": None},
                        {"voice": "Other"}, {"instruct": "Change the words"},
                        {"reference": "voice.wav"}, {"seed": 42}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                parse_payload({**request, **invalid})


if __name__ == "__main__":
    unittest.main()
