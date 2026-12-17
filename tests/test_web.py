"""The loopback web UI: pages, JSON API, escaping and the bind guard."""

from __future__ import annotations

import json
import sys
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from index_helpers import IndexTestCase  # noqa: E402
from poneglyph.web import make_server, serve_in_thread  # noqa: E402


class WebTests(IndexTestCase):
    def setUp(self):
        super().setUp()
        self.write(self.guides / "xss.md", "# <script>alert(1)</" "script>\n\nDanger <b>bold</b> & co.\n")
        self.server = make_server("127.0.0.1", 0)
        serve_in_thread(self.server)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def get(self, path: str) -> tuple[int, str, str]:
        try:
            with urllib.request.urlopen(self.base + path, timeout=10) as response:
                return response.status, response.headers["Content-Type"], response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            return error.code, error.headers["Content-Type"], error.read().decode("utf-8")

    def test_home_lists_categories_and_entries(self):
        status, ctype, body = self.get("/")
        self.assertEqual((status, ctype), (200, "text/html; charset=utf-8"))
        self.assertIn("<form action='/' method=get>", body)
        self.assertIn("/?category=workflow", body)
        self.assertIn("4 entries (all entries)", body)

    def test_search_page_and_category_filter(self):
        status, _, body = self.get("/?q=cheap+gate")
        self.assertEqual(status, 200)
        self.assertIn("results for “cheap gate”", body)
        self.assertIn("href='/skill/workflows/routine-cheap-gate-and-backoff'", body)
        _, _, body = self.get("/?q=xylophonequark")
        self.assertIn("No matching skill found for “xylophonequark”", body)
        payload = json.loads(self.get("/api/search?q=xylophonequark")[2])
        self.assertEqual((payload["results"], payload["message"]), ([], "No matching skill found"))
        self.assertEqual(payload["guidance"]["reason"], "no_match")
        self.assertIn("If none fits, no skill exists for this task; proceed without one.", payload["guidance"]["text"])
        _, _, body = self.get("/?q=xylophonequark")
        self.assertIn("Query guide", body)
        _, _, body = self.get("/?category=handbook")
        self.assertIn("2 entries (category=handbook)", body)

    def test_skill_page_shows_full_text_escaped(self):
        status, _, body = self.get("/skill/workflows/routine-cheap-gate-and-backoff")
        self.assertEqual(status, 200)
        self.assertIn("Save tokens and prevent repeated empty or blocked runs.", body)
        _, _, body = self.get("/skill/xss")
        self.assertNotIn("<script>alert(1)</" "script>", body)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", body)
        self.assertIn("Danger &lt;b&gt;bold&lt;/b&gt; &amp; co.", body)

    def test_api_and_errors(self):
        status, ctype, body = self.get("/api/search?q=backoff&limit=5")
        self.assertEqual((status, ctype), (200, "application/json; charset=utf-8"))
        self.assertEqual(json.loads(body)["results"][0]["id"], "design-backoff-and-timeouts")
        self.assertEqual(json.loads(self.get("/api/entry/wardrobe")[2])["source"], "handbooks")
        self.assertIn("workflow", [c["category"] for c in json.loads(self.get("/api/categories")[2])])
        self.assertEqual(self.get("/api/entry/nope")[0], 404)
        self.assertEqual(self.get("/skill/nope")[0], 404)
        self.assertEqual(self.get("/api/search?q=!!!")[0], 400)
        self.assertEqual(self.get("/elsewhere")[0], 404)

    def test_first_request_writes_no_index_files(self):
        self.var.mkdir()
        config_dir = self.tmp / "user-config"
        config_dir.mkdir()
        before_var = sorted(path.name for path in self.var.iterdir())
        before_config = sorted(path.name for path in config_dir.iterdir())
        status, _, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("4 entries (all entries)", body)
        self.assertEqual(sorted(path.name for path in self.var.iterdir()), before_var)
        self.assertEqual(sorted(path.name for path in config_dir.iterdir()), before_config)
        self.assertEqual(before_var, [])

    def test_refuses_non_loopback_hosts(self):
        for host in ("0.0.0.0", "192.168.1.5", "example.com", "::"):
            with self.subTest(host=host):
                with self.assertRaisesRegex(ValueError, "only listens on loopback"):
                    make_server(host, 0)


if __name__ == "__main__":
    unittest.main()
