from copy import deepcopy
from io import BytesIO
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from narration_r2_storage_readback import get_cloudflare, verify_storage
from production_preflight import identity
import test_narration_r2_readback as readback_fixture


class R2StorageReadbackTests(unittest.TestCase):
    def fixtures(self):
        plan = readback_fixture.R2ReadbackTests().book()
        origin = plan["catalogCandidate"]["manifest"]["baseURL"]
        etag = "a" * 32
        transport = {"schemaVersion": 1, "kind": "narration-custom-domain-readback", "transportVerified": True,
                     "planSHA256": identity(plan), "origin": origin, "networkWritesPerformed": False,
                     "objects": [{**{k: row[k] for k in ("objectKey", "bytes", "sha256")}, "etag": f'"{etag}"',
                                  "rangesVerified": 1, "resumeSuffixVerified": True} for row in plan["objects"]]}
        records = [{"key": row["objectKey"], "size": row["bytes"], "storage_class": "Standard", "etag": etag,
                    "http_metadata": {"contentType": row["contentType"]}} for row in plan["objects"]]
        domain = {"domain": "assets.example.org", "enabled": True, "status": {"ownership": "active", "ssl": "active"}}
        return plan, transport, records, domain

    def run_readback(self, plan, transport, records, domain, mutate=None):
        calls = []

        def get(path, query):
            calls.append((path, query))
            if "/domains/custom/" in path:
                return {"success": True, "errors": [], "result": domain}
            index = len(calls) - 2
            data = records[index*100:(index+1)*100]
            more = (index+1)*100 < len(records)
            page = {"success": True, "errors": [], "result": data,
                    "result_info": {"is_truncated": more, "cursor": f"cursor{index}" if more else ""}}
            return mutate(index, page) if mutate else page

        result = verify_storage(plan, transport, "0" * 32, "approved-bucket", get)
        return result, calls

    def test_all_pages_and_bound_domain_verified_but_not_published(self):
        result, calls = self.run_readback(*self.fixtures())
        self.assertEqual(result["objectsVerified"], 324)
        self.assertTrue(result["storageClassVerified"])
        self.assertFalse(result["readyForApp"])
        self.assertFalse(result["networkWritesPerformed"])
        self.assertEqual(len(calls), 5)
        self.assertTrue(calls[0][0].endswith("/approved-bucket/domains/custom/assets.example.org"))
        self.assertEqual([query.get("cursor") for _, query in calls[1:]], [None, "cursor0", "cursor1", "cursor2"])
        self.assertTrue(all(q["prefix"] == "narration/de-DE/v1/" for _, q in calls[1:]))

    def test_wrong_class_missing_object_stale_etag_and_wrong_domain(self):
        plan, transport, records, domain = self.fixtures()
        for label, rows, binding in (
            ("class", [{**records[0], "storage_class": "InfrequentAccess"}, *records[1:]], domain),
            ("implicit class", [{k: v for k, v in records[0].items() if k != "storage_class"}, *records[1:]], domain),
            ("etag", [{**records[0], "etag": "b" * 32}, *records[1:]], domain),
            ("missing", records[:-1], domain),
            ("duplicate", [records[0], *records[:-1]], domain),
            ("binding", records, {**domain, "enabled": False}),
        ):
            with self.subTest(label=label), self.assertRaises(ValueError):
                self.run_readback(plan, transport, rows, binding)

    def test_stale_report_and_incomplete_pagination_fail_closed(self):
        plan, transport, records, domain = self.fixtures()
        wrong = deepcopy(transport)
        wrong["planSHA256"] = "b" * 64
        with self.assertRaises(ValueError):
            verify_storage(plan, wrong, "0" * 32, "approved-bucket", lambda *_: self.fail("unexpected API read"))
        for result_info in ({}, {"is_truncated": True}, {"is_truncated": False, "cursor": "cursor0"},
                            {"is_truncated": True, "cursor": "repeats"}):
            with self.subTest(result_info=result_info), self.assertRaises(ValueError):
                self.run_readback(plan, transport, records, domain,
                                  lambda i, page: {**page, "result_info": result_info})

    def test_transport_sends_bearer_only_to_fixed_cloudflare_read_endpoint(self):
        seen = []

        def send(request):
            seen.append(request)
            response = BytesIO(b'{"success":true,"errors":[],"result":[]}')
            response.status = 200
            response.geturl = lambda: request.full_url
            return response

        with patch("narration_r2_storage_readback.http_transport", return_value=send):
            get = get_cloudflare("synthetic-fixture-token-12345", "eu")
        path = f'/accounts/{"0" * 32}/r2/buckets/approved-bucket/objects'
        with self.assertRaises(ValueError):
            get("https://untrusted.example/" + path, {})
        self.assertEqual(seen, [])
        get(path, {"cursor": "opaque+/=", "prefix": "narration/de-DE/v1/"})
        req, = seen
        self.assertEqual(req.get_method(), "GET")
        self.assertEqual(urlsplit(req.full_url).netloc, "api.cloudflare.com")
        self.assertEqual(req.get_header("Cf-r2-jurisdiction"), "eu")
        self.assertEqual(parse_qs(urlsplit(req.full_url).query)["cursor"], ["opaque+/="])
        self.assertNotIn("synthetic-fixture-token", req.full_url)
