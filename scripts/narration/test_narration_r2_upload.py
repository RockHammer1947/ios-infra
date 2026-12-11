from copy import deepcopy
from hashlib import sha256
import importlib.util
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from narration_r2_upload import (
    S3Failure, delivery_intent, execute_delivery, require_confirmation, s3_adapter, target_identity,
)
from production_preflight import identity
import test_narration_r2_readback as readback_tests


ACCOUNT = "a" * 32
BUCKET = "fixture-bucket"
ORIGIN = "https://assets.example.org"
DATA = readback_tests.DATA


class R2UploadTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.target = target_identity(ACCOUNT, BUCKET, "default", ORIGIN)
        self.plan = {"catalogCandidate": {"manifest": {"locale": "de-DE", "contentVersion": "v1"}}}
        self.rows = {}
        for name, mime in (("audio.m4a", "audio/mp4"), ("cues.json", "application/json")):
            path = self.root / name
            path.write_bytes(DATA)
            self.rows[name] = ({"objectKey": name, "source": str(path), "sha256": sha256(DATA).hexdigest(),
                                "bytes": len(DATA), "contentType": mime}, {})
        self.store, self.calls = {}, []
        self.race = None
        self.bound = True
        self.get_error = None
        self.extra_list = []

    def binding(self, path, query):
        if path.endswith("/objects"):
            self.assertEqual(path, f"/accounts/{ACCOUNT}/r2/buckets/{BUCKET}/objects")
            self.assertEqual(query["prefix"], "narration/de-DE/v1/")
            rows = [*self.extra_list, *[
                {"key": key, "size": len(data), "storage_class": "Standard" if klass == "STANDARD" else klass}
                for key, (data, _, klass) in self.store.items()]]
            start = int(query.get("cursor", 0))
            end = start + query["per_page"]
            return {"success": True, "errors": [],
                    "result_info": {"is_truncated": end < len(rows), "cursor": str(end) if end < len(rows) else None},
                    "result": rows[start:end]}
        self.assertEqual(path, f"/accounts/{ACCOUNT}/r2/buckets/{BUCKET}/domains/custom/assets.example.org")
        self.assertEqual(query, {})
        return {"success": True, "errors": [], "result": {
            "domain": "assets.example.org", "enabled": self.bound, "status": {"ownership": "active", "ssl": "active"}}}

    def s3(self, operation, **arguments):
        key = arguments["Key"]
        self.calls.append((operation, key))
        self.assertEqual(arguments["Bucket"], BUCKET)
        if operation == "get_object":
            if self.get_error:
                raise S3Failure(operation, self.get_error)
            if key not in self.store:
                raise S3Failure(operation, 404)
            body, mime, klass = self.store[key]
            return {"Body": BytesIO(body), "ContentLength": len(body), "ContentType": mime, "StorageClass": klass}
        self.assertEqual(operation, "put_object")
        self.assertEqual(arguments["IfNoneMatch"], "*")
        self.assertEqual(arguments["StorageClass"], "STANDARD")
        self.assertEqual(arguments["Body"], DATA)
        if self.race and key == self.race[0]:
            self.store[key] = self.race[1:]
            raise S3Failure(operation, 412)
        self.assertNotIn(key, self.store)
        self.store[key] = (DATA, arguments["ContentType"], "STANDARD")
        return {}

    def execute(self):
        with patch("narration_r2_upload.edition_objects", return_value=(ORIGIN, self.rows)):
            return execute_delivery(self.plan, self.target, self.root, self.s3, self.binding)

    def test_conditionally_create_then_recheck_without_overwriting(self):
        self.store["audio.m4a"] = (DATA, "audio/mp4", "STANDARD")
        first = self.execute()
        self.assertEqual(first["conditionalPutsAttempted"], 1)
        self.assertEqual([row["action"] for row in first["objects"]], ["verified-existing", "conditionally-created"])
        replay = self.execute()
        self.assertEqual(replay["conditionalPutsAttempted"], 0)
        self.assertFalse(replay["networkWritesPerformed"])
        self.assertFalse(first["storageClassVerified"])
        self.assertFalse(first["readyForApp"])

    def test_complete_edition_upload_and_restart_with_paginated_object_listing(self):
        plan = readback_tests.R2ReadbackTests().book()
        for row in plan["objects"]:
            row["source"] = str(self.root / Path(row["source"]).name)
        first = execute_delivery(plan, self.target, self.root, self.s3, self.binding)
        self.assertEqual(first["conditionalPutsAttempted"], 324)
        self.assertEqual(len(self.store), 324)
        self.calls.clear()
        retry = execute_delivery(plan, self.target, self.root, self.s3, self.binding)
        self.assertEqual(retry["conditionalPutsAttempted"], 0)
        self.assertEqual(len(self.calls), 324)
        self.assertTrue(retry["requiresR2Readback"])
        self.assertFalse(retry["readyForApp"])

    def test_wrong_binding_forbidden_or_same_size_wrong_existing_body_never_writes(self):
        self.bound = False
        with self.assertRaisesRegex(ValueError, "not active"):
            self.execute()
        self.assertEqual(self.calls, [])
        self.bound = True
        self.get_error = 403
        with self.assertRaisesRegex(ValueError, "403"):
            self.execute()
        self.get_error = None
        for candidate, expected in [((b"x" * len(DATA), "application/json", "STANDARD"), "digest differs"),
                                    ((DATA, "application/json", "STANDARD_IA"), "R2 Standard class")]:
            self.store["cues.json"] = candidate
            with self.assertRaisesRegex(ValueError, expected):
                self.execute()
        self.assertFalse(any(op == "put_object" for op, _ in self.calls))

    def test_previous_revision_under_same_prefix_stops_before_s3(self):
        self.extra_list = [{"key": "narration/de-DE/v1/obsolete", "storage_class": "Standard", "size": len(DATA)}]
        with self.assertRaisesRegex(ValueError, "unexpected or duplicate objects"):
            self.execute()
        self.assertEqual(self.calls, [])

    def test_racing_put_reads_back_and_refuses_different_bytes(self):
        self.race = ("audio.m4a", DATA, "audio/mp4", "STANDARD")
        receipt = self.execute()
        self.assertEqual(receipt["objects"][0]["action"], "verified-concurrent-create")
        self.store.clear()
        self.calls.clear()
        self.race = ("audio.m4a", b"x" * len(DATA), "audio/mp4", "STANDARD")
        with self.assertRaisesRegex(ValueError, "no overwrite"):
            self.execute()
        self.assertEqual([key for op, key in self.calls if op == "put_object"], ["audio.m4a"])

    def test_changed_local_source_is_not_transmitted(self):
        (self.root / "audio.m4a").write_bytes(b"x" * len(DATA))
        with self.assertRaisesRegex(ValueError, "local object bytes changed"):
            self.execute()
        self.assertFalse(any(op == "put_object" for op, _ in self.calls))

    def test_dry_run_only_accepts_a_complete_bound_plan_and_target(self):
        plan = readback_tests.R2ReadbackTests().book()
        approval = self.root / "approval.json"
        approval.write_text('{"sourceEditionSHA256":"' + ("a" * 64) + '","runtimeSHA256":"' + ("b" * 64) + '"}')
        plan["approvalSHA256"] = sha256(approval.read_bytes()).hexdigest()
        request = {"approval": {"path": str(approval)}}
        with patch("narration_r2_upload.build_plan", return_value=plan):
            _, _, target, intent = delivery_intent(request, self.root, ACCOUNT, BUCKET, "default")
        self.assertEqual(intent["objects"], 324)
        self.assertFalse(intent["networkWritesPerformed"])
        require_confirmation(intent, identity(plan), identity(target))
        with self.assertRaisesRegex(ValueError, "exact plan and target"):
            require_confirmation(intent, identity(plan), "0" * 64)
        invalid = deepcopy(plan)
        invalid["objects"].pop()
        with patch("narration_r2_upload.build_plan", return_value=invalid), self.assertRaisesRegex(ValueError, "Incomplete"):
            delivery_intent(request, self.root, ACCOUNT, BUCKET, "default")

    @unittest.skipUnless(importlib.util.find_spec("boto3"), "Optional release SDK not installed")
    def test_actual_sdk_emits_signed_conditional_standard_put_without_network(self):
        from botocore.awsrequest import AWSResponse
        from botocore.httpsession import URLLib3Session

        class Raw(BytesIO):
            def stream(self, *_args, **_kwargs):
                return iter([self.read()])

        def intercept(_session, request):
            self.assertEqual(request.method, "PUT")
            self.assertEqual(request.url, f"https://{ACCOUNT}.r2.cloudflarestorage.com/{BUCKET}/fixture.m4a")
            self.assertEqual(request.headers["If-None-Match"], b"*")
            self.assertEqual(request.headers["x-amz-storage-class"], b"STANDARD")
            self.assertIn(b"if-none-match", request.headers["Authorization"])
            self.assertIn(b"x-amz-storage-class", request.headers["Authorization"])
            self.assertEqual(request.headers["X-Amz-Content-SHA256"], sha256(DATA).hexdigest().encode())
            self.assertEqual(request.body.read() if hasattr(request.body, "read") else request.body, DATA)
            return AWSResponse(request.url, 200, {"etag": '"fixture-etag"'}, Raw(b""))

        with patch.dict("os.environ", {"CHANGDAO_R2_ACCESS_KEY_ID": "fake" * 8,
                                      "CHANGDAO_R2_SECRET_ACCESS_KEY": "fake" * 16}), \
                patch.object(URLLib3Session, "send", intercept):
            client = s3_adapter(self.target)
            with self.assertRaisesRegex(ValueError, "conditional"):
                client("put_object", Bucket=BUCKET, Key="fixture.m4a", Body=DATA)
            result = client("put_object", Bucket=BUCKET, Key="fixture.m4a", Body=DATA,
                            IfNoneMatch="*", StorageClass="STANDARD", ContentType="audio/mp4")
            self.assertEqual(result["ResponseMetadata"]["HTTPStatusCode"], 200)
