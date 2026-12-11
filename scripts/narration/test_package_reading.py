import importlib.util
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

spec = importlib.util.spec_from_file_location("package_reading", Path(__file__).with_name("package_reading.py"))
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)


class PackageReadingTests(unittest.TestCase):
    def source_fixture(self, directory):
        audio = Path(directory) / "audio.wav"
        with wave.open(str(audio), "wb") as stream:
            stream.setparams((1, 2, 1000, 0, "NONE", "not compressed"))
            stream.writeframes(b"\0\0" * 2000)
        metadata = {"schemaVersion": 1, "locale": "fr-FR", "voice": "Aiden", "sampleRate": 1000, "duration": 2,
                    "segments": [{"index": 0, "text": "Water.", "start": 0, "end": 2}]}
        path = Path(directory) / "audio.narration.json"
        path.write_text(json.dumps(metadata))
        transcript = {
            "language": "fr", "expectedTextProvidedToASR": False,
            "timestampMethod": "exact-source-frame-offset-only",
            "sourceAudioSHA256": hashlib.sha256(audio.read_bytes()).hexdigest(),
            "sourceMetadataSHA256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "chunks": [{"index": 0, "sourceFrames": [0, 2000], "timeOffset": 0,
                        "duration": 2, "expected": "Water."}],
            "segments": [{"narrationChunk": 0, "start": 0, "end": 1,
                          "words": [{"word": "Water.", "start": 0, "end": 1}]}],
        }
        return audio, path, transcript

    def test_punctuation_and_utf16_offsets_are_kept_in_source_text(self):
        metadata = {"duration": 4, "segments": [{"text": "😀 L’eau nourrit.", "start": 0, "end": 4}]}
        transcript = {"segments": [{"words": [{"word": "L'eau", "start": 0, "end": 1}, {"word": "nourrit.", "start": 2, "end": 3}]}]}
        result = package.aligned_cues(metadata, transcript)
        self.assertEqual(result["segments"][0]["words"][0]["utf16Offset"], 3)
        self.assertEqual(result["segments"][0]["words"][1]["utf16Length"], 8)

    def test_changed_speech_and_out_of_range_timing_are_not_hidden_by_interpolation(self):
        metadata = {"duration": 2, "segments": [{"text": "Water.", "start": 0, "end": 2}]}
        for word in ({"word": "Wine.", "start": 0, "end": 1}, {"word": "Water.", "start": 0, "end": 5}):
            with self.assertRaises(ValueError):
                package.aligned_cues(metadata, {"segments": [{"words": [word]}]})

    def number_fixture(self, source="😀 fünftausend Zeichen.", observed="5000", locale="de-DE", tail="Zeichen."):
        metadata = {"locale": locale, "duration": 4, "segments": [{"text": source, "start": 0, "end": 4}]}
        transcript = {"segments": [{"words": [
            {"word": observed, "start": 0.5, "end": 1.25},
            {"word": tail, "start": 1.5, "end": 2},
        ]}]}
        return metadata, transcript

    def test_german_thousands_notation_keeps_actual_source_range_and_word_timing(self):
        for numeral in ("5000", " 5.000"):
            with self.subTest(numeral=numeral):
                metadata, transcript = self.number_fixture(observed=numeral)
                original = copy.deepcopy(transcript)
                notes = []
                cues = package.aligned_cues(metadata, transcript, alignment_observations=notes)
                self.assertEqual(cues["segments"][0]["words"][0],
                                 {"utf16Offset": 3, "utf16Length": 11, "start": 0.5, "end": 1.25})
                self.assertEqual(transcript, original)
                self.assertEqual([(note["sourceText"], note["observed"]) for note in notes],
                                 [("fünftausend", numeral)])

    def test_numeric_notation_does_not_accept_wrong_numbers_locale_or_attached_words(self):
        for source, numeral, locale in (
            ("fünftausend Zeichen.", "5,000", "de-DE"),
            ("fünftausend Zeichen.", "-5000", "de-DE"),
            ("fünftausend Zeichen.", "−5000", "de-DE"),
            ("fünftausend Zeichen.", "6000", "de-DE"),
            ("fünftausend Zeichen.", "5000", "fr-FR"),
            ("fünftausend-Zeichen.", "5000", "de-DE"),
            ("-fünftausend Zeichen.", "5000", "de-DE"),
            ("fünftausendste Zeichen.", "5000", "de-DE"),
        ):
            with self.subTest(source=source, numeral=numeral, locale=locale), self.assertRaises(ValueError):
                package.aligned_cues(*self.number_fixture(source, numeral, locale))

    def test_numeric_notation_does_not_allow_a_later_mistranscription(self):
        notes = []
        with self.assertRaisesRegex(ValueError, "ASR does not exactly cover"):
            package.aligned_cues(*self.number_fixture(tail="Seiten."),
                                 alignment_observations=notes)
        self.assertEqual(notes, [])

    def test_french_cardinal_notation_preserves_original_text_and_timing(self):
        metadata, transcript = self.number_fixture(
            source="😀 Sept qualités.", observed=" 7", locale="fr-FR", tail="qualités.")
        original = copy.deepcopy(transcript)
        notes = []
        cues = package.aligned_cues(metadata, transcript, alignment_observations=notes)
        self.assertEqual(cues["segments"][0]["text"], "😀 Sept qualités.")
        self.assertEqual(cues["segments"][0]["words"][0],
                         {"utf16Offset": 3, "utf16Length": 4, "start": .5, "end": 1.25})
        self.assertEqual(transcript, original)
        self.assertEqual([(n["kind"], n["observed"], n["sourceText"]) for n in notes],
                         [("exact-french-cardinal-notation", " 7", "Sept")])

    def test_french_cardinal_notation_rejects_wrong_numbers_signs_and_ordinals(self):
        for source, observed, locale in [
            ("sept qualités.", "6", "fr-FR"),
            ("sept qualités.", "-7", "fr-FR"),
            ("sept qualités.", "7ème", "fr-FR"),
            ("sept qualités.", "07", "fr-FR"),
            ("sept qualités.", "7.0", "fr-FR"),
            ("sept qualités.", "7", "fr-CA"),
            ("vingt-sept qualités.", "7", "fr-FR"),
            ("sept-cent qualités.", "7", "fr-FR"),
            ("sept cent.", "7", "fr-FR"),
            ("septième qualités.", "7", "fr-FR"),
            ("six à sept qualités.", "7", "fr-FR"),
            ("voie qualités.", "voix", "fr-FR"),
        ]:
            with self.subTest(source=source, observed=observed, locale=locale), self.assertRaises(ValueError):
                package.aligned_cues(*self.number_fixture(source, observed, locale, "qualités."))

        for tail in ("cent.", "mille.", "et demi.", "2."):
            with self.subTest(compound=tail), self.assertRaises(ValueError):
                package.aligned_cues(*self.number_fixture(f"sept {tail}", "7", "fr-FR", tail))

    def test_french_cardinal_notation_does_not_mask_an_adjacent_omission(self):
        notes = []
        with self.assertRaises(ValueError):
            package.aligned_cues(*self.number_fixture("sept qualités centrales.", "7", "fr-FR", "centrales."),
                                 alignment_observations=notes)
        self.assertEqual(notes, [])

    def test_german_crossed_word_boundaries_do_not_disguise_a_phrase_change(self):
        metadata = {"locale": "de-DE", "duration": 4,
                    "segments": [{"text": "Nichtsein lesen.", "start": 0, "end": 4}]}
        for observed in (["Nichtsein", "lesen."], ["Nicht", "sein", "lesen."], ["nichts", "einlesen."]):
            transcript = {"segments": [{"words": [
                {"word": word, "start": i, "end": i + .5} for i, word in enumerate(observed)
            ]}]}
            if observed[0] == "nichts":
                with self.assertRaisesRegex(ValueError, "German word boundaries"):
                    package.aligned_cues(metadata, transcript)
            else:
                package.aligned_cues(metadata, transcript)

    def test_chunks_cover_the_whole_file_without_unbounded_resume_loss(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "audio"
            path.write_bytes(b"a" * 1_048_576 + b"b")
            result = package.file_contract(path, "test/audio.m4a")
            self.assertEqual(result["bytes"], 1_048_577)
            self.assertEqual([c["offset"] for c in result["chunks"]], [0, 1_048_576])
            self.assertEqual([c["size"] for c in result["chunks"]], [1_048_576, 1])

    def test_waveform_chunks_can_be_retimed_to_exact_app_segments_without_resynthesis(self):
        text = "Water. It flows."
        metadata = {"duration": 4, "segments": [{"text": text, "start": 0, "end": 4}]}
        transcript = {"segments": [{"words": [
            {"word": "Water.", "start": 0, "end": 1},
            {"word": "It", "start": 2, "end": 2.4},
            {"word": "flows.", "start": 2.4, "end": 3},
        ]}]}
        script = {"schemaVersion": 1, "lines": [text], "segments": ["Water.", "It flows."],
                  "scriptSHA256": hashlib.sha256(text.encode()).hexdigest()}
        cues = package.aligned_cues(metadata, transcript, script)
        self.assertEqual([segment["text"] for segment in cues["segments"]], script["segments"])
        self.assertEqual(cues["segments"][1]["start"], 2)
        self.assertEqual(cues["segments"][1]["words"][0]["utf16Offset"], 0)
        with self.assertRaises(ValueError):
            package.aligned_cues(metadata, transcript, {**script, "segments": ["Wrong text."]})

    def test_non_finite_or_non_numeric_duration_never_enters_a_timeline(self):
        transcript = {"segments": [{"words": [{"word": "Water.", "start": 0, "end": 1}]}]}
        for duration in [float("nan"), float("inf"), True, "2", 0, -1]:
            with self.subTest(duration=duration), self.assertRaises(ValueError):
                package.aligned_cues({"duration": duration,
                    "segments": [{"text": "Water.", "start": 0, "end": 2}]}, transcript)

    def test_non_finite_boolean_and_string_word_timestamps_are_rejected(self):
        metadata = {"duration": 2, "segments": [{"text": "Water.", "start": 0, "end": 2}]}
        for field in ["start", "end"]:
            for value in [float("nan"), float("inf"), True, "1"]:
                word = {"word": "Water.", "start": 0, "end": 1, field: value}
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    package.aligned_cues(metadata, {"segments": [{"words": [word]}]})

    def test_invalid_source_chunk_timing_is_rejected_even_with_a_valid_app_script(self):
        text = "Water."
        script = {"schemaVersion": 1, "lines": [text], "segments": [text],
                  "scriptSHA256": hashlib.sha256(text.encode()).hexdigest()}
        transcript = {"segments": [{"words": [{"word": text, "start": 0, "end": 1}]}]}
        for start, end in [(float("nan"), 2), (0, float("inf")), (True, 2), (0, 3), (1, 0)]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                package.aligned_cues({"duration": 2,
                    "segments": [{"text": text, "start": start, "end": end}]}, transcript, script)

    def test_source_provenance_accepts_only_the_exact_wave_and_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            audio, metadata, transcript = self.source_fixture(directory)
            verified, chunks = package.verify_source(audio, metadata, transcript)
            self.assertEqual(verified["locale"], "fr-FR")
            self.assertEqual(chunks[0]["endFrame"], 2000)

    def test_replaced_audio_or_metadata_cannot_reuse_an_old_transcript(self):
        for field in ["audio", "metadata"]:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as directory:
                audio, metadata, transcript = self.source_fixture(directory)
                target = audio if field == "audio" else metadata
                target.write_bytes(target.read_bytes() + b" ")
                with self.assertRaises(ValueError):
                    package.verify_source(audio, metadata, transcript)

    def test_unbound_prompted_or_wrong_language_transcripts_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            audio, metadata, transcript = self.source_fixture(directory)
            for key, value in [("sourceAudioSHA256", None), ("sourceMetadataSHA256", "0" * 64),
                               ("expectedTextProvidedToASR", True), ("expectedTextProvidedToASR", None),
                               ("timestampMethod", "estimated"), ("language", "de")]:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    package.verify_source(audio, metadata, {**transcript, key: value})

    def test_asr_chunk_frames_and_timestamps_must_match_the_source_ranges(self):
        with tempfile.TemporaryDirectory() as directory:
            audio, metadata, transcript = self.source_fixture(directory)
            for case in ["frames", "chunk", "timing", "missing"]:
                changed = copy.deepcopy(transcript)
                if case == "frames": changed["chunks"][0]["sourceFrames"] = [1, 2000]
                if case == "chunk": changed["segments"][0]["narrationChunk"] = 1
                if case == "timing": changed["segments"][0]["words"][0]["end"] = 2.2
                if case == "missing": changed["chunks"] = []
                with self.subTest(case=case), self.assertRaises(ValueError):
                    package.verify_source(audio, metadata, changed)

    def test_wave_duration_and_sample_rate_are_checked_against_the_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            audio, path, transcript = self.source_fixture(directory)
            original = json.loads(path.read_bytes())
            for key, value in [("duration", 2.1), ("sampleRate", 2000)]:
                path.write_text(json.dumps({**original, key: value}))
                changed = {**transcript, "sourceMetadataSHA256": hashlib.sha256(path.read_bytes()).hexdigest()}
                with self.subTest(key=key), self.assertRaises(ValueError):
                    package.verify_source(audio, path, changed)

    def test_cli_requires_the_actual_app_script_before_any_packaging_work(self):
        result = subprocess.run([sys.executable, str(Path(__file__).with_name("package_reading.py")),
            "--audio", "/missing/audio.wav", "--metadata", "/missing/audio.json", "--asr", "/missing/asr.json",
            "--mount", "/missing/mount", "--output", "/missing/output", "--chapter", "1", "--mode", "original"],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--script", result.stderr)


if __name__ == "__main__":
    unittest.main()
