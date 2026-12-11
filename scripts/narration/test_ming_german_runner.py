import unittest

from ming_german_runner import input_chunks, pronunciation_overlay, repair_batch_plan
from package_reading import canonical_text


class MingGermanRequestTests(unittest.TestCase):
    def test_explicit_german_request_preserves_the_script(self):
        text = "Ein Becher ist innen hohl.\nDarum kann man ihn füllen."
        chunks = input_chunks({"text": text, "seed": 42, "locale": "de-DE"})
        self.assertEqual(chunks, text.splitlines())
        self.assertEqual(canonical_text(chunks), canonical_text([text]))

    def test_audition_rejects_other_locales_reference_and_invalid_seeds(self):
        valid = {"text": "Der Becher ist hohl.", "seed": 42, "locale": "de-DE"}
        for change in ({"locale": "en-US"}, {"text": ""}, {"seed": True}, {"seed": -1},
                       {"seed": 2**32}, {"ref_audio": "/tmp/voice.wav"}, {"voice": "Other"},
                       {"instruct": "Change narrator"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                input_chunks({**valid, **change})

    def test_pronunciation_overlay_only_changes_renderer_input_when_explicitly_enabled(self):
        source = ["Ähnlich lässt sich Aufmerksamkeit für das Nichtsein lesen."]
        options = {"prosodyVariant": "hyphen-pause"}
        with self.assertRaises(ValueError):
            pronunciation_overlay(source, options)
        rendered, evidence = pronunciation_overlay(source, options, allowed=True)
        self.assertIn("Nicht-Sein, lesen", rendered[0])
        self.assertIn("Nichtsein lesen", source[0])
        self.assertFalse(evidence["changesManuscript"])
        with self.assertRaises(ValueError):
            pronunciation_overlay(source * 2, options, allowed=True)

    def test_batch_keeps_locked_cue_text_and_only_changes_exact_term(self):
        text = "Laozi liest Nichtsein. Laozi-artig ist kein Begriff."
        options = {"text": text, "repairBatchStyle": "name-and-concept"}
        with self.assertRaises(ValueError):
            repair_batch_plan(options)
        manuscript, input_segments, evidence = repair_batch_plan(options, enabled=True)
        self.assertEqual(" ".join(manuscript), text)
        self.assertEqual(input_segments[0], "Lao-zi liest Nicht-Sein.")
        self.assertEqual(input_segments[1], manuscript[1])
        self.assertFalse(evidence["changesManuscript"])

    def test_batch_does_not_accept_an_unanchored_overlay(self):
        with self.assertRaises(ValueError):
            repair_batch_plan({"text": "Die Quelle.", "repairBatchStyle": "name"}, enabled=True)


if __name__ == "__main__":
    unittest.main()
