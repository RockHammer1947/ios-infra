import os
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path


REPOSITORY = Path(__file__).resolve().parents[2]
GUARD = REPOSITORY / "scripts" / "check-no-bundled-tts-models.sh"


class PackageGuardTests(unittest.TestCase):
    def make_archive(self, entries: dict[str, bytes], suffix: str = ".aab") -> Path:
        temporary = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
        temporary.close()
        archive = Path(temporary.name)
        self.addCleanup(archive.unlink, missing_ok=True)
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as output:
            for name, contents in entries.items():
                output.writestr(name, contents)
        return archive

    def run_guard(self, artifact: Path, **environment: str) -> subprocess.CompletedProcess[str]:
        merged = os.environ.copy()
        merged.update(environment)
        return subprocess.run(
            [str(GUARD), str(artifact)],
            cwd=REPOSITORY,
            capture_output=True,
            text=True,
            check=False,
            env=merged,
        )

    def test_tiny_manifest_and_license_are_allowed(self) -> None:
        artifact = self.make_archive({
            "base/assets/melo-en-fp32-v1.json": b"{}",
            "base/assets/LICENSE-MeloTTS.txt": b"MIT",
        })

        result = self.run_guard(artifact)

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_model_payload_is_rejected_even_after_directory_or_file_rename(self) -> None:
        artifact = self.make_archive({"base/assets/voice/payload.onnx": b"model"})

        result = self.run_guard(artifact)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("model payload", result.stderr)

    def test_aab_size_limit_is_enforced(self) -> None:
        artifact = self.make_archive({"base/assets/manifest.json": b"{}"})

        result = self.run_guard(artifact, AAB_MAX_BYTES="1")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("AAB size", result.stderr)


if __name__ == "__main__":
    unittest.main()
