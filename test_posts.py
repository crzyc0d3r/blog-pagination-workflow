"""The original five HTTP checks and sixteen more cases from review."""

import json
import threading
import unittest
from http.client import HTTPConnection

from server import make_server


class BlogCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server()
        cls.addClassCleanup(cls.server.server_close)
        worker = threading.Thread(target=cls.server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(cls.server.shutdown)

    def request(self, url, expected=200):
        client = HTTPConnection(*self.server.server_address, timeout=3)
        try:
            client.request("GET", url)
            response = client.getresponse()
            self.assertEqual(response.status, expected, url)
            self.assertEqual(response.getheader("Content-Type"), "application/json")
            body = response.read()
            self.assertEqual(len(body), int(response.getheader("Content-Length")))
            return json.loads(body)
        finally:
            client.close()

    def ids(self, url):
        return [post["id"] for post in self.request(url)["items"]]

    def invalid(self, query):
        self.assertEqual(set(self.request("/posts?" + query, 400)), {"error"})


class Builder(BlogCase):
    def test_default_page(self):
        self.assertEqual(self.ids("/posts"), list(range(1, 11)))

    def test_second_page(self):
        self.assertEqual(self.ids("/posts?page=2"), list(range(11, 21)))

    def test_short_last_page(self):
        self.assertEqual(self.ids("/posts?page=3"), [21, 22, 23])

    def test_past_end(self):
        self.assertEqual(self.ids("/posts?page=4"), [])

    def test_page_zero(self):
        self.invalid("page=0")


class Reviewer(BlogCase):
    def test_follow_links_exactly_once(self):
        result = []
        page = 1
        for expected in range(1, 4):
            self.assertEqual(page, expected)
            data = self.request(f"/posts?page={page}")
            self.assertEqual((data["page"], data["page_size"], data["total"]), (page, 10, 23))
            result.extend(post["id"] for post in data["items"])
            page = data["next_page"]
        self.assertIsNone(page)
        self.assertEqual(result, list(range(1, 24)))

    def test_explicit_first(self):
        self.assertEqual(self.request("/posts?page=1"), self.request("/posts"))

    def test_encoded_page(self):
        self.assertEqual(self.request("/posts?page=%32"), self.request("/posts?page=2"))

    def test_maximum(self):
        data = self.request("/posts?page=999999999")
        self.assertEqual((data["items"], data["next_page"]), ([], None))

    def test_overflow(self):
        self.invalid("page=" + "9" * 5000)

    def test_negative(self):
        self.invalid("page=-1")

    def test_fraction(self):
        self.invalid("page=1.5")

    def test_blank(self):
        self.invalid("page=")

    def test_missing_equals(self):
        self.invalid("page")

    def test_space(self):
        self.invalid("page=%202")

    def test_leading_zero(self):
        self.invalid("page=01")

    def test_duplicate(self):
        self.invalid("page=1&page=2")

    def test_unknown_field(self):
        self.invalid("limit=100")

    def test_non_ascii_digit(self):
        self.invalid("page=%D9%A1")

    def test_malformed_utf8(self):
        self.invalid("page=%FF")

    def test_unknown_route(self):
        self.assertIn("error", self.request("/post", 404))
