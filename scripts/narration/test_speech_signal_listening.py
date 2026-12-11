import copy
import hashlib
import json
import unittest

from speech_signal_listening import (
    SIGNAL_STATUS, calibration_report, parse_signal_comparison, signal_prompt,
)


class SpeechSignalListeningTests(unittest.TestCase):
    text = "The quiet room allows every spoken word to be heard without extra effort today."

    def assessment(self, preferred, artifact="noise", identical=False):
        clean = {"heardWords": self.text, "backgroundNoise": "none", "distortion": "none",
                 "timing": "continuous", "observations": "Clear speech without a competing sound."}
        degraded = {**clean, "observations": "An obvious unwanted artifact masks the speech."}
        degraded[{"noise": "backgroundNoise", "clipping": "distortion", "timing": "timing"}[artifact]] = "broken" if artifact == "timing" else "obvious"
        if preferred == "A": a, b = clean, degraded
        elif preferred == "B": a, b = degraded, clean
        else: a, b = (degraded, degraded) if identical else (clean, clean)
        return {"A": copy.deepcopy(a), "B": copy.deepcopy(b), "preferred": preferred,
                "reason": "Compared unwanted interference with the speech signal, not its subject."}

    def fixture(self):
        groups = []
        observations = []
        sources = {}
        for index, (locale, artifact) in enumerate([("de-DE", "noise"), ("fr-FR", "clipping"), ("pt-PT", "timing")]):
            clean, degraded = f"u{index}", f"v{index}"
            digests = {k: {"sha256": hashlib.sha256((k + "file").encode()).hexdigest(),
                           "pcmSHA256": hashlib.sha256((k + "pcm").encode()).hexdigest()}
                       for k in [clean, degraded]}
            cases = []
            for i, pair in enumerate([[clean, degraded], [degraded, clean], [clean, clean], [degraded, degraded]]):
                identity = f"g{index}c{i}"
                cases.append({"id": identity, "assets": pair})
                preferred = "A" if i == 0 else "B" if i == 1 else "tie"
                observations.append({"id": identity, "locale": locale, "assetKeys": pair,
                    "audioDigests": copy.deepcopy([digests[k] for k in pair]), "status": SIGNAL_STATUS,
                    "assessment": self.assessment(preferred, artifact, identical=i == 3)})
            groups.append({"id": f"g{index}", "locale": locale, "artifact": artifact,
                           "cleanAsset": clean, "degradedAsset": degraded,
                           "assetDigests": digests, "cases": cases})
            sources[clean] = self.text
        return {"schemaVersion": 1, "groups": groups}, {"comparisons": observations}, sources

    def report(self, observations=None, controls=None, sources=None):
        default_controls, default_observations, default_sources = self.fixture()
        return calibration_report(observations or default_observations,
                                  controls or default_controls, sources or default_sources)

    def test_prompt_defines_speech_signal_not_thematic_ambience(self):
        prompt = signal_prompt("pt-PT")
        self.assertEqual(prompt, signal_prompt("pt-BR"))
        self.assertIn("not whether background sounds fit the subject", prompt)
        self.assertIn("Unwanted noise", prompt)
        for hidden in ["Portugal", "Brazil", "MOSS", "Qwen", "Aiden", self.text]:
            self.assertNotIn(hidden, prompt)

    def test_structured_acoustic_uncertainty_is_retained(self):
        value = self.assessment("uncertain")
        value["A"]["distortion"] = "uncertain"
        self.assertEqual(parse_signal_comparison(json.dumps(value)), value)

    def test_scoring_extra_fields_and_empty_evidence_fail(self):
        for mutation in ["score", "extra", "empty", "bad_enum"]:
            value = self.assessment("A")
            if mutation == "score": value["naturalness"] = 5
            elif mutation == "extra": value["A"]["narratorApproved"] = True
            elif mutation == "empty": value["B"]["observations"] = ""
            else: value["B"]["timing"] = "pleasant"
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                parse_signal_comparison(json.dumps(value))

    def test_twelve_held_out_cases_pass_only_coarse_signal_gate(self):
        result = self.report()
        self.assertTrue(result["passed"])
        self.assertEqual(result["casesPassed"], 12)
        self.assertFalse(result["narratorApproved"])
        self.assertFalse(result["naturalnessValidated"])
        self.assertFalse(result["regionalAccentValidated"])
        self.assertFalse(result["humanListening"])

    def test_first_position_bias_and_blanket_ties_fail(self):
        for preferred in ["A", "tie", "uncertain"]:
            controls, observations, sources = self.fixture()
            for row in observations["comparisons"]: row["assessment"]["preferred"] = preferred
            self.assertFalse(self.report(observations, controls, sources)["passed"])

    def test_correct_preference_cannot_hide_failure_to_hear_noise(self):
        controls, observations, sources = self.fixture()
        observations["comparisons"][0]["assessment"]["B"]["backgroundNoise"] = "none"
        self.assertFalse(self.report(observations, controls, sources)["passed"])

    def test_hallucinated_obvious_clean_distortion_fails(self):
        controls, observations, sources = self.fixture()
        observations["comparisons"][0]["assessment"]["A"]["distortion"] = "obvious"
        self.assertFalse(self.report(observations, controls, sources)["passed"])

    def test_identical_pcm_requires_identical_feature_categories(self):
        controls, observations, sources = self.fixture()
        observations["comparisons"][2]["assessment"]["B"]["backgroundNoise"] = "slight"
        self.assertFalse(self.report(observations, controls, sources)["passed"])

    def test_wrong_clean_words_fail_despite_correct_acoustic_labels(self):
        controls, observations, sources = self.fixture()
        observations["comparisons"][0]["assessment"]["A"]["heardWords"] = "An entirely different sentence arrived here."
        self.assertFalse(self.report(observations, controls, sources)["passed"])

    def test_relabelled_or_replayed_audio_is_rejected(self):
        controls, observations, sources = self.fixture()
        observations["comparisons"][0]["audioDigests"][0]["sha256"] = "f" * 64
        with self.assertRaises(ValueError): self.report(observations, controls, sources)

    def test_three_distinct_language_groups_and_source_pcm_are_required(self):
        for mutation in ["missing_group", "duplicate_locale", "same_pcm"]:
            controls, observations, sources = self.fixture()
            if mutation == "missing_group": controls["groups"].pop()
            elif mutation == "duplicate_locale": controls["groups"][1]["locale"] = "de-DE"
            else:
                group = controls["groups"][1]
                group["assetDigests"][group["cleanAsset"]]["pcmSHA256"] = controls["groups"][0]["assetDigests"]["u0"]["pcmSHA256"]
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.report(observations, controls, sources)

    def test_missing_or_duplicate_observations_are_not_success(self):
        for mutation in ["missing", "duplicate"]:
            controls, observations, sources = self.fixture()
            if mutation == "missing": observations["comparisons"].pop()
            else: observations["comparisons"][-1] = observations["comparisons"][0]
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.report(observations, controls, sources)

    def test_invalid_model_output_is_a_failed_case(self):
        controls, observations, sources = self.fixture()
        observations["comparisons"][0]["status"] = "invalid-signal-observation"
        self.assertFalse(self.report(observations, controls, sources)["passed"])

    def test_original_thematic_noise_preference_remains_a_failure(self):
        controls, observations, sources = self.fixture()
        row = observations["comparisons"][0]
        row["assessment"]["preferred"] = "B"
        row["assessment"]["reason"] = "The flowing water fits the subject of the passage."
        self.assertFalse(self.report(observations, controls, sources)["passed"])


if __name__ == "__main__":
    unittest.main()
