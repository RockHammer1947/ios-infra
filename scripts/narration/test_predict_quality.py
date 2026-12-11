import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("predict_quality", Path(__file__).with_name("predict_quality.py"))
quality = importlib.util.module_from_spec(spec)
spec.loader.exec_module(quality)


class QualityPredictionTests(unittest.TestCase):
    def test_queue_envelope_is_required_and_assets_are_resolved_from_the_spec(self):
        spec = {"provider": "changdao-narration-mos-v1", "assets": {"a": "/nas/a.wav"},
                "payload": {"samples": [{"id": "a", "asset": "a"}]}}
        self.assertEqual(quality.queued_spec({"spec": spec}), spec)
        with self.assertRaises(ValueError):
            quality.queued_spec(spec)
        with self.assertRaises(ValueError):
            quality.queued_spec({"spec": {**spec, "assets": {}}})
        with self.assertRaises(ValueError):
            quality.queued_spec({"spec": {**spec, "payload": {"samples": spec["payload"]["samples"] * 2}}})

    def test_calibration_does_not_approve_an_unresponsive_or_invalid_scorer(self):
        self.assertFalse(quality.calibration({"clean": 4.8, "degraded": 4.8})["passed"])
        self.assertFalse(quality.calibration({"clean": 3.2, "degraded": 2.5})["passed"])
        self.assertFalse(quality.calibration({"clean": float("nan"), "degraded": 1.0})["passed"])
        self.assertFalse(quality.calibration({"clean": 4.5})["passed"])
        result = quality.calibration({"clean": 4.4, "degraded": 2.0})
        self.assertTrue(result["passed"])
        self.assertFalse(result["narratorApproved"])
        self.assertFalse(result["regionalAccentValidated"])

    def test_runtime_refuses_unmounted_or_outside_storage_and_missing_dependencies(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            config = {"storage_mount": str(root), "model_path": str(root / "weights.pth"),
                      "source_path": str(root / "source"), "extractor_path": str(root / "extractor")}
            with self.assertRaises(ValueError):
                quality.validate_runtime(config, root / "result.json", mounted=lambda _: True)
            Path(config["model_path"]).write_bytes(b"fixture")
            Path(config["source_path"]).mkdir()
            Path(config["source_path"], "utmosv2").mkdir()
            Path(config["extractor_path"]).mkdir()
            for name in ("config.json", "preprocessor_config.json"):
                Path(config["extractor_path"], name).write_text("{}")
            quality.validate_runtime(config, root / "result.json", mounted=lambda _: True)
            with self.assertRaises(ValueError):
                quality.validate_runtime(config, root.parent / "outside.json", mounted=lambda _: True)
            with self.assertRaises(ValueError):
                quality.validate_runtime(config, root / "result.json", mounted=lambda _: False)

    def test_checkpoints_are_loaded_without_pickle_code_or_network_initializers(self):
        source = Path(__file__).with_name("predict_quality.py").read_text()
        self.assertIn("weights_only=True", source)
        self.assertIn("strict=True", source)
        self.assertIn('pretrained=False', source)
        self.assertIn('"HF_HUB_OFFLINE"', source)
        self.assertNotIn("weights_only=False", source)


if __name__ == "__main__":
    unittest.main()
