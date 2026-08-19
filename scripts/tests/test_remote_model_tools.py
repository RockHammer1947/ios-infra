import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Optional
import unittest


REPO_ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = REPO_ROOT / "scripts" / "validate_remote_model_manifest.py"
PUBLISHER = REPO_ROOT / "scripts" / "publish_remote_model_r2.py"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class RemoteModelToolsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.data = b"abcdefghij"
        (self.source / "model.onnx").write_bytes(self.data)
        self.license = self.root / "LICENSE-MeloTTS.txt"
        self.license.write_text(
            "Copyright (c) 2024 MyShell.ai\n"
            "Permission is hereby granted, free of charge\n"
            'THE SOFTWARE IS PROVIDED "AS IS"\n',
            encoding="utf-8",
        )
        self.manifest = self.root / "manifest.json"
        self.write_manifest()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def manifest_payload(self) -> dict:
        chunks = [self.data[:4], self.data[4:8], self.data[8:]]
        return {
            "schemaVersion": 1,
            "release": "test-release-v1",
            "engine": "melo",
            "locale": "en",
            "baseURL": "https://models.rockhammerlabs.com/tts/test-release-v1/",
            "files": [
                {
                    "name": "model.onnx",
                    "object": f"{sha256(self.data)[:17]}-model.onnx",
                    "size": len(self.data),
                    "sha256": sha256(self.data),
                    "chunks": [
                        {"offset": 0, "size": 4, "sha256": sha256(chunks[0])},
                        {"offset": 4, "size": 4, "sha256": sha256(chunks[1])},
                        {"offset": 8, "size": 2, "sha256": sha256(chunks[2])},
                    ],
                }
            ],
            "installedSize": len(self.data),
        }

    def write_manifest(self, payload: Optional[dict] = None) -> None:
        self.manifest.write_text(
            json.dumps(payload or self.manifest_payload()),
            encoding="utf-8",
        )

    def run_validator(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(VALIDATOR),
                "--manifest",
                str(self.manifest),
                "--source-dir",
                str(self.source),
                "--json",
            ],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

    def test_validator_accepts_valid_manifest_and_files(self) -> None:
        result = self.run_validator()

        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["release"], "test-release-v1")
        self.assertEqual(report["files"], 1)
        self.assertEqual(report["bytes"], len(self.data))
        self.assertEqual(report["chunks"], 3)

    def test_validator_rejects_wrong_full_file_hash(self) -> None:
        payload = self.manifest_payload()
        payload["files"][0]["sha256"] = "0" * 64
        payload["files"][0]["object"] = f"{'0' * 16}-model.onnx"
        self.write_manifest(payload)

        result = self.run_validator()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("file SHA-256 mismatch", result.stderr)

    def test_validator_rejects_non_contiguous_chunks(self) -> None:
        payload = self.manifest_payload()
        payload["files"][0]["chunks"][1]["offset"] = 5
        self.write_manifest(payload)

        result = self.run_validator()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must start at offset 4", result.stderr)

    def test_validator_rejects_wrong_chunk_hash(self) -> None:
        payload = self.manifest_payload()
        payload["files"][0]["chunks"][1]["sha256"] = "f" * 64
        self.write_manifest(payload)

        result = self.run_validator()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("chunk 1 SHA-256 mismatch", result.stderr)

    def test_validator_rejects_source_path_traversal(self) -> None:
        payload = self.manifest_payload()
        payload["files"][0]["name"] = "../model.onnx"
        self.write_manifest(payload)

        result = self.run_validator()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("safe relative path", result.stderr)

    def test_publisher_is_dry_run_and_publishes_manifest_last(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                str(PUBLISHER),
                "--manifest",
                str(self.manifest),
                "--source-dir",
                str(self.source),
                "--license",
                str(self.license),
                "--bucket",
                "test-models",
                "--wrangler",
                "/definitely/not/installed/wrangler",
            ],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("DRY RUN", result.stdout)
        commands = [line for line in result.stdout.splitlines() if line.startswith("$ ")]
        self.assertEqual(len(commands), 3)
        self.assertIn("test-models/tts/test-release-v1/", commands[0])
        self.assertIn("model.onnx", commands[0])
        self.assertIn("application/octet-stream", commands[0])
        self.assertIn("LICENSE-MeloTTS.txt", commands[1])
        self.assertIn("text/plain; charset=utf-8", commands[1])
        self.assertIn("test-models/tts/test-release-v1/manifest.json", commands[2])
        self.assertIn("application/json", commands[2])
        self.assertIn("public, max-age=31536000, immutable, no-transform", result.stdout)
        self.assertIn("manifest is intentionally last", result.stdout)


if __name__ == "__main__":
    unittest.main()
