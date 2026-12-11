"""Keep both app identities wired to the same committed icon family."""
from pathlib import Path
import json
import struct
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "android/apps/zhuangzi/src/main/res"
ANDROID = "{http://schemas.android.com/apk/res/android}"


def png_info(path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return (*struct.unpack(">II", data[16:24]), data[25])


class ZhuangziIconTests(unittest.TestCase):
    def test_selected_black_gold_family(self):
        colors = ET.parse(RES / "values/icon_colors.xml").getroot()
        self.assertEqual(colors.find("color[@name='zhuangzi_icon_background']").text, "#000000")
        exporter = (ROOT / "scripts/prepare_zhuangzi_icons.swift").read_text()
        self.assertIn('Concepts/b-kun-peng.png', exporter)
        self.assertNotIn('appendingPathComponent("butterfly-source.png")', exporter)

    def test_android_manifest_has_launcher_and_round_icons(self):
        app = ET.parse(RES.parent / "AndroidManifest.xml").getroot().find("application")
        self.assertEqual(app.get(ANDROID + "icon"), "@mipmap/ic_launcher")
        self.assertEqual(app.get(ANDROID + "roundIcon"), "@mipmap/ic_launcher_round")

    def test_adaptive_and_themed_icons_have_explicit_layers(self):
        for folder in ("mipmap-anydpi-v26", "mipmap-anydpi-v33"):
            for name in ("ic_launcher", "ic_launcher_round"):
                root = ET.parse(RES / folder / (name + ".xml")).getroot()
                self.assertEqual(root.tag, "adaptive-icon")
                self.assertEqual(root.find("background").get(ANDROID + "drawable"), "@color/zhuangzi_icon_background")
                self.assertEqual(root.find("foreground").get(ANDROID + "drawable"), "@mipmap/ic_launcher_foreground")
                if folder.endswith("33"):
                    self.assertEqual(root.find("monochrome").get(ANDROID + "drawable"), "@mipmap/ic_launcher_monochrome")

    def test_all_density_assets_exist(self):
        for density, legacy, adaptive in (("mdpi",48,108),("hdpi",72,162),("xhdpi",96,216),("xxhdpi",144,324),("xxxhdpi",192,432)):
            for name, size in (("ic_launcher",legacy),("ic_launcher_round",legacy),("ic_launcher_foreground",adaptive),("ic_launcher_monochrome",adaptive)):
                with self.subTest(density=density, name=name):
                    self.assertEqual(png_info(RES / ("mipmap-" + density) / (name + ".png"))[:2], (size,size))

    def test_ios_and_store_master_are_opaque(self):
        asset = ROOT / "apps/Zhuangzi/Resources/Assets.xcassets/AppIcon.appiconset"
        filename = json.loads((asset / "Contents.json").read_text())["images"][0]["filename"]
        self.assertEqual(png_info(asset / filename), (1024,1024,2))
        self.assertEqual(png_info(ROOT / "Products/Zhuangzi/Store/Artwork/icon-512.png"), (512,512,2))


if __name__ == "__main__":
    unittest.main()
