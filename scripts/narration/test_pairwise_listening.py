import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import tempfile
import unittest
import wave


spec = importlib.util.spec_from_file_location(
    "pairwise_listening", Path(__file__).with_name("pairwise_listening.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PairwiseListeningTests(unittest.TestCase):
    source = "Water nourishes every living thing without competing for its place in the world."

    def assessment(self, preferred):
        return {"A": {"heardWords": self.source, "observations": "Speech is clear."},
                "B": {"heardWords": self.source, "observations": "Speech has rough digital edges."},
                "preferred": preferred, "reason": "Compared audible distortion, not the voice identity."}

    def controls(self):
        return {"locale": "de-DE", "cleanAsset": "u", "degradedAsset": "v",
                "assetDigests": {
                    "u": {"sha256": "1" * 64, "pcmSHA256": "3" * 64},
                    "v": {"sha256": "2" * 64, "pcmSHA256": "4" * 64}},
                "cases": [{"id": f"p{i}", "assets": pair}
                          for i, pair in enumerate((["u", "v"], ["v", "u"],
                                                    ["u", "u"], ["v", "v"]))]}

    def observations(self):
        controls = self.controls()
        rows = []
        for case, preferred in zip(controls["cases"], ["A", "B", "tie", "tie"]):
            rows.append({"id": case["id"], "locale": "de-DE",
                         "assetKeys": case["assets"],
                         "audioDigests": [controls["assetDigests"][a] for a in case["assets"]],
                         "status": "model-comparison-requires-calibration",
                         "assessment": self.assessment(preferred)})
        return {"comparisons": rows}

    def test_prompt_hides_region_model_voice_and_expected_content(self):
        prompt = module.comparison_prompt("pt-PT")
        self.assertEqual(prompt, module.comparison_prompt("pt-BR"))
        self.assertIn("Portuguese", prompt)
        self.assertIn("tie", prompt)
        for hidden in ("Portugal", "Brazil", "Aiden", "MOSS", "Qwen", self.source):
            self.assertNotIn(hidden, prompt)

    def test_parse_requires_two_observations_but_accepts_honest_uncertainty(self):
        assessment = self.assessment("uncertain")
        raw = '<think>discarded</think>```json\n' + json.dumps(assessment) + '\n```'
        self.assertEqual(module.parse_comparison(raw), assessment)

    def test_invalid_or_scoring_only_output_cannot_pass_as_comparison(self):
        invalid = [{"preferred": "A"}, self.assessment("neither"),
                   dict(self.assessment("A"), narratorApproved=True)]
        empty = self.assessment("A"); empty["B"]["observations"] = ""; invalid.append(empty)
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                module.parse_comparison(json.dumps(value))

    def test_swapped_and_identical_controls_pass_only_the_coarse_gate(self):
        result = module.calibration_report(self.observations(), self.controls(), self.source)
        self.assertTrue(result["passed"])
        self.assertEqual(len(result["checks"]), 4)
        self.assertFalse(result["humanListening"])
        self.assertFalse(result["narratorApproved"])
        self.assertFalse(result["regionalAccentValidated"])

    def test_always_choosing_the_first_recording_fails(self):
        observations = self.observations()
        for row in observations["comparisons"]:
            row["assessment"]["preferred"] = "A"
        self.assertFalse(module.calibration_report(observations, self.controls(), self.source)["passed"])

    def test_always_tying_or_being_uncertain_fails(self):
        for preferred in ("tie", "uncertain"):
            observations = self.observations()
            for row in observations["comparisons"]:
                row["assessment"]["preferred"] = preferred
            self.assertFalse(module.calibration_report(observations, self.controls(), self.source)["passed"])

    def test_wrong_clean_words_fail_even_with_the_expected_preferences(self):
        observations = self.observations()
        observations["comparisons"][1]["assessment"]["B"]["heardWords"] = "A train arrives in the city."
        self.assertFalse(module.calibration_report(observations, self.controls(), self.source)["passed"])

    def test_missing_duplicate_or_same_pcm_controls_are_rejected(self):
        for change in ("missing", "duplicate", "identical"):
            controls = self.controls()
            if change == "missing":
                controls["cases"].pop()
            elif change == "duplicate":
                controls["cases"][3]["assets"] = ["u", "u"]
            else:
                controls["assetDigests"]["v"]["pcmSHA256"] = "3" * 64
            with self.subTest(change=change), self.assertRaises(ValueError):
                module.calibration_report(self.observations(), controls, self.source)

    def test_replayed_or_relabelled_audio_is_not_calibration_evidence(self):
        observations = self.observations()
        observations["comparisons"][0]["audioDigests"][0] = {"sha256": "f" * 64, "pcmSHA256": "e" * 64}
        with self.assertRaises(ValueError):
            module.calibration_report(observations, self.controls(), self.source)

    def test_invalid_model_status_is_a_failed_check_not_an_approval(self):
        observations = self.observations()
        observations["comparisons"][0]["status"] = "invalid-model-comparison"
        result = module.calibration_report(observations, self.controls(), self.source)
        self.assertFalse(result["passed"])

    def test_inference_request_has_no_control_answers_or_unsafe_file_stems(self):
        request = {"assets": {"u": "/nas/u.wav", "v": "/nas/v.wav"},
                   "payload": {"comparisons": [{"id": "p1", "locale": "de-DE", "assets": ["u", "v"]}]}}
        self.assertEqual(len(module.validate_pairs(request)), 1)
        for field, value in (("expectedPreference", "A"), ("voice", "Ryan"), ("id", "../escape")):
            changed = json.loads(json.dumps(request))
            changed["payload"]["comparisons"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                module.validate_pairs(changed)

    def test_unknown_assets_and_unbounded_pair_batches_are_rejected(self):
        pair = {"id": "p", "locale": "de-DE", "assets": ["u", "missing"]}
        with self.assertRaises(ValueError):
            module.validate_pairs({"assets": {"u": "/nas/u.wav"}, "payload": {"comparisons": [pair]}})
        pair["assets"] = ["u", "u"]
        with self.assertRaises(ValueError):
            module.validate_pairs({"assets": {"u": "/nas/u.wav"}, "payload": {"comparisons": [pair] * 13}})

    @staticmethod
    def wav(path, seconds=0.6, silent=False):
        samples = [0 if silent else (700 if i % 2 else -700) for i in range(int(seconds * 16000))]
        with wave.open(str(path), "wb") as output:
            output.setnchannels(1); output.setsampwidth(2); output.setframerate(16000)
            output.writeframes(struct.pack('<' + 'h' * len(samples), *samples))
        return struct.pack('<' + 'h' * len(samples), *samples)

    def test_audio_inspection_pins_both_container_and_pcm_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            mount = Path(directory); path = mount / 'clip.wav'; pcm = self.wav(path)
            record = module.inspect_audio(path, mount)
            self.assertEqual(record["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(record["pcmSHA256"], hashlib.sha256(pcm).hexdigest())
            self.assertAlmostEqual(record["durationSeconds"], 0.6)

    def test_audio_cannot_escape_nas_through_a_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); mount = root / 'nas'; mount.mkdir()
            outside = root / 'outside.wav'; self.wav(outside)
            link = mount / 'clip.wav'; link.symlink_to(outside)
            with self.assertRaises(ValueError):
                module.inspect_audio(link, mount)

    def test_long_silent_and_truncated_waves_are_rejected_before_inference(self):
        with tempfile.TemporaryDirectory() as directory:
            mount = Path(directory)
            for name, seconds, silent in [('long', 31, False), ('silent', 0.6, True), ('short', 0.1, False)]:
                path = mount / (name + '.wav'); self.wav(path, seconds, silent)
                with self.subTest(name=name), self.assertRaises(ValueError):
                    module.inspect_audio(path, mount)
            path = mount / 'truncated.wav'; self.wav(path)
            path.write_bytes(path.read_bytes()[:-200])
            with self.assertRaises(ValueError):
                module.inspect_audio(path, mount)


if __name__ == "__main__":
    unittest.main()
