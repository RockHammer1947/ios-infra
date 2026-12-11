import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("calibrate_listening", Path(__file__).with_name("calibrate_listening.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ListeningCalibrationTests(unittest.TestCase):
    source = "Water nourishes every living thing without competing for its place in the world."

    def observations(self):
        return {"recordings": [
            {"id": identity, "locale": "en-US", "status": "model-observation-requires-calibration-and-editor-audit",
             "assessment": {"heardWords": self.source, "pace": pace}}
            for identity, pace in [("clip_a", "comfortable"), ("clip_b", "slow")]
        ]}

    def test_sound_controls_need_correct_words_and_different_pace(self):
        result = module.calibration_report(self.observations(), self.source, "en-US")
        self.assertTrue(result["passed"])
        self.assertFalse(result["narratorApproved"])
        self.assertFalse(result["humanListening"])

    def test_scores_cannot_hide_wrong_transcription(self):
        observations = self.observations()
        observations["recordings"][0]["assessment"]["heardWords"] = "A train arrives at the station after a long delay this evening."
        self.assertFalse(module.calibration_report(observations, self.source, "en-US")["passed"])

    def test_same_pace_for_halved_speed_fails_calibration(self):
        observations = self.observations()
        observations["recordings"][1]["assessment"]["pace"] = "comfortable"
        self.assertFalse(module.calibration_report(observations, self.source, "en-US")["passed"])

    def test_invalid_model_output_is_not_calibration_evidence(self):
        observations = self.observations()
        observations["recordings"][0]["status"] = "invalid-model-observation"
        self.assertFalse(module.calibration_report(observations, self.source, "en-US")["passed"])

    def test_artifact_control_needs_a_lower_quality_score_for_known_degradation(self):
        observations = self.observations()
        for index, row in enumerate(observations["recordings"]):
            row["assessment"].update({"naturalness": 5 if index == 0 else 2,
                                      "observations": "Clear speech." if index == 0 else "Harsh digital distortion and noise."})
        report = module.quality_control_report(observations, self.source, "en-US")
        self.assertTrue(report["passed"])
        self.assertFalse(report["regionalAccentValidated"])
        observations["recordings"][1]["assessment"]["naturalness"] = 5
        self.assertFalse(module.quality_control_report(observations, self.source, "en-US")["passed"])


if __name__ == "__main__":
    unittest.main()
