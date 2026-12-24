"""The query guide: shown for no match or only weak matches, absent otherwise."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph import guidance, library  # noqa: E402
from poneglyph.cli import main  # noqa: E402
from poneglyph.guidance import NO_SKILL_SENTENCE, example_queries, needs_guidance  # noqa: E402
from poneglyph.index import load_index  # noqa: E402

MAX_WORDS = 120


class Rules(unittest.TestCase):
    def test_needs_guidance(self):
        self.assertEqual(needs_guidance([]), "no_match")
        self.assertEqual(needs_guidance([{"low_confidence": True}, {"low_confidence": True}]), "only_weak")
        self.assertIsNone(needs_guidance([{"low_confidence": False}, {"low_confidence": True}]))
        self.assertIsNone(needs_guidance([{"low_confidence": False}]))

    def test_example_queries_are_deterministic_and_from_the_index(self):
        entries = [
            {"id": "prevent-sql-injection", "kind": "skill", "tags": []},
            {"id": "prevent-xss-injection", "kind": "skill", "tags": []},
            {"id": "design-rate-limits", "kind": "skill", "tags": []},
            {"id": "design-slo-limits", "kind": "skill", "tags": []},
            {"id": "secure-token-store", "kind": "skill", "tags": []},
            {"id": "secure-token-check", "kind": "skill", "tags": []},
        ]
        first = example_queries(entries)
        self.assertEqual(first, example_queries(list(reversed(entries))))
        self.assertEqual(len(first), 3)
        self.assertIn("prevent injection", first)
        self.assertIn("design limits", first)
        self.assertIn("secure token", first)

    def test_example_queries_change_with_the_index(self):
        a = [{"id": "build-responsive-layouts", "kind": "skill"}, {"id": "build-floating-layouts", "kind": "skill"}]
        self.assertEqual(example_queries(a), ["build layouts"])


class BundledLibrary(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        env = patch.dict(os.environ, {"PONEGLYPH_VAR": temporary.name, "PONEGLYPH_EXTRA_SOURCES": ""})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("PONEGLYPH_CONFIG", None)
        self.index = load_index(refresh=True)

    def run_cli(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(list(argv))
        return code, out.getvalue()

    def test_no_match_has_a_guide_with_all_parts(self):
        guide = self.index.guidance("bewerbung schreiben", self.index.search("bewerbung schreiben"))
        self.assertEqual(guide["reason"], "no_match")
        text = guide["text"]
        self.assertIn("2-4 core terms", text)
        self.assertIn("Topics: ", text)
        self.assertIn("household (", text)
        self.assertNotIn("library (", text)  # one category for everything helps nobody
        self.assertEqual(guide["categories"][0]["category"], "library")
        self.assertGreater(len(guide["topics"]), 20)
        self.assertEqual(len(guide["example_queries"]), 3)
        self.assertEqual(len(guide["closest"]), 3)
        self.assertTrue(all(c["closest"] is True for c in guide["closest"]))
        self.assertTrue(text.endswith(NO_SKILL_SENTENCE))
        self.assertEqual(text.count(NO_SKILL_SENTENCE), 1)

    def test_guide_is_short_and_has_no_commands(self):
        for query in ("bewerbung schreiben", "rezept fuer lasagne", "write a poem about autumn", "quatsch"):
            guide = self.index.guidance(query, self.index.search(query))
            self.assertIsNotNone(guide, query)
            self.assertLessEqual(len(guide["text"].split()), MAX_WORDS, query)
            for banned in ("poneglyph open", "install", "pip ", "sudo", "curl", "http"):
                self.assertNotIn(banned, guide["text"].lower(), query)

    def test_strong_hits_have_no_guide(self):
        hits = self.index.search("password hashing")
        self.assertFalse(hits[0]["low_confidence"])
        self.assertIsNone(self.index.guidance("password hashing", hits))
        code, out = self.run_cli("search", "password hashing", "--json")
        self.assertNotIn("guidance", json.loads(out))
        code, out = self.run_cli("search", "password hashing")
        self.assertNotIn("Query guide", out)

    def test_only_weak_matches_have_a_guide(self):
        found = None
        for query in ("change a flat bike tire", "change a flat car tire", "fehler beim backen vermeiden", "CMYK PDF Export aus InDesign mit 3mm Beschnittzugabe", "design lease",
                      "cache leeren", "schema", "routine", "lock", "query"):
            hits = self.index.search(query)
            if hits and all(h["low_confidence"] for h in hits):
                found = query
                break
        self.assertIsNotNone(found, "no query with only weak matches found")
        guide = self.index.guidance(found, self.index.search(found))
        self.assertEqual(guide["reason"], "only_weak")
        code, out = self.run_cli("search", found, "--json")
        self.assertEqual(json.loads(out)["guidance"]["reason"], "only_weak")
        code, out = self.run_cli("search", found)
        self.assertIn("Query guide:", out)

    def test_cli_prints_the_guide(self):
        code, out = self.run_cli("search", "bewerbung", "schreiben")
        self.assertEqual(code, 0)
        self.assertIn("Query guide:", out)
        self.assertIn(NO_SKILL_SENTENCE, out)
        self.assertNotIn("Try other words", out)
        code, out = self.run_cli("search", "bewerbung schreiben", "--json")
        payload = json.loads(out)
        self.assertEqual(payload["guidance"]["reason"], "no_match")
        self.assertIn("text", payload["guidance"])

    def test_mcp_search_guidance_is_additive(self):
        found = library.call("search", {"query": "bewerbung schreiben"})
        self.assertEqual(list(found)[-1], "guidance")
        self.assertEqual(found["guidance"]["reason"], "no_match")
        self.assertLessEqual(len(found["guidance"]["text"].split()), MAX_WORDS)
        self.assertTrue(found["guidance"]["text"].endswith(NO_SKILL_SENTENCE))
        strong = library.call("search", {"query": "password hashing"})
        if not all(s["low_confidence"] for s in strong["skills"]):
            self.assertNotIn("guidance", strong)
        listed = library.call("list", {})
        self.assertNotIn("guidance", listed)


if __name__ == "__main__":
    unittest.main()

