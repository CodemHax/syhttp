import unittest

from syhttp.request import Request


class RequestTests(unittest.TestCase):
    def test_encodes_repeated_query_parameters(self):
        request = Request("GET", "https://example.com/search", params={"tag": ["a", "b"]})

        raw = request.to_bytes("example.com", "/search")

        self.assertTrue(raw.startswith(b"GET /search?tag=a&tag=b HTTP/1.1\r\n"))

    def test_builds_json_and_form_bodies(self):
        json_request = Request("POST", "http://example.com", json={"ok": True})
        json_raw = json_request.to_bytes("example.com", "/")
        self.assertIn(b"Content-Type: application/json\r\n", json_raw)
        self.assertTrue(json_raw.endswith(b'{"ok": true}'))

        form_request = Request("POST", "http://example.com", data={"name": "Ada Lovelace"})
        form_raw = form_request.to_bytes("example.com", "/")
        self.assertIn(b"Content-Type: application/x-www-form-urlencoded\r\n", form_raw)
        self.assertTrue(form_raw.endswith(b"name=Ada+Lovelace"))

    def test_does_not_mutate_caller_headers(self):
        headers = {"X-Test": "value"}
        request = Request("GET", "http://example.com", headers=headers)
        request.to_bytes("example.com", "/")

        self.assertEqual(headers, {"X-Test": "value"})
