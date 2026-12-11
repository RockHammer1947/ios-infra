#!/usr/bin/env python3
"""Loopback-only HTTP fault fixture for the actual Swift download delegate.

Payloads are deterministic binary test data, not publishable narration. The
Swift test adapter alone rewrites logical HTTPS URLs to this local HTTP server.
This does not test iOS background survival, TLS trust, real radios or R2.
"""
import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import threading
from urllib.parse import urlsplit


CHUNK_BYTES = 65_536
AUDIO = bytes((index * 31 + 17) % 251 for index in range(CHUNK_BYTES * 2))
MODES = {"normal", "disconnect", "full", "bad-range", "etag-switch", "corrupt", "once-503", "missing"}


class FixtureHTTPServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), FixtureHandler)
        self.state_lock = threading.Lock()
        self.wire_requests = {}
        self.audio_counts = {}
        self.allowed = set()


class FixtureHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def send_body(self, status, body=b"", headers=None, short=False):
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", "application/octet-stream")
        if short:
            self.send_header("Connection", "close")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        try:
            self.wfile.write(body[:1024] if short else body)
            self.wfile.flush()
            if short:
                self.close_connection = True
                self.connection.shutdown(socket.SHUT_RDWR)
                self.connection.close()
        except (BrokenPipeError, ConnectionResetError, OSError):
            self.close_connection = True

    def do_POST(self):
        match = re.fullmatch(r"/allow/([A-Za-z0-9-]{1,64})", urlsplit(self.path).path)
        if not match:
            self.send_body(404)
            return
        with self.server.state_lock:
            self.server.allowed.add(match[1])
        self.send_body(204)

    def do_GET(self):
        path = urlsplit(self.path).path
        logs = re.fullmatch(r"/requests/([A-Za-z0-9-]{1,64})", path)
        if logs:
            with self.server.state_lock:
                body = json.dumps(self.server.wire_requests.get(logs[1], [])).encode()
            self.send_body(200, body)
            return
        match = re.fullmatch(r"/wire/([a-z0-9-]+)/([A-Za-z0-9-]{1,64})/(audio\.m4a|cues\.json)", path)
        if not match or match[1] not in MODES:
            self.send_body(404)
            return
        mode, identity, resource = match.groups()
        source = AUDIO if resource == "audio.m4a" else b"{}"
        requested = self.headers.get("Range")
        range_match = re.fullmatch(r"bytes=(\d+)-(\d+)", requested or "")
        if not range_match:
            self.send_body(400)
            return
        start, end = map(int, range_match.groups())
        if not 0 <= start <= end < len(source):
            self.send_body(416, headers={"Content-Range": f"bytes */{len(source)}"})
            return
        with self.server.state_lock:
            if resource == "audio.m4a":
                self.server.audio_counts[identity] = self.server.audio_counts.get(identity, 0) + 1
            count = self.server.audio_counts.get(identity, 0)
            allowed = identity in self.server.allowed
        status, body = 206, source[start:end + 1]
        headers = {"Content-Range": f"bytes {start}-{end}/{len(source)}", "ETag": '"v1"'}
        short = False
        if resource == "audio.m4a":
            if mode == "missing":
                status, body, headers = 404, b"missing object", {}
            elif mode == "once-503" and count == 1:
                status, body, headers = 503, b"", {"Retry-After": "1"}
            elif mode == "full":
                status, body, headers = 200, source, {"ETag": '"v1"'}
            elif mode == "bad-range":
                headers["Content-Range"] = f"bytes {start + 1}-{end + 1}/{len(source)}"
            elif mode == "etag-switch":
                headers["ETag"] = '"v1"' if count == 1 else '"v2"'
            elif mode == "corrupt":
                body = bytes([body[0] ^ 0xFF]) + body[1:]
            elif mode == "disconnect" and start > 0 and not allowed:
                if start > CHUNK_BYTES:
                    # iOS may resume a truncated response inside URLSession,
                    # without notifying the app of the initial connection loss.
                    # End that suffix retry with a bounded server failure so
                    # the test can recreate its coordinator deterministically.
                    status, body, headers = 503, b"", {"Retry-After": "1"}
                else:
                    short = True
        record = {"resource": resource, "range": requested, "accept": self.headers.get("Accept"),
                  "acceptEncoding": self.headers.get("Accept-Encoding"),
                  "status": status, "mode": mode, "method": "GET",
                  "declaredBodyBytes": len(body), "connectionDeliberatelyDropped": short}
        with self.server.state_lock:
            self.server.wire_requests.setdefault(identity, []).append(record)
        self.send_body(status, body, headers, short=short)


@contextmanager
def fixture_server(log_path=None):
    server = FixtureHTTPServer()
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
        if log_path is not None:
            with Path(log_path).open("x") as output:
                json.dump({"schemaVersion": 1, "host": "127.0.0.1",
                           "requestsByCase": server.wire_requests}, output, indent=2)
                output.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--swift-package", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--filter")
    parser.add_argument("--media-fixture", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    with fixture_server(args.output / "wire-requests.json") as server:
        env = dict(os.environ, CHANGDAO_HTTP_FIXTURE_URL=f"http://127.0.0.1:{server.server_address[1]}")
        if args.media_fixture:
            env["CHANGDAO_NARRATION_FIXTURE"] = str(args.media_fixture.resolve(strict=True))
        command = ["swift", "test", "--package-path", str(args.swift_package.resolve())]
        if args.filter:
            command += ["--filter", args.filter]
        print(json.dumps({"fixtureListening": "127.0.0.1", "port": server.server_address[1],
                          "iOSBackgroundSessionTested": False, "neuralInference": False}), flush=True)
        with (args.output / "swift-tests.log").open("xb") as output:
            result = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT, env=env)
    text = (args.output / "swift-tests.log").read_text()
    report = {"schemaVersion": 1, "exitCode": result.returncode,
              "namedTestsPassed": len(re.findall(r'^✔ Test "', text, re.M)),
              "explicitSkips": len(re.findall(r'^➜ Test "', text, re.M)),
              "loopbackOnly": True, "iOSBackgroundSessionTested": False,
              "physicalNetworkRadioSwitchTested": False, "R2Accessed": False,
              "syntheticWirePayloadNotNarration": True,
              "productionHTTPSRestrictionRelaxed": False,
              "mediaFixtureEnabled": args.media_fixture is not None}
    with (args.output / "summary.json").open("x") as output:
        json.dump(report, output, indent=2); output.write("\n")
    print(json.dumps(report), flush=True)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
