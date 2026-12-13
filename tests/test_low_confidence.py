"""Weak matches: returned hits just above the no-match gate are marked low_confidence."""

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

from poneglyph import library  # noqa: E402
from poneglyph.cli import main  # noqa: E402
from poneglyph.fleet_search import WEAK_SCORE, FleetRanker, Lexicon, expansions, synonym_words  # noqa: E402
from poneglyph.index import load_index  # noqa: E402
from poneglyph.library import _weak_mcp_hit  # noqa: E402

TOPICS = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel", "india", "juliet"]


def corpus() -> list[dict]:
    entries = []
    for number in range(40):
        topic = TOPICS[number % len(TOPICS)]
        entries.append({
            "id": f"handle-{topic}-{number}", "key": f"library/handle-{topic}-{number}", "kind": "skill",
            "source": "library", "title": f"Handle {topic} {number}", "description": f"Use this to handle {topic} data safely.",
            "tags": [topic], "categories": ["library"], "body": "", "example_task": None, "synonyms": [], "expansions": [],
        })
    return entries


class WeakRule(unittest.TestCase):
    def setUp(self):
        lexicon = Lexicon()
        entries = corpus()
        for item in entries:
            item["synonyms"] = synonym_words(item, lexicon)
            item["expansions"] = expansions(item, lexicon)
        self.engine = FleetRanker(entries, lexicon)

    def test_low_score_is_weak_and_high_score_is_not(self):
        scale = self.engine._score_scale()  # the corpus is smaller than the reference, so scores are scaled
        self.assertTrue(self.engine.is_weak({"score": int((WEAK_SCORE - 1) * scale), "exact": False}))
        self.assertFalse(self.engine.is_weak({"score": int(WEAK_SCORE * scale) + 1, "exact": False}))
        self.assertFalse(self.engine.is_weak({"score": int((WEAK_SCORE + 500) * scale), "exact": False}))

    def test_an_entry_named_by_id_is_never_weak(self):
        self.assertFalse(self.engine.is_weak({"score": 10, "exact": True}))

    def test_small_indexes_are_not_marked(self):
        small = FleetRanker(corpus()[:5], Lexicon())
        self.assertFalse(small.is_weak({"score": 10, "exact": False}))

    def test_mcp_rule(self):
        self.assertTrue(_weak_mcp_hit(1, 5))
        self.assertTrue(_weak_mcp_hit(1, 3))
        self.assertFalse(_weak_mcp_hit(2, 5))
        self.assertFalse(_weak_mcp_hit(1, 1))
        self.assertFalse(_weak_mcp_hit(1, 2))
        self.assertTrue(_weak_mcp_hit(2, 8))
        self.assertFalse(_weak_mcp_hit(3, 8))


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

    def test_every_result_carries_the_flag(self):
        hits = self.index.search("password hashing")
        self.assertTrue(hits)
        for hit in hits:
            self.assertIsInstance(hit["low_confidence"], bool)
        self.assertFalse(hits[0]["low_confidence"])

    def test_json_output_has_the_flag(self):
        code, out = self.run_cli("search", "password", "hashing", "--json")
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertIn("low_confidence", payload["results"][0])

    def test_cli_marks_weak_lines_only(self):
        hits = self.index.search("password hashing")
        code, out = self.run_cli("search", "password", "hashing")
        lines = [line for line in out.splitlines() if " · score " in line]
        self.assertEqual(len(lines), len(hits))
        for line, hit in zip(lines, hits):
            self.assertEqual(line.endswith(" (weak match)"), hit["low_confidence"])

    def test_marking_does_not_change_ranking(self):
        hits = self.index.search("retry with backoff")
        scores = [hit["score"] for hit in hits]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_mcp_search_hits_have_the_flag_and_list_does_not(self):
        found = library.call("search", {"query": "password hashing", "limit": 5})
        self.assertTrue(found["skills"])
        for skill in found["skills"]:
            self.assertIsInstance(skill["low_confidence"], bool)
        listed = library.call("list", {"limit": 5})
        for skill in listed["skills"]:
            self.assertNotIn("low_confidence", skill)


if __name__ == "__main__":
    unittest.main()
