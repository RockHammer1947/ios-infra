"""Guard the product-specific Android native rebuild, not just its build flag."""
import importlib.util
from pathlib import Path
import unittest
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/sherpa-onnx-espeak-free/android-build.py"


class ZhuangziNativeBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("zhuangzi_native_build", SCRIPT)
        cls.builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.builder)

    def test_all_existing_android_abis_remain_supported(self):
        self.assertEqual(set(self.builder.ABIS), {"arm64-v8a", "armeabi-v7a", "x86", "x86_64"})

    def test_stripped_or_non_tts_symbols_do_not_prove_safe_engine(self):
        for text in ("", "000100 T OtherFunction\n"):
            with self.assertRaises(ValueError):
                self.builder.validate_symbols(text)

    def test_defined_espeak_functions_are_rejected(self):
        good = "000100 T Java_com_k2fsa_sherpa_onnx_OfflineTts_generateImpl\n"
        self.builder.validate_symbols(good)
        for symbol in ("espeak_Initialize", "espeak_ng_Initialize", "_espeak_Synth"):
            with self.assertRaises(ValueError):
                self.builder.validate_symbols(good + "000200 t " + symbol + "\n")

    def test_old_upstream_native_payload_is_not_accepted_as_noespeak(self):
        with self.assertRaises(ValueError):
            self.builder.validate_native_markers(b"header\x00ESPEAK_DATA_PATH\x00trailer")
        self.builder.validate_native_markers(b"This build has no espeak-ng; unsupported frontend")

    def test_non_16k_load_segment_is_rejected(self):
        self.builder.validate_load_alignment("  LOAD 0x00 0x00 0x00 0x20 0x20 R E 0x4000\n")
        for text in ("", "  LOAD 0x00 0x00 0x00 0x20 0x20 R E 0x1000\n"):
            with self.assertRaises(ValueError):
                self.builder.validate_load_alignment(text)

    def test_unrecorded_artifact_is_rejected_before_packaging(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "changed.aar"
            path.write_bytes(b"not-the-reviewed-native-artifact")
            with self.assertRaises(ValueError):
                self.builder.verify_aar(path, {"aarSHA256": "0" * 64})

    def test_private_dependency_substitution_is_scoped_to_zhuangzi(self):
        gradle = (ROOT / "android/apps/zhuangzi/build.gradle.kts").read_text()
        self.assertIn('substitute(module("com.k2fsa:sherpa-onnx"))', gradle)
        self.assertIn('com.rockhammerlabs.native:sherpa-onnx-zhuangzi:1.13.4-noespeak1', gradle)
        self.assertIn("validateZhuangziNativeEngine", gradle)
        core = (ROOT / "android/core/platform/build.gradle.kts").read_text()
        self.assertIn('com.k2fsa:sherpa-onnx:1.13.4', core)
        self.assertNotIn('sherpa-onnx-zhuangzi', (ROOT / "android/app/build.gradle.kts").read_text())

    def tts_mapping(self):
        prefix = "com.k2fsa.sherpa.onnx."
        return "\n".join(
            f"{prefix}{name} -> {prefix}{name}:\n" + "\n".join(f"    {kind} {field} -> {field}" for kind, field in fields)
            for name, fields in {
                "OfflineTtsConfig": [(prefix + "OfflineTtsModelConfig", "model"), ("java.lang.String", "ruleFsts"), ("java.lang.String", "ruleFars")],
                "OfflineTtsModelConfig": [(prefix + "OfflineTtsVitsModelConfig", "vits"), ("int", "numThreads"), ("java.lang.String", "provider")],
                "OfflineTtsVitsModelConfig": [("java.lang.String", x) for x in ("model", "lexicon", "tokens")],
                "GeneratedAudio": [("float[]", "samples"), ("int", "sampleRate")],
            }.items()
        )

    def test_jni_mapping_rejects_renamed_types_and_fields_and_missing_types(self):
        good = self.tts_mapping()
        self.builder.validate_tts_mapping(good)
        # Actual R8 output omits unchanged fields rather than listing x -> x.
        self.builder.validate_tts_mapping("\n".join(line for line in good.splitlines() if not line.startswith("    ")))
        for bad in (
            good.replace("OfflineTtsModelConfig -> com.k2fsa.sherpa.onnx.OfflineTtsModelConfig:", "OfflineTtsModelConfig -> av0:"),
            good.replace(" model -> model", " model -> a"),
            good.replace(" samples -> samples", " samples -> a"),
            good[:good.index("com.k2fsa.sherpa.onnx.GeneratedAudio ->")],
            "",
        ):
            with self.assertRaises(ValueError):
                self.builder.validate_tts_mapping(bad)


if __name__ == "__main__":
    unittest.main()
