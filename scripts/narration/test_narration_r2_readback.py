from contextlib import contextmanager
from email.message import Message
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from urllib.request import Request

from narration_r2_readback import http_transport, verify_edition, verify_object
from package_reading import file_contract

DATA = b"first half then last half " * 100


@contextmanager
def fixture(fault=None):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_HEAD(self):
            self.respond()

        def do_GET(self):
            self.respond()

        def respond(self):
            requests.append((self.command, self.path, self.headers.get("Range"),
                             self.headers.get("Accept"), self.headers.get("Accept-Encoding")))
            if fault == "redirect" and self.path != "/unexpected":
                self.send_response(302)
                self.send_header("Location", "/unexpected")
                self.end_headers()
                return
            headers = {"ETag": '"strong-v1"', "Content-Type": "audio/mp4"}
            body, code = DATA, 200
            if self.command == "GET":
                start, end = map(int, self.headers["Range"].removeprefix("bytes=").split("-"))
                if fault != "full":
                    body, code = DATA[start:end+1], 206
                    headers["Content-Range"] = f"bytes {start}-{end}/{len(DATA) + (fault == 'range')}"
                if fault == "digest":
                    body = b"X" + body[1:]
                if fault == "suffix-digest" and start > 0:
                    body = b"X" + body[1:]
                if fault == "etag":
                    headers["ETag"] = '"different"'
                if fault == "encoding":
                    headers["Content-Encoding"] = "gzip"
            self.send_response(code)
            self.send_header("Content-Length", str(len(body)))
            if fault == "duplicate-length":
                self.send_header("Content-Length", str(len(body)))
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            if self.command == "GET":
                self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/object", requests
        finally:
            server.shutdown()
            thread.join(timeout=3)


class R2ReadbackTests(unittest.TestCase):
    def book(self):
        rows, assets = [], []
        digest = sha256(DATA).hexdigest()
        for chapter in range(1, 82):
            for mode in ("original", "interpretation"):
                asset = {"chapter": chapter, "mode": mode}
                for role, name, mime in (("audio", "audio.m4a", "audio/mp4"),
                                         ("timeline", "cues.json", "application/json")):
                    path = f"narration/de-DE/v1/ch{chapter:02d}-{mode}/{digest}/{name}"
                    asset[role] = {"path": path, "bytes": len(DATA), "sha256": digest,
                                   "chunks": [{"offset": 0, "size": len(DATA), "sha256": digest}]}
                    rows.append({"objectKey": path, "bytes": len(DATA), "sha256": digest,
                                 "storageClass": "Standard", "source": f"/nas/package/{name}", "contentType": mime})
                assets.append(asset)
        return {"kind": "narration-r2-offline-plan", "readyForApp": False, "objects": rows,
                "catalogCandidate": {"publicationStatus": "pending-r2-readback", "manifest": {
                    "baseURL": "https://assets.example.org", "locale": "de-DE", "contentVersion": "v1",
                    "assets": assets}}}

    def test_edition_proves_transport_only_and_rejects_an_incomplete_plan_before_reads(self):
        plan = self.book()
        requests = []

        def send(request):
            requests.append(request)
            requested_range = request.get_header("Range")
            headers, status, body = {}, 200, DATA
            if requested_range:
                start, end = map(int, requested_range.removeprefix("bytes=").split("-"))
                status, body = 206, DATA[start:end+1]
                headers["Content-Range"] = f"bytes {start}-{end}/{len(DATA)}"
            response = BytesIO(body if requested_range else b"")
            response.status = status
            response.geturl = lambda: request.full_url
            response.headers = Message()
            for key, value in {**headers, "ETag": '"v1"', "Content-Length": str(len(body)),
                               "Content-Type": "audio/mp4" if request.full_url.endswith(".m4a") else "application/json"}.items():
                response.headers[key] = value
            return response

        result = verify_edition(plan, send)
        self.assertEqual(len(result["objects"]), 324)
        self.assertEqual(len(requests), 972)
        self.assertTrue(result["transportVerified"])
        for gate in ("readyForApp", "storageClassVerified", "networkWritesPerformed"):
            self.assertIs(result[gate], False)
        for damaged in (plan["objects"][:-1], [*plan["objects"][:-1], {**plan["objects"][-1], "storageClass": "InfrequentAccess"}]):
            with self.assertRaises(ValueError):
                verify_edition({**plan, "objects": damaged}, lambda _: self.fail("invalid plan must not send"))

    def check(self, url, contract):
        transport = http_transport()

        def loopback(request):
            # Only the test swaps the HTTPS delivery URL for loopback HTTP.
            self.assertEqual(request.full_url, "https://assets.example.org/object")
            response = transport(Request(url, method=request.get_method(), headers=dict(request.header_items())))
            response.url = request.full_url
            return response

        return verify_object("https://assets.example.org/object", contract, "audio/mp4", loopback)

    def test_full_digest_from_every_chunk_and_resume_suffix(self):
        with TemporaryDirectory() as d, fixture() as (url, requests):
            file = Path(d) / "audio.m4a"
            file.write_bytes(DATA)
            contract = file_contract(file, "object")
            split = len(DATA) // 3
            contract["chunks"] = [
                {"offset": 0, "size": split, "sha256": sha256(DATA[:split]).hexdigest()},
                {"offset": split, "size": len(DATA)-split, "sha256": sha256(DATA[split:]).hexdigest()},
            ]
            result = self.check(url, contract)
            self.assertEqual(result["sha256"], sha256(DATA).hexdigest())
            self.assertEqual(result["rangesVerified"], 2)
            self.assertTrue(result["resumeSuffixVerified"])
            self.assertEqual(len(requests), 4)
            self.assertEqual(requests[0][:3], ("HEAD", "/object", None))
            self.assertEqual([request[3:] for request in requests],
                             [("application/octet-stream", "identity")] * 4)

    def test_rejects_wrong_http_responses_and_does_not_follow_redirects(self):
        with TemporaryDirectory() as d:
            file = Path(d) / "audio.m4a"
            file.write_bytes(DATA)
            for fault in ("redirect", "full", "range", "digest", "suffix-digest",
                          "etag", "encoding", "duplicate-length"):
                with self.subTest(fault=fault), fixture(fault) as (url, requests):
                    with self.assertRaises(ValueError):
                        self.check(url, file_contract(file, "object"))
                    self.assertNotIn("/unexpected", [request[1] for request in requests])
