"""The release launcher must never pass a Keychain password as an argument."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / "zhuangzi_android_release.py"
SPEC = importlib.util.spec_from_file_location("zz_release", SOURCE)
RELEASE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RELEASE)


class ReleaseSigningTests(unittest.TestCase):
    def test_missing_key_never_reads_or_generates_credentials(self):
        with patch.object(Path, "is_file", return_value=False), patch.object(RELEASE.subprocess, "run") as run:
            with self.assertRaisesRegex(SystemExit, "keystore is missing"):
                RELEASE.main()
            run.assert_not_called()

    def test_keychain_failure_never_starts_gradle(self):
        with patch.object(Path, "is_file", return_value=True), patch.object(
            RELEASE.subprocess, "run", return_value=SimpleNamespace(returncode=44, stdout="")
        ) as run:
            with self.assertRaisesRegex(SystemExit, "Keychain"):
                RELEASE.main()
            self.assertEqual(run.call_count, 1)

    def test_password_is_child_environment_only_and_no_gate_is_bypassed(self):
        sentinel = "test-only-password-not-a-real-key"
        with patch.object(Path, "is_file", return_value=True), patch.object(RELEASE.sys, "argv", [str(SOURCE)]), patch.object(
            RELEASE.subprocess, "run", side_effect=[SimpleNamespace(returncode=0, stdout=sentinel + "\n"), SimpleNamespace(returncode=0)]
        ) as run:
            self.assertEqual(RELEASE.main(), 0)
            command = run.call_args.args[0]
            env = run.call_args.kwargs["env"]
            self.assertNotIn(sentinel, " ".join(command))
            self.assertIn(":apps:zhuangzi:validateZhuangziReleaseSigning", command)
            self.assertEqual(env["ZHUANGZI_ANDROID_KEYSTORE_PASSWORD"], sentinel)
            self.assertEqual(env["ZHUANGZI_ANDROID_KEY_PASSWORD"], sentinel)
            self.assertEqual(env["ZHUANGZI_ANDROID_KEY_ALIAS"], "zhuangzi-upload")
            self.assertNotIn("ALLOW_DRAFT_TESTFLIGHT", command)


if __name__ == "__main__":
    unittest.main()
