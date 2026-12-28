"""MCP skill_search finds German queries and keeps its result schema."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.mcp.__main__ import build_server  # noqa: E402

# The schema as it was before the multilingual ranker: field names, their order and their types.
RESULT_KEYS = ["skills", "total", "offset", "next_offset", "catalog_fingerprint", "open_tool", "hint"]
HIT_FIELDS = [("id", str), ("name", str), ("description", str), ("version", str), ("tags", list),
              ("requires", list), ("example_task", (str, type(None))), ("fingerprint", str), ("score", int),
              ("matched_terms", list), ("low_confidence", bool), ("match_quality", str)]
RESULT_TYPES = {"skills": list, "total": int, "offset": int, "next_offset": (int, type(None)),
                "catalog_fingerprint": str, "open_tool": str, "hint": str}
OPTIONAL_RESULT_KEYS = ["confident", "match_hint", "guidance", "variants"]


class McpGermanSearchTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        os.environ.pop("PONEGLYPH_SKILL_ROOT", None)  # bundled library only
        os.environ["PONEGLYPH_CONFIG_DIR"] = tmp.name
        os.environ["PONEGLYPH_VAR"] = tmp.name
        self.server = build_server()

    def search(self, query, **extra):
        reply = self.server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                    "params": {"name": "skill_search", "arguments": {"query": query, **extra}}})
        self.assertIs(reply["result"]["isError"], False)
        return json.loads(reply["result"]["content"][0]["text"])

    def test_german_query_finds_the_skill(self):
        for query, expected in (("Sitzungsprotokoll schreiben", "write-meeting-minutes"),
                                ("Merge Konflikte lösen", "resolve-git-merge-conflicts-safely"),
                                ("Docker Image verkleinern", "write-small-secure-dockerfiles")):
            with self.subTest(query=query):
                self.assertEqual(self.search(query)["skills"][0]["id"], expected)

    def test_german_homograph_does_not_outrank_the_german_reading(self):
        # "bad" and "wand" are German glossary words and also English words.
        # With another German word the English reading must not win.
        mold = {"diagnose-and-prevent-indoor-mold", "prepare-an-apartment-for-mold-free-ventilation"}
        blocked = {
            "configure-envoy-outlier-detection-for-bad-endpoints",
            "design-dead-letter-and-poison-messages",
            "design-shuffle-sharding-and-cells",
            "maintain-household-coffee-and-espresso-machines",
        }
        for query in ("Schimmel Bad", "Schimmel Wand"):
            with self.subTest(query=query):
                found = self.search(query, limit=5)
                self.assertTrue(found["skills"], query)
                self.assertIn(found["skills"][0]["id"], mold)
                for hit in found["skills"]:
                    if hit["id"] in blocked:
                        self.assertEqual(hit["match_quality"], "weak", hit["id"])

    def test_english_homograph_queries_keep_their_reading(self):
        gateway = self.search("bad gateway errors", limit=3)
        self.assertEqual(gateway["skills"][0]["id"], "configure-envoy-outlier-detection-for-bad-endpoints")
        self.assertEqual(gateway["skills"][0]["match_quality"], "strong")
        wand = self.search("magic wand", limit=3)
        self.assertEqual(wand["skills"], [])
        self.assertFalse(wand["confident"])

    def test_german_query_with_a_tag_filter_and_paging(self):
        found = self.search("Merge Konflikte lösen", tags=["git"], limit=2)
        self.assertEqual(found["skills"][0]["id"], "resolve-git-merge-conflicts-safely")
        self.assertLessEqual(len(found["skills"]), 2)
        self.assertTrue(all("git" in hit["tags"] for hit in found["skills"]))

    def test_english_queries_keep_their_ranking(self):
        # Queries the plain word ranker answers well are not re-ranked by the multilingual one.
        self.assertEqual(self.search("ssrf")["skills"][0]["id"], "prevent-server-side-request-forgery")
        self.assertEqual(self.search("retry backoff")["skills"][0]["id"], "design-backoff-and-timeouts")

    def test_result_schema_is_unchanged(self):
        for query in ("Sitzungsprotokoll schreiben", "retry backoff", "lentil soup recipe", "zzzz nothing here"):
            with self.subTest(query=query):
                found = self.search(query)
                keys = list(found)
                self.assertEqual(keys[:len(RESULT_KEYS)], RESULT_KEYS)
                extra = keys[len(RESULT_KEYS):]
                self.assertTrue(set(extra) <= set(OPTIONAL_RESULT_KEYS), extra)
                self.assertEqual(extra, [k for k in OPTIONAL_RESULT_KEYS if k in extra])
                for key, kind in RESULT_TYPES.items():
                    self.assertIsInstance(found[key], kind, key)
                self.assertIsInstance(found["confident"], bool)
                for hit in found["skills"]:
                    names = [name for name, _ in HIT_FIELDS]
                    self.assertEqual(list(hit)[:len(names)], names)
                    self.assertTrue(set(list(hit)[len(names):]) <= {"variant"})
                    for name, kind in HIT_FIELDS:
                        self.assertIsInstance(hit[name], kind, name)
                        self.assertNotIsInstance(hit[name], bool if kind is int else ())
                    self.assertTrue(all(isinstance(term, str) for term in hit["matched_terms"]))
                    self.assertIn(hit["match_quality"], ("strong", "weak"))


if __name__ == "__main__":
    unittest.main()
