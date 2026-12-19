import unittest

from syhttp.cookies import CookieJar
from syhttp.url import URL


class CookieJarTests(unittest.TestCase):
    def test_host_only_cookie_is_not_sent_to_subdomains(self):
        jar = CookieJar()
        jar.update(URL("https://example.com/"), {"set-cookie": "session=abc"})

        self.assertEqual(jar.get(URL("https://example.com/")), {"session": "abc"})
        self.assertEqual(jar.get(URL("https://sub.example.com/")), {})

    def test_domain_cookie_matches_subdomains_but_rejects_unrelated_domain(self):
        jar = CookieJar()
        url = URL("https://www.example.com/")
        jar.update(url, {"set-cookie": ["shared=yes; Domain=.example.com", "leak=no; Domain=attacker.test"]})

        self.assertEqual(jar.get(URL("https://api.example.com/")), {"shared": "yes"})
        self.assertEqual(jar.get(URL("https://attacker.test/")), {})

    def test_path_and_secure_attributes_are_enforced(self):
        jar = CookieJar()
        jar.update(
            URL("https://example.com/account/login"),
            {"set-cookie": "private=1; Path=/account; Secure"},
        )

        self.assertEqual(jar.get(URL("https://example.com/account/profile")), {"private": "1"})
        self.assertEqual(jar.get(URL("https://example.com/account?tab=profile")), {"private": "1"})
        self.assertEqual(jar.get(URL("https://example.com/accounting")), {})
        self.assertEqual(jar.get(URL("http://example.com/account/profile")), {})
