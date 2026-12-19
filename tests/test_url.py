import unittest

from syhttp.url import URL


class URLTests(unittest.TestCase):
    def test_parses_default_ports_and_query(self):
        url = URL("HTTPS://example.com/search?q=syhttp#results")

        self.assertEqual(url.scheme, "https")
        self.assertEqual(url.host, "example.com")
        self.assertEqual(url.port, 443)
        self.assertEqual(url.path, "/search?q=syhttp")
        self.assertEqual(url.origin, "https://example.com")

    def test_formats_ipv6_host_and_non_default_port(self):
        url = URL("http://[::1]:8080/path")

        self.assertEqual(url.host, "::1")
        self.assertEqual(url.host_header, "[::1]:8080")
        self.assertEqual(url.origin, "http://[::1]:8080")

    def test_rejects_unsupported_or_malformed_urls(self):
        for value in ("ftp://example.com", "https:///path", "http://example.com:bad"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                URL(value)
