"""Per-bundle required-reason declarations for the actual Zhuangzi framework layout.

Reason choices are documented in docs/content/zhuangzi-privacy-inventory-2026-11-06.md.
An app-level manifest must not silently substitute for an embedded framework's.
"""
from pathlib import Path
import plistlib
import unittest

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = {
    "apps/Zhuangzi": {"UserDefaults": ["CA92.1"]},
    "Modules/Audio": {
        "UserDefaults": ["CA92.1"],
        "FileTimestamp": ["C617.1"],
        "SystemBootTime": ["35F9.1"],
        "DiskSpace": ["E174.1"],
    },
    "Modules/ZhuangziExperience": {"UserDefaults": ["CA92.1"]},
}


class ZhuangziIOSPrivacyTests(unittest.TestCase):
    def test_each_own_bundle_has_the_reasons_its_code_uses(self):
        for bundle, reasons in EXPECTED.items():
            with self.subTest(bundle=bundle):
                with (ROOT / bundle / "Resources/PrivacyInfo.xcprivacy").open("rb") as f:
                    privacy = plistlib.load(f)
                entries = privacy["NSPrivacyAccessedAPITypes"]
                actual = {
                    entry["NSPrivacyAccessedAPIType"]: entry["NSPrivacyAccessedAPITypeReasons"]
                    for entry in entries
                }
                self.assertEqual(len(actual), len(entries), "duplicate API category")
                self.assertEqual(actual, {
                    "NSPrivacyAccessedAPICategory" + category: values
                    for category, values in reasons.items()
                })

    def test_local_diagnostics_do_not_enable_tracking_or_collection(self):
        for bundle in EXPECTED:
            with self.subTest(bundle=bundle):
                with (ROOT / bundle / "Resources/PrivacyInfo.xcprivacy").open("rb") as f:
                    privacy = plistlib.load(f)
                self.assertIs(privacy["NSPrivacyTracking"], False)
                self.assertEqual(privacy["NSPrivacyTrackingDomains"], [])
                if bundle.startswith("Modules/"):
                    self.assertEqual(privacy["NSPrivacyCollectedDataTypes"], [])
                # The app's final collection disclosure still depends on CDN
                # request-log retention. Do not lock it to "nothing collected".

    def test_framework_manifests_are_declared_as_resources(self):
        for module in ("Audio", "ZhuangziExperience"):
            with self.subTest(module=module):
                project = (ROOT / "Modules" / module / "Project.swift").read_text()
                self.assertIn('resources: ["Resources/**"]', project)


if __name__ == "__main__":
    unittest.main()
