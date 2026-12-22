"""Tests for IndexRanker.explain / confidence_reason and `poneglyph search --explain`."""

from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from index_helpers import IndexTestCase  # noqa: E402
from poneglyph.cli import main  # noqa: E402
from poneglyph.index import load_index  # noqa: E402
from poneglyph.index_search import IndexRanker, Lexicon  # noqa: E402


class SearchExplainTests(IndexTestCase):
    def _cli(self, *argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(list(argv))
        return code, out.getvalue()

    def test_index_explain_structure_and_matched_fields(self):
        index = load_index(write=False)
        info = index.explain("cheap gate", limit=3)
        self.assertEqual(info["query"], "cheap gate")
        self.assertEqual(info["total_docs"], len(index.entries))
        self.assertEqual(info["candidates_considered"], len(index.entries))
        self.assertGreater(info["score_scale"], 0)
        terms = {t["term"]: t for t in info["terms"]}
        self.assertIn("cheap", terms)
        self.assertIn("gate", terms)
        self.assertTrue(info["top_candidates"])
        top = info["top_candidates"][0]
        self.assertEqual(top["key"], "workflows/routine-cheap-gate-and-backoff")
        self.assertTrue(top["confident"])
        self.assertEqual(top["confidence_reason"], "small_index")
        matched_fields = {m["term"]: m["fields"] for m in top["term_matches"]}
        self.assertIn("cheap", matched_fields)
        self.assertTrue(any(f.startswith("id:") or f.startswith("title:") for f in matched_fields["cheap"]))

    def test_explain_reports_no_candidates_for_unmatched_query(self):
        index = load_index(write=False)
        info = index.explain("xylophonequark", limit=3)
        self.assertEqual(info["top_candidates"], [])
        self.assertEqual(len(info["terms"]), 1)
        self.assertTrue(info["terms"][0]["is_foreign"])

    def test_cli_search_explain_text_and_json(self):
        code, text = self._cli("search", "cheap", "gate", "--explain")
        self.assertEqual(code, 0)
        self.assertIn("Explanation (", text)
        self.assertIn("Terms:", text)
        self.assertIn("Top candidates:", text)
        self.assertIn("workflows/routine-cheap-gate-and-backoff", text)
        self.assertIn("gate=pass:small_index", text)

        code, raw = self._cli("search", "cheap", "gate", "--explain", "--json")
        self.assertEqual(code, 0)
        payload = json.loads(raw)
        self.assertIn("explanation", payload)
        self.assertEqual(payload["explanation"]["top_candidates"][0]["key"],
                         "workflows/routine-cheap-gate-and-backoff")

        # Default search without --explain must NOT include explanation
        code, plain_raw = self._cli("search", "cheap", "gate", "--json")
        self.assertEqual(code, 0)
        self.assertNotIn("explanation", json.loads(plain_raw))

    def test_cli_search_explain_on_no_match(self):
        code, text = self._cli("search", "xylophonequark", "--explain")
        self.assertEqual(code, 0)
        self.assertIn("No matching skill found", text)
        self.assertIn("Explanation (", text)
        self.assertIn("Candidates: none matched any query term", text)

        code, raw = self._cli("search", "xylophonequark", "--explain", "--json")
        self.assertEqual(code, 0)
        payload = json.loads(raw)
        self.assertEqual(payload["results"], [])
        self.assertIn("explanation", payload)
        self.assertEqual(payload["explanation"]["top_candidates"], [])

    def test_confidence_reason_matches_is_confident_on_large_corpus(self):
        entries = [
            {
                "key": f"lib/skill-{i}",
                "id": f"skill-{i}",
                "title": f"Skill {i} topic{i}",
                "description": f"Guide for domain{i} and topic{i} workflows.",
                "tags": [f"tag{i}", "shared"],
                "body": f"Body text for topic{i} and extra details.",
                "kind": "skill",
                "synonyms": [],
                "expansions": [],
            }
            for i in range(40)
        ]
        ranker = IndexRanker(entries, Lexicon())
        cases = [
            {"key": "lib/skill-0", "score": 100, "exact": True, "specific_hits": 0, "specific_terms": 1},
            {"key": "lib/skill-0", "score": 100, "named_alone": True, "specific_hits": 0, "specific_terms": 1},
            {"key": "lib/skill-0", "score": 100, "phrase": True, "specific_hits": 0, "specific_terms": 1},
            {"key": "lib/skill-0", "score": 900, "specific_hits": 0, "specific_terms": 0},
            {"key": "lib/skill-0", "score": 50, "specific_hits": 0, "specific_terms": 0},
            {"key": "lib/skill-0", "score": 900, "specific_hits": 0, "specific_terms": 2},
            {"key": "lib/skill-0", "score": 600, "specific_hits": 2, "specific_terms": 2},
            {"key": "lib/skill-0", "score": 50, "specific_hits": 2, "specific_terms": 2},
            {"key": "lib/skill-0", "score": 900, "specific_hits": 1, "specific_terms": 1},
            {"key": "lib/skill-0", "score": 50, "specific_hits": 1, "specific_terms": 1},
            {"key": "lib/skill-0", "score": 900, "specific_hits": 1, "specific_terms": 2},
            {"key": "lib/skill-0", "score": 300, "specific_hits": 1, "specific_terms": 2, "supported": True},
            {"key": "lib/skill-0", "score": 300, "specific_hits": 1, "specific_terms": 4},
            {"key": "lib/skill-0", "score": 50, "specific_hits": 1, "specific_terms": 3},
        ]
        for hit in cases:
            passed, reason = ranker.confidence_reason(hit)
            self.assertEqual(passed, ranker.is_confident(hit), msg=f"mismatch for {hit} ({reason})")
            self.assertIsInstance(reason, str)
            self.assertTrue(reason)


if __name__ == "__main__":
    unittest.main()
