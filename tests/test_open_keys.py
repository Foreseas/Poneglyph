"""Full keys in the CLI output, and ambiguous bare ids that must not silently pick one entry."""

from __future__ import annotations

import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fleet_helpers import FleetTestCase  # noqa: E402
from poneglyph.cli import main  # noqa: E402
from poneglyph.index import Ambiguous, load_index  # noqa: E402
from poneglyph.web import make_server  # noqa: E402

import io  # noqa: E402
from contextlib import redirect_stderr, redirect_stdout  # noqa: E402

COPY = "---\nname: routine-cheap-gate-and-backoff\ndescription: copy in the library\n---\nother body\n"


class KeysAndCollisions(FleetTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.write(self.library / "routine-cheap-gate-and-backoff" / "SKILL.md", COPY)

    def run_cli(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_search_hint_and_result_lines_use_the_full_key(self):
        code, out, _ = self.run_cli("search", "cheap gate routine")
        self.assertEqual(code, 0)
        self.assertIn("Read one with: poneglyph open workflows/routine-cheap-gate-and-backoff", out)
        self.assertIn("1. workflows/routine-cheap-gate-and-backoff", out)
        self.assertIn("library/routine-cheap-gate-and-backoff", out)

    def test_list_uses_the_full_key(self):
        _, out, _ = self.run_cli("list")
        self.assertIn("workflows/routine-cheap-gate-and-backoff", out)
        self.assertIn("handbooks/wardrobe", out)

    def test_query_guide_closest_list_uses_the_full_key(self):
        import os
        import tempfile
        from unittest.mock import patch
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        with patch.dict(os.environ, {"PONEGLYPH_VAR": temporary.name, "PONEGLYPH_EXTRA_SOURCES": ""}):
            os.environ.pop("PONEGLYPH_CONFIG", None)
            index = load_index(refresh=True)
            guide = index.guidance("bewerbung schreiben", index.search("bewerbung schreiben"))
        self.assertTrue(guide["closest"])
        for item in guide["closest"]:
            self.assertIn("/", item["id"])
            self.assertIn(f"- {item['id']}:", guide["text"])
            self.assertTrue(item["id"].startswith("library/"), item["id"])
        self.assertLessEqual(len(guide["text"].split()), 120)

    def test_every_printed_name_can_be_opened(self):
        _, out, _ = self.run_cli("search", "backoff")
        names = [line.split()[1] for line in out.splitlines() if line[:3].strip().rstrip(".").isdigit()]
        self.assertTrue(names)
        for name in names:
            self.assertEqual(self.run_cli("open", name)[0], 0, name)

    def test_unique_bare_id_still_opens(self):
        code, out, _ = self.run_cli("open", "wardrobe")
        self.assertEqual(code, 0)
        self.assertIn("handbooks/wardrobe", out)

    def test_ambiguous_bare_id_lists_candidates_and_fails(self):
        for extra in ([], ["--raw"], ["--json"]):
            code, out, err = self.run_cli("open", "routine-cheap-gate-and-backoff", *extra)
            self.assertEqual(code, 2, extra)
            if extra == ["--json"]:
                payload = json.loads(out)
                self.assertTrue(payload["ambiguous"])
                self.assertEqual([c["key"] for c in payload["candidates"]],
                                 ["workflows/routine-cheap-gate-and-backoff", "library/routine-cheap-gate-and-backoff"])
                self.assertTrue(all(Path(c["path"]).is_file() for c in payload["candidates"]))
            else:
                self.assertEqual(out, "", extra)
                self.assertIn("is ambiguous", err)
                self.assertIn("workflows/routine-cheap-gate-and-backoff", err)
                self.assertIn("library/routine-cheap-gate-and-backoff", err)
                self.assertIn(str(self.library), err)

    def test_full_key_opens_each_candidate(self):
        self.assertIn("other body", self.run_cli("open", "library/routine-cheap-gate-and-backoff")[1])
        self.assertNotIn("other body", self.run_cli("open", "workflows/routine-cheap-gate-and-backoff")[1])

    def test_index_raises_ambiguous_with_candidates(self):
        with self.assertRaises(Ambiguous) as caught:
            load_index().open("routine-cheap-gate-and-backoff")
        self.assertEqual(len(caught.exception.candidates), 2)

    def test_web_api_and_page_report_the_candidates(self):
        server = make_server("127.0.0.1", 0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base = f"http://127.0.0.1:{server.server_address[1]}"

        def get(path):
            try:
                with urllib.request.urlopen(base + path, timeout=10) as response:
                    return response.status, response.read().decode("utf-8")
            except urllib.error.HTTPError as error:
                return error.code, error.read().decode("utf-8")

        status, body = get("/api/entry/routine-cheap-gate-and-backoff")
        self.assertEqual(status, 409)
        payload = json.loads(body)
        self.assertTrue(payload["ambiguous"])
        self.assertEqual(len(payload["candidates"]), 2)
        self.assertEqual(get("/api/entry/library/routine-cheap-gate-and-backoff")[0], 200)
        self.assertEqual(get("/api/entry/wardrobe")[0], 200)
        status, body = get("/skill/routine-cheap-gate-and-backoff")
        self.assertEqual(status, 409)
        self.assertIn("href='/skill/library/routine-cheap-gate-and-backoff'", body)


if __name__ == "__main__":
    unittest.main()
