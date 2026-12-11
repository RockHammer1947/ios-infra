import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("audit_audio", Path(__file__).with_name("audit_audio.py"))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AudioAuditTests(unittest.TestCase):
    def test_french_apostrophe_typography_is_not_a_pronunciation_error(self):
        self.assertEqual(audit.words("L’eau. Il s’agit d’agir."), audit.words("L'eau. Il s'agit d'agir."))

    def test_accents_are_retained_for_distinct_words(self):
        self.assertNotEqual(audit.words("à"), audit.words("a"))
        self.assertEqual(audit.edit_distance(["o", "caminho"], ["o", "caminho"]), 0)

    def test_fidelity_audit_requires_existing_local_weights_and_nas_outputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = {"storage_mount": str(root), "model_path": str(root / "missing")}
            with self.assertRaises(ValueError):
                audit.validate_runtime(config, root / "audit.json", mounted=lambda _: True)
            model = root / "model"
            model.mkdir()
            (model / "config.json").write_text("{}")
            (model / "weights.safetensors").write_bytes(b"fixture")
            config["model_path"] = str(model)
            self.assertEqual(audit.validate_runtime(config, root / "audit.json", mounted=lambda _: True), model.resolve())
            with self.assertRaises(ValueError):
                audit.validate_runtime(config, root.parent / "outside.json", mounted=lambda _: True)
            with self.assertRaises(ValueError):
                audit.validate_runtime(config, root / "audit.json", mounted=lambda _: False)


if __name__ == "__main__":
    unittest.main()
