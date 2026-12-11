import unittest

from review_preview_second_asr import heading_prefix, review


class SecondEngineReviewTests(unittest.TestCase):
    def inputs(self):
        pin = {"sourceSHA256": "w", "pcmSHA256": "p", "sourceFrames": [0, 1024]}
        expected = {key: {**pin, "locale": "pt-PT", "role": role, "expected": text}
                    for key, role, text in [
                        ("control", "control", "Uma frase para ouvir sem texto."),
                        ("heading", "heading", "No dia a dia"),
                        ("heading-context", "heading-context", "No dia a dia, uma frase curta.")]}
        result = {"schemaVersion": 1, "offline": True, "expectedTextProvidedToASR": False,
                  "model": "/models/Qwen3-ASR-0.6B-4bit",
                  "clips": [{**pin, "id": key, "text": text} for key, text in [
                      ("control", "Uma frase para ouvir sem texto."),
                      ("heading", "Nudia, Adia."), ("heading-context", "No dia a dia, uma frase curta.")] ]}
        return expected, result

    def test_context_separates_recognition_uncertainty_from_confirmed_misread(self):
        expected, result = self.inputs()
        report = review(expected, [result])
        self.assertEqual(report["clips"]["heading"]["diagnostic"], "second-engine-context-supports-source-text")
        self.assertFalse(report["timingAccepted"])
        self.assertFalse(report["readyForApp"])
        self.assertIsNone(report["confirmedMisreadCount"])

    def test_wrong_pcm_or_prompted_transcript_never_counts(self):
        expected, result = self.inputs()
        result["clips"][1]["sourceFrames"] = [0, 1023]
        with self.assertRaisesRegex(ValueError, "exact PCM"):
            review(expected, [result])
        result["expectedTextProvidedToASR"] = True
        with self.assertRaisesRegex(ValueError, "blind offline"):
            review(expected, [result])

    def test_context_prefix_cannot_match_in_the_middle_of_a_word(self):
        self.assertFalse(heading_prefix("nodia", ["no", "diabo"]))
        self.assertTrue(heading_prefix("nodiaadia", ["no", "diaadia", "há"]))
        self.assertFalse(heading_prefix("porquê", ["por", "que"]))
