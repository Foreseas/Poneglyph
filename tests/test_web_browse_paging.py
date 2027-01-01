"""Start-page browse paging: a default page size, true totals and filter-keeping pager links."""

from __future__ import annotations

import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from index_helpers import IndexTestCase  # noqa: E402
from poneglyph import web  # noqa: E402
from poneglyph.web import make_server, serve_in_thread  # noqa: E402

GUIDE_COUNT = 1105


class BrowsePagingTests(IndexTestCase):
    def setUp(self):
        super().setUp()
        for i in range(GUIDE_COUNT):
            self.write(self.guides / f"page-guide-{i:04d}.md", f"# Page guide {i:04d}\n\nFiller text for paging.\n")
        self.server = make_server("127.0.0.1", 0)
        serve_in_thread(self.server)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        _, self.total = self.page_counts(self.get("/?limit=1"))

    def get(self, path: str) -> str:
        with urllib.request.urlopen(self.base + path, timeout=20) as response:
            self.assertEqual(response.status, 200)
            return response.read().decode("utf-8")

    @staticmethod
    def page_counts(body: str) -> tuple[int, int]:
        match = re.search(r"Showing (\d+)–(\d+) of (\d+) entries", body)
        assert match, body[:500]
        return int(match.group(2)) - int(match.group(1)) + 1, int(match.group(3))

    def test_default_page_is_bounded_with_true_total(self):
        self.assertGreater(self.total, 1000)
        body = self.get("/")
        shown, total = self.page_counts(body)
        self.assertEqual((shown, total), (web.BROWSE_PAGE_SIZE, self.total))
        self.assertIn(f"rel=next href='/?offset={web.BROWSE_PAGE_SIZE}'", body)
        self.assertNotIn("rel=prev", body)

    def test_last_page_reaches_final_entry(self):
        last = (self.total - 1) // web.BROWSE_PAGE_SIZE * web.BROWSE_PAGE_SIZE
        body = self.get(f"/?offset={last}")
        self.assertIn(f"Showing {last + 1}–{self.total} of {self.total}", body)
        self.assertIn("rel=prev", body)
        self.assertNotIn("rel=next", body)

    def test_search_shows_the_true_total_and_further_pages(self):
        body = self.get("/?q=page+guide")
        total = int(re.search(r"<h3>(\d+) results for", body).group(1))
        self.assertGreaterEqual(total, GUIDE_COUNT)
        self.assertEqual(body.count("<div class=hit>"), web.SEARCH_PAGE_SIZE)
        self.assertIn(f"Showing 1–{web.SEARCH_PAGE_SIZE} of {total}", body)
        nxt = re.search(r"rel=next href='([^']+)'", body).group(1).replace("&amp;", "&")
        self.assertEqual(nxt, f"/?q=page+guide&offset={web.SEARCH_PAGE_SIZE}")
        following = self.get(nxt)
        self.assertIn(f"<h3>{total} results for", following)
        hits = re.compile(r"<div class=hit><a href='([^']+)'")
        self.assertFalse(set(hits.findall(body)) & set(hits.findall(following)))

    def test_pager_links_keep_filters_and_explicit_limit(self):
        body = self.get("/?category=handbook&sort=title&limit=7&offset=7")
        shown, total = self.page_counts(body)
        self.assertEqual(shown, 7)
        self.assertGreaterEqual(total, GUIDE_COUNT)
        nxt = re.search(r"rel=next href='([^']+)'", body).group(1)
        prev = re.search(r"rel=prev href='([^']+)'", body).group(1)
        for href in (nxt, prev):
            for part in ("category=handbook", "sort=title", "limit=7"):
                self.assertIn(part, href)
        self.assertIn("offset=14", nxt)
