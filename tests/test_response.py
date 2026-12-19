import gzip
import unittest
import zlib

from syhttp.exceptions import HTTPError, RemoteProtocolError
from syhttp.response import Response


class ResponseParsingTests(unittest.TestCase):
    def test_decodes_chunked_body(self):
        raw = (
            b"HTTP/1.1 200 OK\r\n"
            b"Transfer-Encoding: chunked\r\n"
            b"\r\n"
            b"5\r\nhello\r\n"
            b"6\r\n world\r\n"
            b"0\r\n\r\n"
        )

        response = Response(raw)
        self.assertEqual(response.content, b"hello world")

    def test_decodes_gzip_content(self):
        payload = gzip.compress(b'{"ok":true}')
        raw = (
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Encoding: gzip\r\n"
            b"\r\n"
            + payload
        )

        response = Response(raw)
        self.assertEqual(response.content, b'{"ok":true}')
        self.assertEqual(response.json(), {"ok": True})

    def test_decodes_deflate_content(self):
        payload = zlib.compress(b"deflate-data")
        raw = (
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Encoding: deflate\r\n"
            b"\r\n"
            + payload
        )

        response = Response(raw)
        self.assertEqual(response.content, b"deflate-data")

    def test_decodes_chunked_body_with_trailers(self):
        response = Response(
            b"HTTP/1.1 200 OK\r\n"
            b"Transfer-Encoding: chunked\r\n\r\n"
            b"4;name=value\r\ndata\r\n"
            b"0\r\nX-Checksum: yes\r\n\r\n"
        )

        self.assertEqual(response.content, b"data")

    def test_rejects_incomplete_chunk_trailers(self):
        response = Response.__new__(Response)
        with self.assertRaises(RemoteProtocolError):
            response.decode_chunked(
                b"0\r\nX-Checksum: yes\r\n",
                {"transfer-encoding": "chunked"},
            )

    def test_response_helpers_and_repeated_headers(self):
        response = Response(
            b"HTTP/1.1 404 Missing\r\n"
            b"X-Value: first\r\n"
            b"X-Value: second\r\n"
            b"Content-Type: text/plain; charset=iso-8859-1\r\n\r\ncaf\xe9"
        )

        self.assertEqual(response.header("X-Value"), "second")
        self.assertEqual(response.text, "café")
        self.assertFalse(response.ok)
        with self.assertRaises(HTTPError) as raised:
            response.raise_for_status()
        self.assertEqual(raised.exception.response, response)

    def test_rejects_malformed_headers_and_invalid_compressed_body(self):
        with self.assertRaises(RemoteProtocolError):
            Response(b"HTTP/1.1 200 OK\r\nInvalid Header\r\n\r\n")
        with self.assertRaises(RemoteProtocolError):
            Response(
                b"HTTP/1.1 200 OK\r\n"
                b"Content-Encoding: gzip\r\n\r\n"
                b"not-gzip"
            )


if __name__ == "__main__":
    unittest.main()
