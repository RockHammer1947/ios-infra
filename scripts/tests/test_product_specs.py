import hashlib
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
    def test_artifact_can_precede_store_setup_but_submission_cannot(self) -> None:
        artifact = self.run_validator("--release-artifact")
        self.assertEqual(artifact.returncode, 0, artifact.stderr)
        submission = self.run_validator("--release")
        self.assertNotEqual(submission.returncode, 0)
        self.assertIn("store spec is not ready", submission.stderr)

    def google_submission_fixture(self) -> tuple[Path, Path]:
        temporary, product = self.copy_product()
        root = Path(temporary.name)
        (root / "RemoteModels").mkdir()
        shutil.copyfile(REPOSITORY / "RemoteModels/melo-en-fp32-v1.json",
                        root / "RemoteModels/melo-en-fp32-v1.json")
        bundle = root / "candidate.aab"
        bundle.write_bytes(b"submission evidence test fixture")
        digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
        path = product / "Store/listing.en-US.json"
        listing = json.loads(path.read_text())
        listing["googleDraft"].update({
            "bundleVersionCode": 5,
            "bundleSHA256": digest,
            "localCandidateVersionCode": 5,
            "localCandidateAABPath": bundle.name,
            "localCandidateAABSHA256": digest,
            "productionDraftBundleVersionCode": 5,
            "productionReleaseSavedForReview": True,
            "productionPreReviewChecksNoBlockingIssues": True,
            "productionAutoReleaseAuthorized": True,
            "appContentDeclarationsPending": [],
            "appContentDeclarationsSaved": [
                "privacy-policy", "ads-declaration", "government-apps", "finance", "health",
                "ad-id-declaration", "testing-credentials", "content-rating", "target-audience-content",
                "data-privacy-security", "trader-status",
            ],
            "dataSafetyFinalized": True,
            "reviewerAccess": {"codesCount": 3, "savedToPrivateInstructions": True, "promotionActiveVerified": True},
            "lastVerifiedInternalVersionCode": 5,
            "lastVerifiedInternalBundleSHA256": digest,
            "localCandidateInternalReleasePublished": True,
            "localCandidateRuntimeVerified": True,
            "pixel8InstalledVersionCode": 5,
            "storeInstalledSameInstallRestoreVerifiedVersionCode": 5,
            "paymentFlowUnchangedFromVerifiedVersionCode": 4,
        })
        path.write_text(json.dumps(listing))
        return root, product

    def test_google_play_submission_can_pass_without_marking_ios_ready(self) -> None:
        root, product = self.google_submission_fixture()
        base = ("--repository-root", str(root), "--spec", str(product / "product.json"), "--release")
        google = self.run_validator(*base, "--release-platform", "google-play")
        self.assertEqual(google.returncode, 0, google.stderr)
        both = self.run_validator(*base)
        self.assertNotEqual(both.returncode, 0)
        self.assertIn("store spec is not ready", both.stderr)

    def test_google_play_submission_requires_matching_runtime_and_policy_evidence(self) -> None:
        root, product = self.google_submission_fixture()
        path = product / "Store/listing.en-US.json"
        original = path.read_text()
        for field, stale_value in (
            ("pixel8InstalledVersionCode", 4),
            ("dataSafetyFinalized", False),
            ("productionAutoReleaseAuthorized", False),
            ("appContentDeclarationsPending", ["trader-status"]),
            ("reviewerAccess", {"codesCount": 3, "savedToPrivateInstructions": True, "promotionActiveVerified": False}),
            ("storeInstalledSameInstallRestoreVerifiedVersionCode", 4),
        ):
            with self.subTest(field=field):
                listing = json.loads(original)
                listing["googleDraft"][field] = stale_value
                path.write_text(json.dumps(listing))
                result = self.run_validator("--repository-root", str(root), "--spec", str(product / "product.json"),
                                            "--release", "--release-platform", "google-play")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(field, result.stderr)

    def test_google_play_submission_rejects_a_replaced_bundle(self) -> None:
        root, product = self.google_submission_fixture()
        (root / "candidate.aab").write_bytes(b"different file")
        result = self.run_validator("--repository-root", str(root), "--spec", str(product / "product.json"),
                                    "--release", "--release-platform", "google-play")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not match the local AAB", result.stderr)

    def test_artifact_still_requires_approved_content_and_configured_analytics(self) -> None:
        _, product = self.copy_product()
        manifest_path = product / "Content/manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["releaseReady"] = False
        manifest_path.write_text(json.dumps(manifest))
        args = ("--repository-root", str(REPOSITORY), "--spec", str(product / "product.json"), "--release-artifact")
        result = self.run_validator(*args)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("content is not release-ready", result.stderr)
        manifest["releaseReady"] = True
        manifest_path.write_text(json.dumps(manifest))
        spec_path = product / "product.json"
        spec = json.loads(spec_path.read_text())
        spec["analytics"]["transport"] = "unconfigured"
        spec_path.write_text(json.dumps(spec))
        result = self.run_validator(*args)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("analytics transport is not configured", result.stderr)

    def test_shared_store_schema_accepts_the_configured_price(self) -> None:
        schema = json.loads((REPOSITORY / "Products/schema/store.schema.json").read_text())
        rule = schema["properties"]["commerce"]["properties"]["usBasePrice"]
        permitted = rule.get("enum", [rule.get("const")])
        price = json.loads((PRODUCT / "Store/store.json").read_text())["commerce"]["usBasePrice"]
        self.assertIn(price, permitted)

    def test_zhuangzi_first_release_targets_all_eligible_users(self) -> None:
        store = json.loads((PRODUCT / "Store/store.json").read_text())
        self.assertEqual(store["release"]["googleInitialRolloutPercent"], 100)
        self.assertEqual(store["release"]["policy"], "manual")
        self.assertEqual(store["availability"]["excludedTerritories"], ["CHN"])

    def test_zhuangzi_rejects_impossible_staged_first_release(self) -> None:
        for percentage in (10, 50, 0, 101, True):
            with self.subTest(percentage=percentage):
                _, product = self.copy_product()
                path = product / "Store/store.json"
                store = json.loads(path.read_text())
                store["release"]["googleInitialRolloutPercent"] = percentage
                path.write_text(json.dumps(store))
                result = self.run_validator("--repository-root", str(REPOSITORY), "--spec", str(product / "product.json"))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("first Google Play release must target all eligible users", result.stderr)

    def test_store_copy_fits_platform_fields_and_actual_trial(self) -> None:
        listing = json.loads((PRODUCT / "Store/listing.en-US.json").read_text())
        for field, limit in [("name", 30), ("appleSubtitle", 30), ("googleShortDescription", 80),
                             ("applePromotionalText", 170), ("appleKeywords", 100), ("description", 4000)]:
            with self.subTest(field=field):
                self.assertTrue(listing[field])
                self.assertLessEqual(len(listing[field]), limit)
        self.assertIn("any three chapters", listing["description"])
        self.assertIn("Chinese narration is not supported", listing["description"])
        apple = listing["appleDraft"]
        both_submitted = apple["submittedForReview"] and listing["googleDraft"]["submittedForReview"]
        self.assertEqual(listing["status"], "submitted-for-review" if both_submitted else "draft-partially-uploaded")
        if apple["submittedForReview"] or apple.get("appReviewDraftStatus") == "ready-for-review-not-submitted":
            self.assertTrue(apple["privacyFinalized"])
            self.assertTrue(apple["buildAttached"])
            self.assertEqual(apple["attachedBuild"], apple["localCandidateBuild"])
            self.assertFalse(apple["appReviewDraftBlockedBy"])
            self.assertCountEqual(apple["appReviewDraftItems"], [
                "ios-app-version", "com.rockhammerlabs.zhuangzi.fullaccess",
            ])
        if apple["submittedForReview"]:
            self.assertEqual(apple["appReviewDraftStatus"], "submitted")
            submission = apple["reviewSubmission"]
            self.assertTrue(submission["id"])
            self.assertCountEqual(submission["itemStatuses"], apple["appReviewDraftItems"])
            if apple["observedReleasePolicy"] == "automatic":
                self.assertTrue(apple["automaticReleaseAuthorized"])

    def test_zhuangzi_does_not_accept_the_other_products_lower_price(self) -> None:
        _, product = self.copy_product()
        path = product / "Store/store.json"
        store = json.loads(path.read_text())
        store["commerce"]["usBasePrice"] = "2.99"
        path.write_text(json.dumps(store))
        result = self.run_validator("--repository-root", str(REPOSITORY), "--spec", str(product / "product.json"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("usBasePrice must be 5.99", result.stderr)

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
        self.assertEqual(report[0]["freeGrants"], 0)
        spec = json.loads((PRODUCT / "product.json").read_text())
        self.assertEqual(spec["commerce"]["chapterTrial"], {"mode": "reader-choice", "limit": 3})
        store = json.loads((PRODUCT / "Store/store.json").read_text())
        self.assertEqual(store["commerce"]["usBasePrice"], "5.99")
        self.assertTrue(report[0]["releaseReady"])

    def test_release_gate_rejects_unreviewed_content(self) -> None:
        _, product = self.copy_product()
        manifest_path = product / "Content/manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["releaseReady"] = False
        manifest_path.write_text(json.dumps(manifest))
        result = self.run_validator("--repository-root", str(REPOSITORY), "--spec", str(product / "product.json"), "--release")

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
        spec_path = product / "product.json"
        spec = json.loads(spec_path.read_text())
        spec["analytics"]["transport"] = "unconfigured"
        spec_path.write_text(json.dumps(spec))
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

    def test_disabled_analytics_is_explicit_and_cannot_be_enabled(self) -> None:
        _, product = self.copy_product()
        spec_path = product / "product.json"
        spec = json.loads(spec_path.read_text())
        spec["analytics"]["transport"] = "disabled"
        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                spec["analytics"]["enabledByDefault"] = enabled
                spec_path.write_text(json.dumps(spec))
                result = self.run_validator("--repository-root", str(REPOSITORY), "--spec", str(spec_path))
                if enabled:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("disabled analytics cannot be enabled", result.stderr)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
