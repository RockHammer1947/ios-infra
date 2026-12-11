"""Release packaging contracts for public support and native-library notices."""
from pathlib import Path
import hashlib
import unittest

ROOT = Path(__file__).resolve().parents[2]


class ZhuangziLegalAssetsTests(unittest.TestCase):
    def test_ios_notices_include_attributions_and_full_license_terms(self):
        text = (ROOT / "Products/Zhuangzi/Legal/THIRD_PARTY_NOTICES.txt").read_text()
        self.assertIn("Zhuangzi: Taoist Stories", text)
        self.assertIn("sherpa-onnx 1.13.3", text)
        self.assertIn("MeloTTS English model", text)
        self.assertIn("ONNX Runtime", text)
        self.assertIn("END OF TERMS AND CONDITIONS", text)
        self.assertGreaterEqual(text.count("Permission is hereby granted, free of charge"), 2)
        for component in ("Kaldi native fbank 1.22.3", "kaldi-decoder 0.3.0",
                          "kaldifst 1.8.0", "OpenFst 1.8.5-2026-04-10",
                          "simple-sentencepiece 0.7", "Eigen 3.4.0", "hclust-cpp 2026-02-25"):
            self.assertIn(component, text)
        self.assertIn("Mozilla Public License Version 2.0", text)
        self.assertIn("ONNX Runtime 1.26.0", text)
        self.assertNotIn("Zhuangzi Android native build", text)
        self.assertNotIn("Chang Dao for Android", text)

    def test_ios_app_bundles_readable_notices(self):
        project = (ROOT / "apps/Zhuangzi/Project.swift").read_text()
        self.assertIn('"../../Products/Zhuangzi/Legal/THIRD_PARTY_NOTICES.txt"', project)
        view = (ROOT / "Modules/ZhuangziExperience/Sources/ZhuangziSettingsView.swift").read_text()
        self.assertIn('resource: "THIRD_PARTY_NOTICES"', view)
        self.assertIn('forResource: resource, withExtension: "txt"', view)
        self.assertIn('en: "Third-Party Notices"', view)
        self.assertIn(".textSelection(.enabled)", view)
        self.assertIn("LazyVStack", view)
        self.assertIn('"ONNXRUNTIME_THIRD_PARTY_NOTICES"', view)
        self.assertIn('"../../Products/Zhuangzi/Legal/ONNXRUNTIME_THIRD_PARTY_NOTICES.txt"', project)

    def test_runtime_notices_match_verified_upstream_versions(self):
        # Downloaded independently from both official v1.26.0 (iOS) and v1.27.0
        # (Android) tags; these releases publish identical notice bytes.
        notice = ROOT / "Products/Zhuangzi/Legal/ONNXRUNTIME_THIRD_PARTY_NOTICES.txt"
        self.assertEqual(hashlib.sha256(notice.read_bytes()).hexdigest(),
                         "0e07b95f3a8d6230037707c5c4a2b554d12c4cb67369669ac255635528ffcee2")

    def test_ios_settings_links_match_published_product_pages(self):
        view = (ROOT / "Modules/ZhuangziExperience/Sources/ZhuangziSettingsView.swift").read_text()
        self.assertIn('https://rockhammerlabs.com/zhuangzi/support/', view)
        self.assertIn('https://rockhammerlabs.com/zhuangzi/privacy/', view)

    def test_android_settings_exposes_product_links_source_and_local_notices(self):
        view = (ROOT / "android/apps/zhuangzi/src/main/java/com/rockhammerlabs/zhuangzi/FullBookReader.kt").read_text()
        for value in ("https://rockhammerlabs.com/zhuangzi/privacy/",
                      "https://rockhammerlabs.com/zhuangzi/support/",
                      "https://www.gutenberg.org/ebooks/59709",
                      "Legal/THIRD_PARTY_NOTICES-Android.txt"):
            self.assertIn(value, view)
        self.assertIn("SelectionContainer", view)

    def test_android_notice_is_an_explicit_runtime_asset(self):
        text = (ROOT / "Products/Zhuangzi/Legal/THIRD_PARTY_NOTICES-Android.txt").read_text()
        self.assertIn("Zhuangzi: Taoist Stories for Android", text)
        self.assertIn("1.13.4-noespeak1", text)
        gradle = (ROOT / "android/apps/zhuangzi/build.gradle.kts").read_text()
        self.assertIn('"Legal/THIRD_PARTY_NOTICES-Android.txt"', gradle)


if __name__ == "__main__":
    unittest.main()
