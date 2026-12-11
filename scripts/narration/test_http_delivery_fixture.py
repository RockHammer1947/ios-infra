import http.client
import json
import unittest

from http_delivery_fixture import AUDIO, CHUNK_BYTES, fixture_server


class HTTPDeliveryFixtureTests(unittest.TestCase):
    @staticmethod
    def request(server, mode, start=0, resource="audio.m4a", identity="unit"):
        connection = http.client.HTTPConnection(*server.server_address, timeout=2)
        connection.request("GET", f"/wire/{mode}/{identity}/{resource}", headers={
            "Range": f"bytes={start}-{start + CHUNK_BYTES - 1}", "Accept": "application/octet-stream"})
        return connection, connection.getresponse()

    def test_range_bytes_and_wire_log_are_real(self):
        with fixture_server() as server:
            connection, response = self.request(server, "normal")
            self.assertEqual(response.status, 206)
            self.assertEqual(response.getheader("Content-Range"), "bytes 0-65535/131072")
            self.assertEqual(response.read(), AUDIO[:CHUNK_BYTES])
            connection.close()
            connection = http.client.HTTPConnection(*server.server_address, timeout=2)
            connection.request("GET", "/requests/unit")
            rows = json.loads(connection.getresponse().read())
            self.assertEqual(rows[0]["range"], "bytes=0-65535")
            self.assertEqual(rows[0]["accept"], "application/octet-stream")
            connection.close()

    def test_ignored_range_really_returns_the_whole_object(self):
        with fixture_server() as server:
            connection, response = self.request(server, "full", start=CHUNK_BYTES)
            self.assertEqual(response.status, 200)
            self.assertEqual(response.read(), AUDIO)
            connection.close()

    def test_malformed_content_range_is_not_a_corrupt_body_substitute(self):
        with fixture_server() as server:
            connection, response = self.request(server, "bad-range")
            self.assertEqual(response.getheader("Content-Range"), "bytes 1-65536/131072")
            self.assertEqual(response.read(), AUDIO[:CHUNK_BYTES])
            connection.close()

    def test_connection_drop_sends_a_genuinely_short_body_then_can_be_released(self):
        with fixture_server() as server:
            connection, response = self.request(server, "disconnect", start=CHUNK_BYTES)
            with self.assertRaises(http.client.IncompleteRead) as caught:
                response.read()
            self.assertGreater(len(caught.exception.partial), 0)
            self.assertLess(len(caught.exception.partial), CHUNK_BYTES)
            connection.close()
            connection = http.client.HTTPConnection(*server.server_address, timeout=2)
            connection.request("POST", "/allow/unit")
            self.assertEqual(connection.getresponse().status, 204)
            connection.close()
            connection, response = self.request(server, "disconnect", start=CHUNK_BYTES)
            self.assertEqual(response.read(), AUDIO[CHUNK_BYTES:])
            connection.close()

    def test_native_suffix_resume_after_drop_has_deterministic_retry_barrier(self):
        # iOS's background URLSession may retry the unfinished response itself,
        # before emitting a failure to our delegate. The fault fixture must not
        # keep feeding it another 1024 bytes on every such retry indefinitely.
        with fixture_server() as server:
            connection, response = self.request(server, "disconnect", start=CHUNK_BYTES)
            with self.assertRaises(http.client.IncompleteRead) as caught:
                response.read()
            offset = CHUNK_BYTES + len(caught.exception.partial)
            connection.close()
            self.assertGreater(offset, CHUNK_BYTES)
            self.assertLess(offset, len(AUDIO))

            def suffix_request():
                connection = http.client.HTTPConnection(*server.server_address, timeout=2)
                connection.request("GET", "/wire/disconnect/unit/audio.m4a", headers={
                    "Range": f"bytes={offset}-{len(AUDIO) - 1}",
                    "Accept": "application/octet-stream",
                })
                return connection, connection.getresponse()

            connection, response = suffix_request()
            self.assertEqual(response.status, 503)
            self.assertEqual(response.getheader("Retry-After"), "1")
            self.assertEqual(response.read(), b"")
            connection.close()

            connection = http.client.HTTPConnection(*server.server_address, timeout=2)
            connection.request("POST", "/allow/unit")
            self.assertEqual(connection.getresponse().status, 204)
            connection.close()
            connection, response = suffix_request()
            self.assertEqual(response.status, 206)
            self.assertEqual(response.read(), AUDIO[offset:])
            connection.close()

    def test_etag_switch_is_stable_after_the_first_audio_response(self):
        with fixture_server() as server:
            for start, expected in [(0, '"v1"'), (CHUNK_BYTES, '"v2"'), (0, '"v2"')]:
                connection, response = self.request(server, "etag-switch", start=start)
                self.assertEqual(response.getheader("ETag"), expected)
                response.read(); connection.close()

    def test_transient_and_terminal_statuses_are_distinct(self):
        with fixture_server() as server:
            connection, response = self.request(server, "once-503")
            self.assertEqual(response.status, 503)
            self.assertEqual(response.getheader("Retry-After"), "1")
            response.read(); connection.close()
            connection, response = self.request(server, "once-503")
            self.assertEqual(response.status, 206)
            response.read(); connection.close()
            connection, response = self.request(server, "missing", identity="missing")
            self.assertEqual(response.status, 404)
            response.read(); connection.close()

    def test_corruption_preserves_the_response_size_and_range(self):
        with fixture_server() as server:
            connection, response = self.request(server, "corrupt")
            body = response.read()
            self.assertEqual(response.status, 206)
            self.assertEqual(len(body), CHUNK_BYTES)
            self.assertNotEqual(body, AUDIO[:CHUNK_BYTES])
            connection.close()


if __name__ == "__main__":
    unittest.main()
