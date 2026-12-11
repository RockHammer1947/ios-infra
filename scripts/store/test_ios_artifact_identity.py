from pathlib import Path
import plistlib
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from ios_artifact_identity import check_artifact, release_version


class IOSArtifactIdentityTests(unittest.TestCase):
    def test_explicit_versions_and_tag_lanes(self):
        self.assertEqual(release_version("1.1.0"), "1.1.0")
        self.assertEqual(release_version("v1.1.0", tag=True), "1.1.0")
        self.assertEqual(release_version("v1.1.0-beta", tag=True, beta=True), "1.1.0")
        for value, tag, beta in [("", False, False), ("1.1", False, False), ("v1.1.0", True, True),
                                 ("v1.1.0-beta", True, False), ("1.1.0 -foo", False, False)]:
            with self.assertRaises(ValueError):
                release_version(value, tag, beta)

    def test_exact_identity_and_wrong_targets(self):
        with TemporaryDirectory() as d:
            artifact = Path(d) / "release.ipa"
            expected = {"CFBundleIdentifier": "com.example.read", "CFBundleShortVersionString": "1.1.0",
                        "CFBundleVersion": "7"}
            with ZipFile(artifact, "w") as ipa:
                ipa.writestr("Payload/Reader.app/Info.plist", plistlib.dumps(expected))
                ipa.writestr("Payload/Reader.app/Frameworks/Nested.framework/Info.plist", plistlib.dumps({}))
            self.assertEqual(check_artifact(artifact, "com.example.read", "1.1.0", "7"), expected)
            for identity in (("com.example.other", "1.1.0", "7"), ("com.example.read", "1.0.0", "7"),
                             ("com.example.read", "1.1.0", "6")):
                with self.assertRaises(ValueError):
                    check_artifact(artifact, *identity)

    def test_rejects_ambiguous_ipa(self):
        with TemporaryDirectory() as d:
            artifact = Path(d) / "release.ipa"
            with ZipFile(artifact, "w") as ipa:
                ipa.writestr("Payload/Reader.app/Info.plist", plistlib.dumps({}))
                ipa.writestr("Payload/Other.app/Info.plist", plistlib.dumps({}))
            with self.assertRaisesRegex(ValueError, "exactly one"):
                check_artifact(artifact, "com.example.read", "1.1.0", "7")
