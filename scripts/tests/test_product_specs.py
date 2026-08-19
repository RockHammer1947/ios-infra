import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


REPOSITORY = Path(__file__).resolve().parents[2]
VALIDATOR = REPOSITORY / "scripts" / "validate_product_specs.py"
PRODUCT = REPOSITORY / "Products" / "Zhuangzi"


class ProductSpecTests(unittest.TestCase):
    def run_validator(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(VALIDATOR), *arguments],
            cwd=REPOSITORY,
            check=False,
            capture_output=True,
            text=True,
        )

    def copy_product(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        destination = Path(temporary.name) / "Zhuangzi"
        shutil.copytree(PRODUCT, destination)
        return temporary, destination

    def test_development_contract_is_valid(self) -> None:
        result = self.run_validator("--json")

        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report[0]["productId"], "zhuangzi")
        self.assertEqual(report[0]["freeGrants"], 5)
        self.assertFalse(report[0]["releaseReady"])

    def test_release_gate_rejects_unreviewed_content(self) -> None:
        result = self.run_validator("--release")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("content is not release-ready", result.stderr)

    def test_silent_download_policy_is_rejected(self) -> None:
        _, product = self.copy_product()
        spec_path = product / "product.json"
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        spec["narration"]["deliveryPolicy"]["initialDisclosureRequired"] = False
        spec_path.write_text(json.dumps(spec), encoding="utf-8")

        result = self.run_validator(
            "--repository-root", str(REPOSITORY),
            "--spec", str(spec_path),
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must require initial disclosure", result.stderr)

    def test_store_and_product_family_sharing_must_match(self) -> None:
        _, product = self.copy_product()
        store_path = product / "Store" / "store.json"
        store = json.loads(store_path.read_text(encoding="utf-8"))
        store["commerce"]["appleFamilySharing"] = True
        store_path.write_text(json.dumps(store), encoding="utf-8")

        result = self.run_validator(
            "--repository-root", str(REPOSITORY),
            "--spec", str(product / "product.json"),
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("appleFamilySharing differs", result.stderr)

    def test_raw_content_analytics_is_rejected(self) -> None:
        _, product = self.copy_product()
        spec_path = product / "product.json"
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        spec["analytics"]["rawContentCollection"] = True
        spec_path.write_text(json.dumps(spec), encoding="utf-8")

        result = self.run_validator(
            "--repository-root", str(REPOSITORY),
            "--spec", str(spec_path),
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must not collect raw content", result.stderr)

    def test_release_gate_rejects_unconfigured_analytics_transport(self) -> None:
        _, product = self.copy_product()
        content_path = product / "Content" / "manifest.json"
        content = json.loads(content_path.read_text(encoding="utf-8"))
        content["releaseReady"] = True
        content_path.write_text(json.dumps(content), encoding="utf-8")
        store_path = product / "Store" / "store.json"
        store = json.loads(store_path.read_text(encoding="utf-8"))
        store["status"] = "ready"
        store_path.write_text(json.dumps(store), encoding="utf-8")

        result = self.run_validator(
            "--repository-root", str(REPOSITORY),
            "--spec", str(product / "product.json"),
            "--release",
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("analytics transport is not configured", result.stderr)


if __name__ == "__main__":
    unittest.main()
