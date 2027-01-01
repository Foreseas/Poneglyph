"""The loopback web UI: pages, JSON API, escaping and the bind guard."""

from __future__ import annotations

import http.client
import io
import json
import sys
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from index_helpers import IndexTestCase  # noqa: E402
from poneglyph.index import load_index  # noqa: E402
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
        self.assertIn("<h3>1 result for “cheap gate”", body)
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


    def request_with_host(self, host: str | None, path: str = "/api/list") -> tuple[int, str]:
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=10)
        self.addCleanup(connection.close)
        connection.putrequest("GET", path, skip_host=True)
        if host is not None:
            connection.putheader("Host", host)
        connection.endheaders()
        response = connection.getresponse()
        return response.status, response.read().decode("utf-8")

    def test_only_requests_addressed_to_this_computer_are_answered(self):
        """A web page whose name points to 127.0.0.1 (DNS rebinding) must not read the user's notes."""
        for host in ("evil.example.com", "evil.example.com:8765", "localhost.evil.example", "192.168.1.5", "[2001:db8::1]:80", ""):
            with self.subTest(host=host):
                status, body = self.request_with_host(host)
                self.assertEqual(status, 403)
                self.assertNotIn("entries", body)
        for host in ("127.0.0.1", "127.0.0.1:9000", "LocalHost:8765", "[::1]:8765", None):
            with self.subTest(host=host):
                self.assertEqual(self.request_with_host(host)[0], 200)

    def test_unreadable_request_address_is_a_bad_request(self):
        status, body = self.request_with_host("localhost", "http://[bad/")
        self.assertEqual(status, 400)
        self.assertIn("bad request address", body)

    def test_a_port_that_cannot_be_used_is_explained(self):
        port = self.server.server_address[1]
        with self.assertRaisesRegex(OSError, f"port {port} is in use.*--port"):
            make_server("127.0.0.1", port).server_close()
        with self.assertRaisesRegex(ValueError, "invalid port 99999"):
            make_server("127.0.0.1", 99999)

    def test_a_browser_that_goes_away_leaves_no_traceback(self):
        for error, reported in ((ConnectionResetError("gone"), False), (RuntimeError("broken"), True)):
            with self.subTest(error=error), patch("sys.stderr", new_callable=io.StringIO) as stderr:
                try:
                    raise error
                except Exception:
                    self.server.handle_error(None, ("127.0.0.1", 1))
                self.assertEqual("Traceback" in stderr.getvalue(), reported)

    def test_pages_fit_narrow_windows_and_dark_mode(self):
        body = self.get("/")[2]
        self.assertIn("@media (max-width:760px)", body)
        self.assertIn("@media (prefers-color-scheme:dark)", body)
        self.assertLess(body.index("id=q"), body.index("aria-label='Browse filters'"))  # the content comes before the long list

    def test_copied_command_names_the_program_that_runs(self):
        launcher = Path(self.tmp).absolute() / "bin" / "launch.py"
        with patch.object(sys, "argv", [str(launcher), "serve"]):
            body = self.get("/skill/handbooks/wardrobe")[2]
        command = body.split("data-copy='", 1)[1].split("'", 1)[0]
        self.assertRegex(command, r"bin/poneglyph(\.cmd)?\b.* open handbooks/wardrobe")

    def test_filter_preservation_active_nav_and_kinds(self):
        status, _, body = self.get("/?category=handbook&source=handbooks")
        self.assertEqual(status, 200)
        self.assertIn("<input type=hidden name=category value='handbook'>", body)
        self.assertIn("<input type=hidden name=source value='handbooks'>", body)
        self.assertIn("class=filter-chip", body)
        self.assertIn("Clear filters", body)
        self.assertIn("class=active", body)
        self.assertIn("<b>Kinds</b>", body)

    def test_skill_page_has_back_link_and_clickable_categories(self):
        status, _, body = self.get("/skill/workflows/routine-cheap-gate-and-backoff")
        self.assertEqual(status, 200)
        self.assertIn("Back to all entries", body)
        self.assertIn("<a class=chip href='/?category=workflow'>workflow</a>", body)

    def test_api_sources_and_invalid_limit(self):
        status, ctype, body = self.get("/api/sources")
        self.assertEqual((status, ctype), (200, "application/json; charset=utf-8"))
        names = [s["name"] for s in json.loads(body)]
        self.assertIn("workflows", names)
        self.assertIn("handbooks", names)
        status, ctype, body = self.get("/api/search?q=backoff&limit=abc")
        self.assertEqual((status, ctype), (400, "application/json; charset=utf-8"))
        self.assertIn("invalid limit", json.loads(body)["error"])

    def test_head_requests_and_security_headers(self):
        req = urllib.request.Request(self.base + "/", method="HEAD")
        with urllib.request.urlopen(req, timeout=10) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.read(), b"")
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(response.headers["X-Frame-Options"], "DENY")
            self.assertEqual(response.headers["Referrer-Policy"], "no-referrer")
            self.assertEqual(response.headers["Cache-Control"], "no-store")
            self.assertIn("default-src 'none'", response.headers["Content-Security-Policy"])

    def test_api_returns_json_500_when_index_loader_fails(self):
        def broken_loader():
            raise RuntimeError("corrupt cache")

        server = make_server("127.0.0.1", 0, index_loader=broken_loader)
        serve_in_thread(server)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base = f"http://127.0.0.1:{server.server_address[1]}"
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(base + "/api/search?q=test", timeout=10)
        self.assertEqual(ctx.exception.code, 500)
        self.assertEqual(ctx.exception.headers["Content-Type"], "application/json; charset=utf-8")
        self.assertIn("corrupt cache", json.loads(ctx.exception.read().decode("utf-8"))["error"])

    def test_weak_match_renders_badge(self):
        from poneglyph.web import _hit_html
        html_out = _hit_html({
            "key": "lib/demo", "id": "demo", "source": "lib", "kind": "skill",
            "categories": ["general"], "description": "Demo skill",
            "score": 320, "low_confidence": True, "snippet": "",
        })
        self.assertIn("badge-weak", html_out)
        self.assertIn("weak match", html_out)


    def test_csp_uses_exact_script_hash_without_unsafe_inline_scripts(self):
        import base64
        import hashlib
        import re
        with urllib.request.urlopen(self.base + "/", timeout=10) as response:
            csp = response.headers["Content-Security-Policy"]
            body = response.read().decode("utf-8")
        self.assertNotIn("script-src 'unsafe-inline'", csp)
        script_match = re.search(r"<script>(.*?)</script>", body, re.DOTALL)
        self.assertIsNotNone(script_match)
        expected_hash = base64.b64encode(hashlib.sha256(script_match.group(1).encode("utf-8")).digest()).decode("ascii")
        self.assertIn(f"script-src 'sha256-{expected_hash}'", csp)

    def test_accessibility_attributes_and_copy_command_on_skill_page(self):
        _, _, home = self.get("/?category=handbook")
        self.assertIn("role=search", home)
        self.assertIn("aria-label='Browse filters'", home)
        self.assertIn("aria-current=page", home)
        self.assertIn("id=q", home)
        _, _, skill = self.get("/skill/workflows/routine-cheap-gate-and-backoff")
        self.assertIn("poneglyph open workflows/routine-cheap-gate-and-backoff", skill)
        self.assertIn("data-copy='poneglyph open workflows/routine-cheap-gate-and-backoff'", skill)


    def test_api_stats_endpoint(self):
        status, ctype, body = self.get("/api/stats")
        self.assertEqual((status, ctype), (200, "application/json; charset=utf-8"))
        stats = json.loads(body)
        self.assertEqual(stats["entries"], 4)
        self.assertEqual(stats["sources"], 4)
        self.assertGreaterEqual(stats["categories"], 1)
        self.assertIsInstance(stats["kinds"], list)
        self.assertIn("version", stats)

    def test_a_skill_page_shows_the_description_and_no_metadata_header(self):
        _, _, skill = self.get("/skill/library/design-backoff-and-timeouts")
        self.assertIn("<p>Set timeouts and retry with exponential backoff and jitter.</p>", skill)
        self.assertIn("# Backoff", skill)
        for line in ("name: design-backoff", "description: ", "example-task: ", "tags: "):
            self.assertNotIn(line, skill)
        # A note is shown as it is, and a jump from the contents still lands on its heading.
        self.write(self.guides / "trip.md", "---\nstatus: booked\n---\n\n# Trip\n\n## Train\n\nEarly.\n")
        _, _, note = self.get("/skill/handbooks/trip")
        self.assertIn("status: booked", note)
        self.assertIn("<span id='toc-2' class=toc-target>## Train</span>", note)

    def test_etag_and_if_none_match_returns_304(self):
        load_index()  # stored, so that both answers name the same build time
        with urllib.request.urlopen(self.base + "/api/stats", timeout=10) as response:
            etag = response.headers["ETag"]
            self.assertTrue(etag and etag.startswith('"') and etag.endswith('"'))
        req = urllib.request.Request(self.base + "/api/stats", headers={"If-None-Match": etag})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req, timeout=10)
        self.assertEqual(ctx.exception.code, 304)
        self.assertEqual(ctx.exception.headers["ETag"], etag)
        self.assertEqual(ctx.exception.headers["X-Content-Type-Options"], "nosniff")
        # Non-matching ETag still returns 200
        req2 = urllib.request.Request(self.base + "/api/stats", headers={"If-None-Match": '"different"'})
        with urllib.request.urlopen(req2, timeout=10) as response:
            self.assertEqual(response.status, 200)

    def test_search_highlights_matched_terms_safely(self):
        status, _, body = self.get("/?q=cheap+gate")
        self.assertEqual(status, 200)
        self.assertIn("<mark>cheap</mark>", body)
        self.assertIn("<mark>gate</mark>", body)
        # XSS payload must remain escaped even when highlighted
        status, _, body = self.get("/?q=Danger")
        self.assertEqual(status, 200)
        self.assertIn("<mark>Danger</mark>", body)
        self.assertNotIn("<script>alert(1)</" "script>", body)
        self.assertIn("&lt;b&gt;bold&lt;/b&gt;", body)

    def test_keyboard_navigation_script_present(self):
        _, _, home = self.get("/")
        self.assertIn(".hit>a", home)
        self.assertIn("e.key==='j'", home)
        self.assertIn("e.key==='k'", home)

    def test_api_tags_endpoint_and_etag(self):
        with urllib.request.urlopen(self.base + "/api/tags", timeout=10) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers["Content-Type"], "application/json; charset=utf-8")
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(response.headers["Cache-Control"], "no-store")
            etag = response.headers["ETag"]
            tags = json.loads(response.read().decode("utf-8"))
        self.assertTrue(etag and etag.startswith('"'))
        names = [item["tag"] for item in tags]
        self.assertIn("retries", names)
        # Sorted by frequency desc, then name asc
        expected = sorted(tags, key=lambda item: (-item["entries"], item["tag"]))
        self.assertEqual(tags, expected)
        req = urllib.request.Request(self.base + "/api/tags", headers={"If-None-Match": etag})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req, timeout=10)
        self.assertEqual(ctx.exception.code, 304)

    def test_tag_filter_clickable_pills_and_xss_safety(self):
        # Clickable tag pills on home and skill detail views
        status, _, home = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("href='/?tag=retries'", home)
        status, _, detail = self.get("/skill/library/design-backoff-and-timeouts")
        self.assertEqual(status, 200)
        self.assertIn("href='/?tag=retries'", detail)

        # ?tag= filters entries and shows active filter chip + hidden form input
        status, _, filtered = self.get("/?tag=retries")
        self.assertEqual(status, 200)
        self.assertIn("design-backoff-and-timeouts", filtered)
        self.assertNotIn("routine-cheap-gate-and-backoff", filtered)
        self.assertIn("tag=retries ×", filtered)
        self.assertIn("<input type=hidden name=tag value='retries'>", filtered)

        # /api/search respects ?tag=
        status, _, api_body = self.get("/api/search?q=backoff&tag=retries")
        self.assertEqual(status, 200)
        self.assertEqual([r["id"] for r in json.loads(api_body)["results"]], ["design-backoff-and-timeouts"])

        # XSS payload in ?tag= is escaped
        status, _, xss = self.get("/?tag=%3Cscript%3Ealert(1)%3C/script%3E")
        self.assertEqual(status, 200)
        self.assertNotIn("<script>alert(1)</" "script>", xss)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", xss)

    def test_api_explain_endpoint(self):
        with urllib.request.urlopen(self.base + "/api/explain?q=backoff+jitter", timeout=10) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers["Content-Type"], "application/json; charset=utf-8")
            self.assertEqual(response.headers["Cache-Control"], "no-store")
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
            data = json.loads(response.read().decode("utf-8"))
        self.assertEqual(data["query"], "backoff jitter")
        self.assertIn("terms", data)
        self.assertIn("top_candidates", data)
        self.assertGreaterEqual(len(data["top_candidates"]), 1)
        self.assertEqual(data["top_candidates"][0]["key"], "library/design-backoff-and-timeouts")

        # Missing or empty q returns HTTP 400 JSON error
        for path in ("/api/explain", "/api/explain?q=", "/api/explain?q=+++"):
            status, ctype, body = self.get(path)
            self.assertEqual((status, ctype), (400, "application/json; charset=utf-8"))
            self.assertIn("error", json.loads(body))

        # Punctuation-only q returns HTTP 400 JSON error (QueryError)
        status, ctype, body = self.get("/api/explain?q=!!!")
        self.assertEqual((status, ctype), (400, "application/json; charset=utf-8"))
        self.assertIn("error", json.loads(body))

    def test_api_health_endpoint_headers_and_head(self):
        with urllib.request.urlopen(self.base + "/api/health", timeout=10) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers["Content-Type"], "application/json; charset=utf-8")
            self.assertEqual(response.headers["Cache-Control"], "no-store")
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(response.headers["X-Frame-Options"], "DENY")
            self.assertEqual(response.headers["Referrer-Policy"], "no-referrer")
            self.assertIn("script-src 'sha256-", response.headers["Content-Security-Policy"])
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["entries"], 4)
        self.assertTrue(payload["version"])
        req = urllib.request.Request(self.base + "/api/health", method="HEAD")
        with urllib.request.urlopen(req, timeout=10) as head_resp:
            self.assertEqual(head_resp.status, 200)
            self.assertEqual(head_resp.read(), b"")

    def test_top_tags_sidebar_preserves_filters_and_is_xss_safe(self):
        status, _, home = self.get("/?category=library")
        self.assertEqual(status, 200)
        self.assertIn("<b>Top Tags</b>", home)
        self.assertIn("href='/?category=library&amp;tag=retries'", home)

        # Active tag is highlighted in sidebar
        status, _, active_page = self.get("/?tag=retries")
        self.assertEqual(status, 200)
        self.assertIn("class=active aria-current=page href='/?tag=retries'", active_page)

    def test_explain_search_toggle_view_and_xss_safety(self):
        # Default search offers an Explain ranking toggle without dumping explanation panel
        status, _, plain = self.get("/?q=backoff+jitter")
        self.assertEqual(status, 200)
        self.assertIn("Explain ranking", plain)
        self.assertNotIn("aria-label='Search explanation'", plain)

        # ?explain=1 renders terms, confidence gate reason, field matches, and Hide explanation link
        with urllib.request.urlopen(self.base + "/?q=backoff+jitter&explain=1", timeout=10) as response:
            self.assertEqual(response.status, 200)
            self.assertIn("script-src 'sha256-", response.headers["Content-Security-Policy"])
            explained = response.read().decode("utf-8")
        self.assertIn("aria-label='Search explanation'", explained)
        self.assertIn("Hide explanation", explained)
        self.assertIn("library/design-backoff-and-timeouts", explained)
        self.assertIn("pass:", explained)
        self.assertIn("matches:", explained)
        self.assertIn("name=explain value=1 checked", explained)

        # XSS payload in q with ?explain=1 is escaped
        status, _, xss = self.get("/?q=%3Cscript%3Ealert(1)%3C/script%3E+backoff&explain=1")
        self.assertEqual(status, 200)
        self.assertNotIn("<script>alert(1)</" "script>", xss)
        self.assertIn("&lt;script&gt;", xss)


    def test_api_entry_metadata_query_param(self):
        status, _, full_body = self.get("/api/entry/library/design-backoff-and-timeouts")
        self.assertEqual(status, 200)
        full = json.loads(full_body)
        self.assertIn("content", full)

        status, _, meta_body = self.get("/api/entry/library/design-backoff-and-timeouts?metadata=1")
        self.assertEqual(status, 200)
        meta = json.loads(meta_body)
        self.assertEqual(meta["key"], "library/design-backoff-and-timeouts")
        self.assertEqual(meta["source"], "library")
        self.assertEqual(meta["kind"], "skill")
        self.assertNotIn("content", meta)
        self.assertIn("path", meta)

    def test_browse_sort_selector_preserves_filters_and_ignores_invalid(self):
        status, _, by_title = self.get("/?sort=title")
        self.assertEqual(status, 200)
        self.assertIn("aria-label='Sort entries'", by_title)
        self.assertIn("class='sort-link active' aria-current='true' href='/?sort=title'", by_title)
        # Filter links in sidebar preserve sort=title
        self.assertIn("sort=title", by_title)

        # Verify actual title ordering matches index.list(sort="title")
        from poneglyph.index import load_index
        expected_keys = [e["key"] for e in load_index().list(sort="title")]
        positions = [by_title.index(f"/skill/{k}") for k in expected_keys]
        self.assertEqual(positions, sorted(positions))

        # Invalid sort parameter safely falls back to key
        status, _, fallback = self.get("/?sort=invalid_field")
        self.assertEqual(status, 200)
        self.assertIn("class='sort-link active' aria-current='true' href='/'", fallback)

    def test_entry_detail_metadata_summary_and_security_headers(self):
        with urllib.request.urlopen(self.base + "/skill/library/design-backoff-and-timeouts", timeout=10) as response:
            self.assertEqual(response.status, 200)
            self.assertIn("script-src 'sha256-", response.headers["Content-Security-Policy"])
            self.assertEqual(response.headers["X-Frame-Options"], "DENY")
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
            page = response.read().decode("utf-8")
        self.assertIn("aria-label='Entry metadata'", page)
        self.assertIn("<dt>Source</dt><dd>library</dd>", page)
        self.assertIn("<dt>Kind</dt><dd>skill</dd>", page)
        self.assertIn("<dt>Path</dt><dd>", page)



    def test_api_categories_sorting_etag_head_headers_and_filters(self):
        with urllib.request.urlopen(self.base + "/api/categories", timeout=10) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers["Content-Type"], "application/json; charset=utf-8")
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(response.headers["X-Frame-Options"], "DENY")
            self.assertEqual(response.headers["Referrer-Policy"], "no-referrer")
            self.assertIn("default-src 'none'", response.headers["Content-Security-Policy"])
            etag = response.headers["ETag"]
            cats = json.loads(response.read().decode("utf-8"))
        self.assertTrue(etag and etag.startswith('"'))
        self.assertIsInstance(cats, list)
        self.assertTrue(cats)
        # Sorted by count desc, category name asc
        self.assertEqual(cats, sorted(cats, key=lambda c: (-c["entries"], c["category"])))

        # ETag 304
        req304 = urllib.request.Request(self.base + "/api/categories", headers={"If-None-Match": etag})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req304, timeout=10)
        self.assertEqual(ctx.exception.code, 304)

        # HEAD support
        head_req = urllib.request.Request(self.base + "/api/categories", method="HEAD")
        with urllib.request.urlopen(head_req, timeout=10) as head_resp:
            self.assertEqual(head_resp.status, 200)
            self.assertEqual(head_resp.read(), b"")
            self.assertEqual(head_resp.headers["ETag"], etag)
            self.assertEqual(head_resp.headers["X-Content-Type-Options"], "nosniff")

        # Optional min_entries and limit filters
        status_lim, _, body_lim = self.get("/api/categories?limit=1")
        self.assertEqual(status_lim, 200)
        self.assertEqual(len(json.loads(body_lim)), 1)

        status_min, _, body_min = self.get("/api/categories?min_entries=9999")
        self.assertEqual(status_min, 200)
        self.assertEqual(json.loads(body_min), [])

        # Invalid min_entries -> 400
        status_bad, _, body_bad = self.get("/api/categories?min_entries=-1")
        self.assertEqual(status_bad, 400)
        self.assertIn("error", json.loads(body_bad))

        # Source filter + ETag/304 + HEAD + invalid limit
        with urllib.request.urlopen(self.base + "/api/categories?source=handbooks", timeout=10) as resp_src:
            self.assertEqual(resp_src.status, 200)
            src_etag = resp_src.headers["ETag"]
            src_cats = json.loads(resp_src.read().decode("utf-8"))
        self.assertTrue(src_cats)
        self.assertTrue(all(c["sources"] == ["handbooks"] for c in src_cats))
        self.assertTrue(src_etag and src_etag.startswith('"'))

        req_src_304 = urllib.request.Request(
            self.base + "/api/categories?source=handbooks",
            headers={"If-None-Match": src_etag},
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx304:
            urllib.request.urlopen(req_src_304, timeout=10)
        self.assertEqual(ctx304.exception.code, 304)

        head_src = urllib.request.Request(self.base + "/api/categories?source=handbooks", method="HEAD")
        with urllib.request.urlopen(head_src, timeout=10) as head_src_resp:
            self.assertEqual(head_src_resp.status, 200)
            self.assertEqual(head_src_resp.read(), b"")
            self.assertEqual(head_src_resp.headers["ETag"], src_etag)

        status_none, _, body_none = self.get("/api/categories?source=does-not-exist")
        self.assertEqual(status_none, 200)
        self.assertEqual(json.loads(body_none), [])

        status_bad_lim, _, body_bad_lim = self.get("/api/categories?limit=abc")
        self.assertEqual(status_bad_lim, 400)
        self.assertIn("error", json.loads(body_bad_lim))

    def test_api_search_pagination_limit_and_offset(self):
        status_all, _, body_all = self.get("/api/search?q=backoff&limit=10")
        self.assertEqual(status_all, 200)
        all_data = json.loads(body_all)
        self.assertIn("total", all_data)
        self.assertEqual(all_data["limit"], 10)
        self.assertEqual(all_data["offset"], 0)
        self.assertEqual(all_data["total"], len(all_data["results"]))
        self.assertGreaterEqual(all_data["total"], 1)

        # Page with limit=1 and offset=0
        status_p0, _, body_p0 = self.get("/api/search?q=backoff&limit=1&offset=0")
        self.assertEqual(status_p0, 200)
        p0 = json.loads(body_p0)
        self.assertEqual(p0["total"], all_data["total"])
        self.assertEqual(p0["limit"], 1)
        self.assertEqual(p0["offset"], 0)
        self.assertEqual(p0["results"], all_data["results"][:1])

        # Offset beyond total: empty results, accurate total, no false no-match message
        status_past, _, body_past = self.get("/api/search?q=backoff&limit=5&offset=999")
        self.assertEqual(status_past, 200)
        past = json.loads(body_past)
        self.assertEqual(past["total"], all_data["total"])
        self.assertEqual(past["offset"], 999)
        self.assertEqual(past["results"], [])
        self.assertNotIn("message", past)

        # Invalid offset -> 400 JSON error
        for bad_offset in ("-1", "abc"):
            st, _, bd = self.get(f"/api/search?q=backoff&offset={bad_offset}")
            self.assertEqual(st, 400)
            self.assertIn("error", json.loads(bd))

    def test_api_list_filters_sort_pagination_etag_and_head(self):
        # Full list baseline with security headers and ETag
        with urllib.request.urlopen(self.base + "/api/list?sort=key", timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
            self.assertEqual(resp.headers.get("X-Frame-Options"), "DENY")
            self.assertIn("script-src 'sha256-", resp.headers.get("Content-Security-Policy", ""))
            etag = resp.headers.get("ETag")
            self.assertTrue(etag)
            body = resp.read().decode("utf-8")
        data = json.loads(body)
        all_keys = [e["key"] for e in data["entries"]]
        self.assertGreaterEqual(len(all_keys), 3)
        self.assertEqual(data["total"], len(all_keys))
        self.assertIsNone(data["limit"])
        self.assertEqual(data["offset"], 0)
        # Internal fields stripped
        self.assertNotIn("body", data["entries"][0])
        self.assertNotIn("synonyms", data["entries"][0])
        self.assertNotIn("expansions", data["entries"][0])

        # ETag / If-None-Match -> 304 Not Modified
        req_304 = urllib.request.Request(self.base + "/api/list?sort=key", headers={"If-None-Match": etag})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req_304, timeout=10)
        self.assertEqual(ctx.exception.code, 304)

        # HEAD returns 200 with ETag and empty body
        req_head = urllib.request.Request(self.base + "/api/list?sort=key", method="HEAD")
        with urllib.request.urlopen(req_head, timeout=10) as resp_h:
            self.assertEqual(resp_h.status, 200)
            self.assertEqual(resp_h.headers.get("ETag"), etag)
            self.assertEqual(resp_h.read(), b"")

        # Pagination + sort
        status_p, _, body_p = self.get("/api/list?sort=key&limit=2&offset=1")
        self.assertEqual(status_p, 200)
        page = json.loads(body_p)
        self.assertEqual(page["total"], len(all_keys))
        self.assertEqual(page["limit"], 2)
        self.assertEqual(page["offset"], 1)
        self.assertEqual([e["key"] for e in page["entries"]], all_keys[1:3])

        # Filter by tag and kind
        status_f, _, body_f = self.get("/api/list?tag=retries&kind=skill")
        self.assertEqual(status_f, 200)
        filtered = json.loads(body_f)
        self.assertEqual(filtered["total"], 1)
        self.assertEqual(filtered["entries"][0]["key"], "library/design-backoff-and-timeouts")

        # Invalid sort / limit / offset -> 400 JSON error
        for bad_url in ("/api/list?sort=bogus", "/api/list?limit=abc", "/api/list?offset=-1"):
            st, _, bd = self.get(bad_url)
            self.assertEqual(st, 400, bad_url)
            self.assertIn("error", json.loads(bd))

    def test_home_browse_pagination_preserves_filters_and_csp(self):
        # First page with limit=2 and sort=title
        with urllib.request.urlopen(self.base + "/?sort=title&limit=2", timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("script-src 'sha256-", resp.headers.get("Content-Security-Policy", ""))
            html_body = resp.read().decode("utf-8")
        self.assertIn("Showing 1–2 of", html_body)
        self.assertIn("aria-label='Pagination'", html_body)
        self.assertIn("rel=next", html_body)
        self.assertIn("sort=title", html_body)
        self.assertIn("offset=2", html_body)
        self.assertNotIn("rel=prev", html_body)

        # Second page with offset=2 has rel=prev
        status2, _, html_body2 = self.get("/?sort=title&limit=2&offset=2")
        self.assertEqual(status2, 200)
        self.assertIn("rel=prev", html_body2)
        self.assertIn("sort=title", html_body2)

        # XSS-safe filter value in pagination links
        status_xss, _, html_xss = self.get("/?category=%3Cscript%3E&limit=1&offset=1")
        self.assertEqual(status_xss, 200)
        self.assertNotIn("<script>alert", html_xss)
        self.assertNotIn("category=<script>", html_xss)

        # Invalid offset/limit on / -> 400 HTML
        for bad in ("/?offset=-1", "/?limit=notanint"):
            st, _, _ = self.get(bad)
            self.assertEqual(st, 400)

    def test_api_tags_min_entries_limit_etag_head_and_validation(self):
        # Baseline tags
        status, _, body = self.get("/api/tags")
        self.assertEqual(status, 200)
        all_tags = json.loads(body)
        self.assertGreaterEqual(len(all_tags), 2)

        # limit=1 + ETag / 304 + HEAD + security headers
        with urllib.request.urlopen(self.base + "/api/tags?min_entries=1&limit=1", timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(resp.headers["Cache-Control"], "no-store")
            etag = resp.headers["ETag"]
            limited = json.loads(resp.read().decode("utf-8"))
        self.assertEqual(len(limited), 1)
        self.assertEqual(limited[0], all_tags[0])

        req_304 = urllib.request.Request(
            self.base + "/api/tags?min_entries=1&limit=1",
            headers={"If-None-Match": etag},
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req_304, timeout=10)
        self.assertEqual(ctx.exception.code, 304)

        req_head = urllib.request.Request(self.base + "/api/tags?min_entries=1&limit=1", method="HEAD")
        with urllib.request.urlopen(req_head, timeout=10) as head_resp:
            self.assertEqual(head_resp.status, 200)
            self.assertEqual(head_resp.headers["ETag"], etag)
            self.assertEqual(head_resp.read(), b"")

        # High min_entries -> empty list
        status_e, _, body_e = self.get("/api/tags?min_entries=999")
        self.assertEqual(status_e, 200)
        self.assertEqual(json.loads(body_e), [])

        # Invalid parameters -> 400 JSON error
        for bad_url in ("/api/tags?min_entries=-1", "/api/tags?min_entries=abc", "/api/tags?limit=xyz"):
            st, _, bd = self.get(bad_url)
            self.assertEqual(st, 400, bad_url)
            self.assertIn("error", json.loads(bd))

    def test_api_health_and_stats_freshness_metadata_read_only(self):
        from poneglyph.index import index_path, load_index

        # Initially no stored index exists -> stale=True, index_fresh=False, and disk remains untouched
        self.assertFalse(index_path().exists())
        for endpoint in ("/api/health", "/api/stats"):
            st, _, bd = self.get(endpoint)
            self.assertEqual(st, 200)
            data = json.loads(bd)
            self.assertIs(data["index_fresh"], False)
            self.assertIs(data["stale"], True)
        self.assertFalse(index_path().exists())

        # Build and persist the index -> fresh=True, stale=False
        load_index(refresh=True, write=True)
        self.assertTrue(index_path().exists())
        stored_before = index_path().read_bytes()
        for endpoint in ("/api/health", "/api/stats"):
            st, _, bd = self.get(endpoint)
            self.assertEqual(st, 200)
            data = json.loads(bd)
            self.assertIs(data["index_fresh"], True)
            self.assertIs(data["stale"], False)

        # Mutate a source file without rebuilding stored index -> stale=True, stored file not mutated
        self.write(self.guides / "freshness-extra.md", "# Freshness Check\n\nNew file.\n")
        for endpoint in ("/api/health", "/api/stats"):
            st, _, bd = self.get(endpoint)
            self.assertEqual(st, 200)
            data = json.loads(bd)
            self.assertIs(data["index_fresh"], False)
            self.assertIs(data["stale"], True)
        self.assertEqual(index_path().read_bytes(), stored_before)

    def test_api_entry_toc_and_section_with_etag_head_and_errors(self):
        self.write(
            self.guides / "structured-guide.md",
            "---\nname: structured-guide\ndescription: Structured guide.\ncategories: [handbook]\n---\n\n"
            "# Overview\n\nIntro text.\n\n"
            "## Setup Steps\n\nRun step one.\n\n"
            "### Verification\n\nCheck output.\n\n"
            "~~~markdown\n## Ignored In Fence\n~~~\n\n"
            "## Troubleshooting\n\nCheck logs.\n",
        )
        # ?toc=1 returns headings JSON without raw content, with ETag/304, HEAD, and security headers
        with urllib.request.urlopen(self.base + "/api/entry/handbooks/structured-guide?toc=1", timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(resp.headers["X-Frame-Options"], "DENY")
            self.assertEqual(resp.headers["Referrer-Policy"], "no-referrer")
            self.assertIn("default-src 'none'", resp.headers["Content-Security-Policy"])
            toc_etag = resp.headers["ETag"]
            self.assertTrue(toc_etag)
            toc_payload = json.loads(resp.read().decode("utf-8"))
        self.assertNotIn("content", toc_payload)
        self.assertEqual(
            [h["title"] for h in toc_payload["headings"]],
            ["Overview", "Setup Steps", "Verification", "Troubleshooting"],
        )
        self.assertEqual([h["level"] for h in toc_payload["headings"]], [1, 2, 3, 2])

        # ETag 304 and HEAD on ?toc=1
        req_304 = urllib.request.Request(
            self.base + "/api/entry/handbooks/structured-guide?toc=1",
            headers={"If-None-Match": toc_etag},
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req_304, timeout=10)
        self.assertEqual(ctx.exception.code, 304)

        req_head = urllib.request.Request(
            self.base + "/api/entry/handbooks/structured-guide?toc=1",
            method="HEAD",
        )
        with urllib.request.urlopen(req_head, timeout=10) as head_resp:
            self.assertEqual(head_resp.status, 200)
            self.assertEqual(head_resp.headers["ETag"], toc_etag)
            self.assertEqual(head_resp.read(), b"")

        # ?section= returns matched section JSON (case-insensitive / substring) with nested subheading
        with urllib.request.urlopen(self.base + "/api/entry/handbooks/structured-guide?section=setup", timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            sec_etag = resp.headers["ETag"]
            sec_payload = json.loads(resp.read().decode("utf-8"))
        self.assertNotIn("content", sec_payload)
        self.assertEqual(sec_payload["section"]["title"], "Setup Steps")
        self.assertEqual(sec_payload["section"]["level"], 2)
        self.assertIn("### Verification", sec_payload["section"]["content"])
        self.assertNotIn("## Troubleshooting", sec_payload["section"]["content"])

        # ETag 304 and HEAD on ?section=
        req_sec_304 = urllib.request.Request(
            self.base + "/api/entry/handbooks/structured-guide?section=setup",
            headers={"If-None-Match": sec_etag},
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req_sec_304, timeout=10)
        self.assertEqual(ctx.exception.code, 304)

        req_sec_head = urllib.request.Request(
            self.base + "/api/entry/handbooks/structured-guide?section=setup",
            method="HEAD",
        )
        with urllib.request.urlopen(req_sec_head, timeout=10) as head_resp:
            self.assertEqual(head_resp.status, 200)
            self.assertEqual(head_resp.headers["ETag"], sec_etag)
            self.assertEqual(head_resp.read(), b"")

        # Unknown section -> 404 JSON with available_sections
        st_404, ctype_404, bd_404 = self.get("/api/entry/handbooks/structured-guide?section=nonexistent")
        self.assertEqual(st_404, 404)
        self.assertEqual(ctype_404, "application/json; charset=utf-8")
        miss_404 = json.loads(bd_404)
        self.assertIn("not found", miss_404["error"].lower())
        self.assertEqual(miss_404["key"], "handbooks/structured-guide")
        self.assertEqual(
            miss_404["available_sections"],
            ["Overview", "Setup Steps", "Verification", "Troubleshooting"],
        )
        self.assertEqual(miss_404["suggested_sections"], [])

        # Typo section -> 404 JSON includes fuzzy suggested_sections
        st_typo, ctype_typo, bd_typo = self.get("/api/entry/handbooks/structured-guide?section=Troubleshotting")
        self.assertEqual(st_typo, 404)
        self.assertEqual(ctype_typo, "application/json; charset=utf-8")
        miss_typo = json.loads(bd_typo)
        self.assertEqual(miss_typo["suggested_sections"], ["Troubleshooting"])
        self.assertEqual(
            miss_typo["available_sections"],
            ["Overview", "Setup Steps", "Verification", "Troubleshooting"],
        )

        # Unknown section on an entry without headings -> 404 JSON with empty available_sections
        self.write(self.guides / "plain-note.md", "Just plain text with no headings.\n")
        st_empty, ctype_empty, bd_empty = self.get("/api/entry/handbooks/plain-note?section=missing")
        self.assertEqual(st_empty, 404)
        self.assertEqual(ctype_empty, "application/json; charset=utf-8")
        miss_empty = json.loads(bd_empty)
        self.assertEqual(miss_empty["key"], "handbooks/plain-note")
        self.assertEqual(miss_empty["available_sections"], [])
        self.assertEqual(miss_empty["suggested_sections"], [])

        # Invalid / incompatible parameter combinations -> 400 JSON
        for bad_url in (
            "/api/entry/handbooks/structured-guide?toc=1&section=Overview",
            "/api/entry/handbooks/structured-guide?toc=1&metadata=1",
            "/api/entry/handbooks/structured-guide?metadata=1&section=Overview",
            "/api/entry/handbooks/structured-guide?section=",
            "/api/entry/handbooks/structured-guide?section=%20%20",
            "/api/entry/handbooks/structured-guide?toc=maybe",
            "/api/entry/handbooks/structured-guide?metadata=maybe",
        ):
            st, ctype, bd = self.get(bad_url)
            self.assertEqual(st, 400, bad_url)
            self.assertEqual(ctype, "application/json; charset=utf-8", bad_url)
            self.assertIn("error", json.loads(bd), bad_url)

    def test_skill_page_toc_navigation_xss_safe_and_csp(self):
        # Single-heading page should NOT render a TOC bar
        st_single, _, body_single = self.get("/skill/xss")
        self.assertEqual(st_single, 200)
        self.assertNotIn("aria-label='Table of contents'", body_single)

        # Multi-heading page with XSS payload in heading renders escaped TOC anchor bar + line anchors
        self.write(
            self.guides / "toc-xss.md",
            "# <img src=x onerror=alert(1)> Intro\n\nBody.\n\n## <script>boom()</" "script> Details\n\nMore.\n",
        )
        with urllib.request.urlopen(self.base + "/skill/handbooks/toc-xss", timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            csp = resp.headers["Content-Security-Policy"]
            self.assertIn("default-src 'none'", csp)
            self.assertIn("script-src 'sha256-", csp)
            body = resp.read().decode("utf-8")

        self.assertIn("aria-label='Table of contents'", body)
        self.assertIn("href='#toc-1'", body)
        self.assertIn("href='#toc-2'", body)
        self.assertIn("id='toc-1'", body)
        self.assertIn("id='toc-2'", body)
        self.assertNotIn("<img src=x", body)
        self.assertNotIn("<script>boom()", body)
        self.assertIn("&lt;img src=x onerror=alert(1)&gt; Intro", body)
        self.assertIn("&lt;script&gt;boom()&lt;/script&gt; Details", body)
        # Quick-focus links next to each TOC item open focused section view without JS and stay XSS-safe
        self.assertIn("class=toc-item", body)
        self.assertIn("class=toc-focus", body)
        self.assertIn(
            "href='/skill/handbooks/toc-xss?section=%3Cimg+src%3Dx+onerror%3Dalert%281%29%3E+Intro'",
            body,
        )
        self.assertIn(
            "href='/skill/handbooks/toc-xss?section=%3Cscript%3Eboom%28%29%3C%2Fscript%3E+Details'",
            body,
        )
        self.assertIn("aria-label='Focus section: &lt;img src=x onerror=alert(1)&gt; Intro'", body)

        # Following a quick-focus link from a normal multi-heading page opens the focused section view
        self.write(
            self.guides / "toc-focus-demo.md",
            "# Overview\n\nIntro.\n\n## Setup Steps\n\nDo setup.\n",
        )
        st_full, _, full_body = self.get("/skill/handbooks/toc-focus-demo")
        self.assertEqual(st_full, 200)
        self.assertIn("href='#toc-2'", full_body)
        self.assertIn("href='/skill/handbooks/toc-focus-demo?section=Setup+Steps'", full_body)
        st_foc, _, foc_body = self.get("/skill/handbooks/toc-focus-demo?section=Setup+Steps")
        self.assertEqual(st_foc, 200)
        self.assertIn("Viewing section: <strong>Setup Steps</strong>", foc_body)

    def test_api_explain_and_html_expose_field_evidence(self):
        st, ctype, bd = self.get("/api/explain?q=cheap+gate&limit=3")
        self.assertEqual((st, ctype), (200, "application/json; charset=utf-8"))
        payload = json.loads(bd)
        top = payload["top_candidates"][0]
        self.assertGreaterEqual(top["distinct_field_count"], 1)
        self.assertEqual(top["distinct_field_count"], len(top["matched_fields"]))
        self.assertEqual(top["field_evidence"], sum(m["field_count"] for m in top["term_matches"]))
        for tm in top["term_matches"]:
            self.assertEqual(tm["field_count"], len(tm["fields"]))
            self.assertEqual(tm["matched_fields"], [f.split(":", 1)[0] for f in tm["fields"]])

        st_html, _, html_body = self.get("/?q=cheap+gate&explain=1")
        self.assertEqual(st_html, 200)
        self.assertIn(f"fields={top['distinct_field_count']} (evidence={top['field_evidence']})", html_body)


    def test_skill_page_focused_section_view_toc_404_xss_and_csp(self):
        self.write(
            self.guides / "focus-guide.md",
            "---\nname: focus-guide\ndescription: Focus guide.\ncategories: [handbook]\n---\n\n"
            "# Overview\n\nIntro text.\n\n"
            "## Setup Steps\n\nRun step one.\n\n"
            "### Verification\n\nCheck output.\n\n"
            "## Troubleshooting\n\nCheck logs.\n",
        )
        # Focused section view returns 200 HTML with strict CSP, active TOC item, Show full entry link, and scoped body
        with urllib.request.urlopen(self.base + "/skill/handbooks/focus-guide?section=setup", timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            csp = resp.headers["Content-Security-Policy"]
            self.assertIn("default-src 'none'", csp)
            self.assertIn("script-src 'sha256-", csp)
            self.assertEqual(resp.headers["X-Frame-Options"], "DENY")
            self.assertEqual(resp.headers["X-Content-Type-Options"], "nosniff")
            page = resp.read().decode("utf-8")

        self.assertIn("aria-label='Focused section'", page)
        self.assertIn("Viewing section: <strong>Setup Steps</strong>", page)
        self.assertIn("<a href='/skill/handbooks/focus-guide'>Show full entry</a>", page)
        self.assertIn(
            "class='toc-link toc-l2 active' aria-current='true' href='/skill/handbooks/focus-guide?section=Setup+Steps'",
            page,
        )
        self.assertIn("href='/skill/handbooks/focus-guide?section=Troubleshooting'", page)
        self.assertIn("## Setup Steps", page)
        self.assertIn("### Verification", page)
        self.assertNotIn("## Troubleshooting\n\nCheck logs.", page)

        # HEAD on focused section view returns 200 with empty body
        head_req = urllib.request.Request(self.base + "/skill/handbooks/focus-guide?section=setup", method="HEAD")
        with urllib.request.urlopen(head_req, timeout=10) as head_resp:
            self.assertEqual(head_resp.status, 200)
            self.assertEqual(head_resp.read(), b"")

        # Unknown section -> 404 HTML listing available sections and Show full entry link, XSS-safe
        st_404, ctype_404, body_404 = self.get(
            "/skill/handbooks/focus-guide?section=%3Cscript%3Ealert(1)%3C/script%3E"
        )
        self.assertEqual(st_404, 404)
        self.assertEqual(ctype_404, "text/html; charset=utf-8")
        self.assertNotIn("<script>alert(1)</" "script>", body_404)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", body_404)
        self.assertIn("<a href='/skill/handbooks/focus-guide'>Show full entry</a>", body_404)
        self.assertIn("Available sections", body_404)
        self.assertIn("href='/skill/handbooks/focus-guide?section=Setup+Steps'", body_404)
        self.assertIn("href='/skill/handbooks/focus-guide?section=Troubleshooting'", body_404)
        self.assertNotIn("Did you mean...", body_404)

        # Typo section -> 404 HTML includes Did you mean... suggestions
        st_typo_html, ctype_typo_html, body_typo_html = self.get("/skill/handbooks/focus-guide?section=Setp+Steps")
        self.assertEqual(st_typo_html, 404)
        self.assertEqual(ctype_typo_html, "text/html; charset=utf-8")
        self.assertIn("<h3>Did you mean...</h3>", body_typo_html)
        self.assertIn("href='/skill/handbooks/focus-guide?section=Setup+Steps'", body_typo_html)

        # Unknown section on entry without headings -> 404 HTML with empty-headings note
        self.write(self.guides / "no-head-web.md", "Plain body without headings.\n")
        st_nh, _, body_nh = self.get("/skill/handbooks/no-head-web?section=missing")
        self.assertEqual(st_nh, 404)
        self.assertIn("no Markdown headings", body_nh)
        self.assertIn("<a href='/skill/handbooks/no-head-web'>Show full entry</a>", body_nh)

        # Empty / whitespace section -> 400 HTML
        for bad_url in ("/skill/handbooks/focus-guide?section=", "/skill/handbooks/focus-guide?section=%20%20"):
            st_bad, ctype_bad, body_bad = self.get(bad_url)
            self.assertEqual(st_bad, 400, bad_url)
            self.assertEqual(ctype_bad, "text/html; charset=utf-8", bad_url)
            self.assertIn("section must not be empty", body_bad)


    def test_api_doctor_filtering_strict_etag_head_errors_and_readonly(self):
        # Record files in config/var before calling /api/doctor to prove zero disk writes
        var_before = sorted(str(p.relative_to(self.guides.parent)) for p in self.guides.parent.rglob("*"))

        with urllib.request.urlopen(self.base + "/api/doctor", timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers["Content-Type"], "application/json; charset=utf-8")
            self.assertEqual(resp.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(resp.headers["X-Frame-Options"], "DENY")
            self.assertEqual(resp.headers["Referrer-Policy"], "no-referrer")
            self.assertEqual(resp.headers["Cache-Control"], "no-store")
            self.assertIn("default-src 'none'", resp.headers["Content-Security-Policy"])
            etag = resp.headers["ETag"]
            self.assertTrue(etag)
            report = json.loads(resp.read().decode("utf-8"))

        self.assertIn("healthy", report)
        self.assertIn("summary", report)
        self.assertFalse(report["strict"])
        self.assertIn(report["exit_code"], (0, 1))
        self.assertEqual(
            [c["name"] for c in report["checks"]],
            ["runtime", "sources", "integrity", "index", "lockfile", "mcp", "clients"],
        )

        # Conditional GET with matching ETag -> 304 Not Modified
        req_304 = urllib.request.Request(
            self.base + "/api/doctor",
            headers={"If-None-Match": etag},
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req_304, timeout=10)
        self.assertEqual(ctx.exception.code, 304)
        self.assertEqual(ctx.exception.headers["ETag"], etag)
        self.assertEqual(ctx.exception.headers["X-Frame-Options"], "DENY")

        # HEAD returns 200 with same ETag and empty body
        req_head = urllib.request.Request(self.base + "/api/doctor", method="HEAD")
        with urllib.request.urlopen(req_head, timeout=10) as head_resp:
            self.assertEqual(head_resp.status, 200)
            self.assertEqual(head_resp.headers["ETag"], etag)
            self.assertEqual(head_resp.read(), b"")

        # Repeatable ?check=<name> and ?strict=1
        st_sub, ctype_sub, bd_sub = self.get("/api/doctor?check=sources&check=runtime&strict=1")
        self.assertEqual((st_sub, ctype_sub), (200, "application/json; charset=utf-8"))
        sub = json.loads(bd_sub)
        self.assertEqual([c["name"] for c in sub["checks"]], ["runtime", "sources"])
        self.assertTrue(sub["strict"])
        self.assertEqual(sub["exit_code"], 0 if sub["healthy"] else 1)

        # Invalid / unknown / comma-joined / blank check and invalid strict -> 400 JSON
        for bad_url in (
            "/api/doctor?check=unknown_check",
            "/api/doctor?check=runtime,sources",
            "/api/doctor?check=",
            "/api/doctor?check=%20%20",
            "/api/doctor?strict=maybe",
        ):
            st_bad, ctype_bad, bd_bad = self.get(bad_url)
            self.assertEqual(st_bad, 400, bad_url)
            self.assertEqual(ctype_bad, "application/json; charset=utf-8", bad_url)
            self.assertIn("error", json.loads(bd_bad), bad_url)

        # Zero disk writes confirmed
        var_after = sorted(str(p.relative_to(self.guides.parent)) for p in self.guides.parent.rglob("*"))
        self.assertEqual(var_after, var_before)

    def test_doctor_html_page_filters_headers_and_read_only(self) -> None:
        var_before = sorted(str(p.relative_to(self.guides.parent)) for p in self.guides.parent.rglob("*"))

        # Main page header links to /doctor
        st_home, _, bd_home = self.get("/")
        self.assertEqual(st_home, 200)
        self.assertIn("href='/doctor'", bd_home)

        # GET /doctor returns 200 HTML with strict CSP, security headers, pills, badges, and JSON link
        with urllib.request.urlopen(self.base + "/doctor", timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers["Content-Type"], "text/html; charset=utf-8")
            self.assertEqual(resp.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(resp.headers["X-Frame-Options"], "DENY")
            self.assertEqual(resp.headers["Referrer-Policy"], "no-referrer")
            self.assertEqual(resp.headers["Cache-Control"], "no-store")
            csp = resp.headers["Content-Security-Policy"]
            self.assertIn("default-src 'none'", csp)
            self.assertIn("script-src 'sha256-", csp)
            self.assertNotIn("script-src 'unsafe-inline'", csp)
            etag = resp.headers["ETag"]
            html_body = resp.read().decode("utf-8")

        self.assertIn("Doctor status", html_body)
        self.assertIn("href='/api/doctor'", html_body)
        for check_name in ("runtime", "sources", "integrity", "index", "lockfile", "mcp", "clients"):
            self.assertIn(f"href='/doctor?check={check_name}'", html_body)
        self.assertIn("badge-ok", html_body)

        # HEAD /doctor returns 200 with same ETag and empty body
        req_head = urllib.request.Request(self.base + "/doctor", method="HEAD")
        with urllib.request.urlopen(req_head, timeout=10) as head_resp:
            self.assertEqual(head_resp.status, 200)
            self.assertEqual(head_resp.headers["Content-Type"], "text/html; charset=utf-8")
            self.assertEqual(head_resp.headers["ETag"], etag)
            self.assertEqual(head_resp.read(), b"")

        # Filtered /doctor?check=index&check=integrity&strict=1 shows integrity details & preserves JSON link
        st_f, ctype_f, bd_f = self.get("/doctor?check=index&check=integrity&strict=1")
        self.assertEqual((st_f, ctype_f), (200, "text/html; charset=utf-8"))
        self.assertIn("<strong>index</strong>", bd_f)
        self.assertIn("<strong>integrity</strong>", bd_f)
        self.assertNotIn("<strong>runtime</strong>", bd_f)
        self.assertIn("Broken symlinks:", bd_f)
        self.assertIn("/api/doctor?check=index&amp;check=integrity&amp;strict=1", bd_f)

        # Index drift (+A ~M -R), error -> fail badge, and escaped integrity details render cleanly
        fake_report = {
            "healthy": False,
            "summary": {"ok": 0, "info": 0, "warn": 1, "error": 1},
            "checks": [
                {
                    "name": "index",
                    "status": "warn",
                    "summary": "stale (+2 ~1 -3, 10 entries); run 'poneglyph update'",
                    "details": {
                        "path": "/tmp/index.json",
                        "exists": True,
                        "valid": True,
                        "schema": 4,
                        "entries": 10,
                        "fresh": False,
                        "added": 2,
                        "modified": 1,
                        "removed": 3,
                        "metadata_drift": ["lexicon"],
                    },
                },
                {
                    "name": "integrity",
                    "status": "error",
                    "summary": "1 broken symlink",
                    "details": {
                        "broken_symlinks": ["bad/<script>link"],
                        "unreadable_skills": [],
                        "duplicate_keys": ["dup/key"],
                    },
                },
            ],
        }
        with patch("poneglyph.web.run_doctor", return_value=fake_report):
            st_d, ctype_d, bd_d = self.get("/doctor?check=index&check=integrity")
        self.assertEqual((st_d, ctype_d), (200, "text/html; charset=utf-8"))
        self.assertIn("Index drift: <code>+2 ~1 -3</code> (stale)", bd_d)
        self.assertIn("Metadata drift: <code>lexicon</code>", bd_d)
        self.assertIn("badge-warn", bd_d)
        self.assertIn("badge-fail", bd_d)
        self.assertIn("bad/&lt;script&gt;link", bd_d)
        self.assertNotIn("bad/<script>link", bd_d)
        self.assertIn("Duplicate key: <code>dup/key</code>", bd_d)

        # Unknown / invalid check and XSS payload -> 400 HTML with escaped output
        st_bad, ctype_bad, bd_bad = self.get("/doctor?check=%3Cscript%3Ealert(1)%3C/script%3E")
        self.assertEqual((st_bad, ctype_bad), (400, "text/html; charset=utf-8"))
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", bd_bad)
        self.assertNotIn("<script>alert(1)</script>", bd_bad)

        for bad_url in ("/doctor?check=unknown_check", "/doctor?check=runtime,sources", "/doctor?check=", "/doctor?strict=nope"):
            st_err, ctype_err, _ = self.get(bad_url)
            self.assertEqual((st_err, ctype_err), (400, "text/html; charset=utf-8"), bad_url)

        # Zero disk writes confirmed
        var_after = sorted(str(p.relative_to(self.guides.parent)) for p in self.guides.parent.rglob("*"))
        self.assertEqual(var_after, var_before)

    def test_unknown_entry_key_suggested_keys_json_and_html(self) -> None:
        # /api/entry/<unknown> returns 404 JSON with suggested_keys (fuzzy + substring fallback)
        st, ctype, bd = self.get("/api/entry/wardrob")
        self.assertEqual((st, ctype), (404, "application/json; charset=utf-8"))
        payload = json.loads(bd)
        self.assertIn("handbooks/wardrobe", payload["suggested_keys"])
        self.assertLessEqual(len(payload["suggested_keys"]), 3)

        st_sub, _, bd_sub = self.get("/api/entry/backoff")
        self.assertEqual(st_sub, 404)
        self.assertIn("workflows/routine-cheap-gate-and-backoff", json.loads(bd_sub)["suggested_keys"])

        st_none, _, bd_none = self.get("/api/entry/zzzz-no-match-9999")
        self.assertEqual(st_none, 404)
        self.assertEqual(json.loads(bd_none)["suggested_keys"], [])

        # /skill/<unknown> returns 404 HTML with "Did you mean..." links
        st_h, ctype_h, bd_h = self.get("/skill/backoff")
        self.assertEqual((st_h, ctype_h), (404, "text/html; charset=utf-8"))
        self.assertIn("Did you mean...", bd_h)
        self.assertIn("href='/skill/workflows/routine-cheap-gate-and-backoff'", bd_h)

        # Unrelated key omits "Did you mean..." block
        st_h2, _, bd_h2 = self.get("/skill/zzzz-no-match-9999")
        self.assertEqual(st_h2, 404)
        self.assertNotIn("Did you mean...", bd_h2)

    def test_api_tags_source_and_category_filters(self) -> None:
        st, ctype, bd = self.get("/api/tags?source=library")
        self.assertEqual((st, ctype), (200, "application/json; charset=utf-8"))
        lib_tags = {t["tag"] for t in json.loads(bd)}
        self.assertIn("retries", lib_tags)

        st2, _, bd2 = self.get("/api/tags?category=handbook")
        self.assertEqual(st2, 200)
        self.assertNotIn("retries", {t["tag"] for t in json.loads(bd2)})

    def test_tags_html_page_filters_headers_head_and_xss(self):
        # Header nav links to /tags from home page
        status, _, home_body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("<a href='/tags'>Tags</a>", home_body)

        # GET /tags returns HTML with strict CSP, security headers, clickable tag pills, and /api/tags link
        with urllib.request.urlopen(self.base + "/tags", timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers["Content-Type"], "text/html; charset=utf-8")
            self.assertEqual(resp.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(resp.headers["X-Frame-Options"], "DENY")
            self.assertEqual(resp.headers["Referrer-Policy"], "no-referrer")
            csp = resp.headers["Content-Security-Policy"]
            self.assertIn("default-src 'none'", csp)
            self.assertNotIn("'unsafe-eval'", csp)
            etag = resp.headers["ETag"]
            html_body = resp.read().decode("utf-8")

        self.assertIn("<h2>Tags</h2>", html_body)
        self.assertIn("href='/?tag=retries'", html_body)
        self.assertIn("href='/api/tags'", html_body)
        self.assertIn("<form class=tag-filter method=get action=/tags>", html_body)

        # HEAD /tags returns 200 with empty body and matching ETag
        head_req = urllib.request.Request(self.base + "/tags", method="HEAD")
        with urllib.request.urlopen(head_req, timeout=10) as head_resp:
            self.assertEqual(head_resp.status, 200)
            self.assertEqual(head_resp.read(), b"")
            self.assertEqual(head_resp.headers["ETag"], etag)

        # Filtering by source, category, min_entries, limit
        status_f, _, body_f = self.get("/tags?source=library&min_entries=1&limit=1")
        self.assertEqual(status_f, 200)
        self.assertIn("1 tag", body_f)
        self.assertIn("/api/tags?source=library&amp;min_entries=1&amp;limit=1", body_f)

        # Empty result for high min_entries
        status_empty, _, body_empty = self.get("/tags?min_entries=9999")
        self.assertEqual(status_empty, 200)
        self.assertIn("No tags match these filters.", body_empty)

        # Invalid numeric parameters -> 400 HTML
        status_bad_min, ctype_min, body_bad_min = self.get("/tags?min_entries=-1")
        self.assertEqual(status_bad_min, 400)
        self.assertIn("text/html", ctype_min)
        self.assertIn("invalid min_entries", body_bad_min)

        status_bad_lim, ctype_lim, body_bad_lim = self.get("/tags?limit=abc")
        self.assertEqual(status_bad_lim, 400)
        self.assertIn("text/html", ctype_lim)
        self.assertIn("invalid limit", body_bad_lim)

        # XSS-safe escaping of query parameters
        xss = "<script>alert(1)</script>"
        status_xss, _, body_xss = self.get(f"/tags?source={urllib.parse.quote(xss)}")
        self.assertEqual(status_xss, 200)
        self.assertNotIn(xss, body_xss)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", body_xss)

    def test_api_entry_and_skill_page_multi_section_parity(self):
        self.write(
            self.guides / "multi-sec.md",
            "---\nname: multi-sec\ndescription: Multi section guide.\ncategories: [handbook]\n---\n\n"
            "# Overview\n\nIntro text.\n\n"
            "## Setup Steps\n\nRun step one.\n\n"
            "## Troubleshooting\n\nCheck logs.\n\n"
            "## Appendix\n\nExtra notes.\n",
        )
        # /api/entry with repeatable ?section= returns sections list + combined content, ETag/304 & HEAD
        url = self.base + "/api/entry/handbooks/multi-sec?section=setup&section=troubleshooting"
        with urllib.request.urlopen(url, timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers["Content-Type"], "application/json; charset=utf-8")
            etag = resp.headers["ETag"]
            self.assertTrue(etag)
            payload = json.loads(resp.read().decode("utf-8"))
        self.assertNotIn("section", payload)
        self.assertEqual([s["title"] for s in payload["sections"]], ["Setup Steps", "Troubleshooting"])
        self.assertIn("## Setup Steps", payload["content"])
        self.assertIn("## Troubleshooting", payload["content"])
        self.assertNotIn("## Appendix", payload["content"])

        # ETag 304 and HEAD on multi-section /api/entry
        req_304 = urllib.request.Request(url, headers={"If-None-Match": etag})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req_304, timeout=10)
        self.assertEqual(ctx.exception.code, 304)

        req_head = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req_head, timeout=10) as head_resp:
            self.assertEqual(head_resp.status, 200)
            self.assertEqual(head_resp.headers["ETag"], etag)
            self.assertEqual(head_resp.read(), b"")

        # Empty second ?section= -> 400 JSON
        st_400, ctype_400, bd_400 = self.get("/api/entry/handbooks/multi-sec?section=setup&section=")
        self.assertEqual(st_400, 400)
        self.assertEqual(ctype_400, "application/json; charset=utf-8")
        self.assertIn("empty", json.loads(bd_400)["error"].lower())

        # Miss on second ?section= -> 404 JSON with suggested_sections & available_sections
        st_404, ctype_404, bd_404 = self.get("/api/entry/handbooks/multi-sec?section=setup&section=troubleshootng")
        self.assertEqual(st_404, 404)
        self.assertEqual(ctype_404, "application/json; charset=utf-8")
        miss = json.loads(bd_404)
        self.assertIn("Troubleshooting", miss["suggested_sections"])
        self.assertEqual(miss["available_sections"], ["Overview", "Setup Steps", "Troubleshooting", "Appendix"])

        # /skill/<key> with repeatable ?section= renders focused multi-section HTML, active TOC, strict CSP, HEAD
        skill_url = self.base + "/skill/handbooks/multi-sec?section=setup&section=appendix"
        with urllib.request.urlopen(skill_url, timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers["Content-Type"], "text/html; charset=utf-8")
            csp = resp.headers["Content-Security-Policy"]
            self.assertIn("default-src 'none'", csp)
            self.assertNotIn("'unsafe-eval'", csp)
            skill_etag = resp.headers["ETag"]
            html_body = resp.read().decode("utf-8")
        self.assertIn("Viewing 2 sections:", html_body)
        self.assertIn("<strong>Setup Steps</strong>", html_body)
        self.assertIn("<strong>Appendix</strong>", html_body)
        self.assertIn("Show full entry", html_body)
        self.assertIn("--section &#x27;Setup Steps&#x27; --section Appendix", html_body)
        # Both selected sections highlighted as active in TOC; unselected section is not active
        self.assertEqual(html_body.count("aria-current='true'"), 2)
        self.assertIn("## Setup Steps", html_body)
        self.assertIn("## Appendix", html_body)
        self.assertNotIn("Check logs.", html_body)

        # HEAD on multi-section /skill/<key>
        head_skill = urllib.request.Request(skill_url, method="HEAD")
        with urllib.request.urlopen(head_skill, timeout=10) as head_resp:
            self.assertEqual(head_resp.status, 200)
            self.assertEqual(head_resp.headers["ETag"], skill_etag)
            self.assertEqual(head_resp.read(), b"")

        # Empty second ?section= on /skill/<key> -> 400 HTML
        st_s400, ctype_s400, _ = self.get("/skill/handbooks/multi-sec?section=setup&section=%20")
        self.assertEqual(st_s400, 400)
        self.assertIn("text/html", ctype_s400)

        # XSS-safe 404 on multi-section miss
        xss = "<script>alert(1)</script>"
        st_xss, _, bd_xss = self.get(f"/skill/handbooks/multi-sec?section=setup&section={urllib.parse.quote(xss)}")
        self.assertEqual(st_xss, 404)
        self.assertNotIn(xss, bd_xss)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", bd_xss)

    def test_categories_html_page_filters_headers_head_and_xss(self):
        # Header nav links to /categories from home page
        status, _, home_body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("<a href='/categories'>Categories</a>", home_body)

        # GET /categories returns HTML with strict CSP, security headers, clickable category pills, and /api/categories link
        with urllib.request.urlopen(self.base + "/categories", timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers["Content-Type"], "text/html; charset=utf-8")
            self.assertEqual(resp.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(resp.headers["X-Frame-Options"], "DENY")
            self.assertEqual(resp.headers["Referrer-Policy"], "no-referrer")
            csp = resp.headers["Content-Security-Policy"]
            self.assertIn("default-src 'none'", csp)
            self.assertNotIn("'unsafe-eval'", csp)
            etag = resp.headers["ETag"]
            html_body = resp.read().decode("utf-8")

        self.assertIn("<h2>Categories</h2>", html_body)
        self.assertIn("href='/?category=handbook'", html_body)
        self.assertIn("href='/api/categories'", html_body)
        self.assertIn("<form class=tag-filter method=get action=/categories>", html_body)

        # HEAD /categories returns 200 with empty body and matching ETag
        head_req = urllib.request.Request(self.base + "/categories", method="HEAD")
        with urllib.request.urlopen(head_req, timeout=10) as head_resp:
            self.assertEqual(head_resp.status, 200)
            self.assertEqual(head_resp.read(), b"")
            self.assertEqual(head_resp.headers["ETag"], etag)

        # Filtering by source, min_entries, limit
        status_f, _, body_f = self.get("/categories?source=library&min_entries=1&limit=1")
        self.assertEqual(status_f, 200)
        self.assertIn("1 category", body_f)
        self.assertIn("/api/categories?source=library&amp;min_entries=1&amp;limit=1", body_f)

        # Empty result for high min_entries
        status_empty, _, body_empty = self.get("/categories?min_entries=9999")
        self.assertEqual(status_empty, 200)
        self.assertIn("No categories match these filters.", body_empty)

        # Invalid numeric parameters -> 400 HTML
        status_bad_min, ctype_min, body_bad_min = self.get("/categories?min_entries=-1")
        self.assertEqual(status_bad_min, 400)
        self.assertIn("text/html", ctype_min)
        self.assertIn("invalid min_entries", body_bad_min)

        status_bad_lim, ctype_lim, body_bad_lim = self.get("/categories?limit=abc")
        self.assertEqual(status_bad_lim, 400)
        self.assertIn("text/html", ctype_lim)
        self.assertIn("invalid limit", body_bad_lim)

        # XSS-safe escaping of query parameters
        xss = "<script>alert(1)</script>"
        status_xss, _, body_xss = self.get(f"/categories?source={urllib.parse.quote(xss)}")
        self.assertEqual(status_xss, 200)
        self.assertNotIn(xss, body_xss)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", body_xss)

if __name__ == "__main__":
    unittest.main()
