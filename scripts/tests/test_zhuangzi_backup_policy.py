"""Product-specific backup rules: reader state may migrate, purchase cache may not."""
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
MAIN = ROOT / "android/apps/zhuangzi/src/main"
ANDROID = "{http://schemas.android.com/apk/res/android}"


class ZhuangziBackupPolicyTests(unittest.TestCase):
    def test_manifest_selects_rules_for_both_android_generations(self):
        app = ET.parse(MAIN / "AndroidManifest.xml").getroot().find("application")
        self.assertEqual(app.get(ANDROID + "fullBackupContent"), "@xml/backup_rules")
        self.assertEqual(app.get(ANDROID + "dataExtractionRules"), "@xml/data_extraction_rules")
        self.assertEqual(app.get(ANDROID + "allowBackup"), "true")

    def assertPurchaseCacheExcluded(self, section):
        self.assertIsNotNone(section)
        excluded = {(e.get("domain"), e.get("path")) for e in section.findall("exclude")}
        self.assertIn(("sharedpref", "zhuangzi-purchases.xml"), excluded)
        self.assertNotIn(("sharedpref", "zhuangzi-reader.xml"), excluded)
        self.assertNotIn(("sharedpref", "."), excluded)
        self.assertFalse(section.findall("include"), "Do not inadvertently exclude reader state with a partial include list")

    def test_legacy_cloud_backup_excludes_only_purchase_cache(self):
        self.assertPurchaseCacheExcluded(ET.parse(MAIN / "res/xml/backup_rules.xml").getroot())

    def test_modern_cloud_and_device_transfer_both_exclude_purchase_cache(self):
        root = ET.parse(MAIN / "res/xml/data_extraction_rules.xml").getroot()
        for channel in ("cloud-backup", "device-transfer"):
            with self.subTest(channel=channel):
                self.assertPurchaseCacheExcluded(root.find(channel))


if __name__ == "__main__":
    unittest.main()
