"""MCP skill_search applies the CLI's no-match gate: an off-topic query gets an empty list, never an error."""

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
from test_mcp_german_search import HIT_FIELDS, RESULT_KEYS, RESULT_TYPES  # noqa: E402


class McpNoMatchTests(unittest.TestCase):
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

    def test_an_off_topic_query_gets_an_empty_list_and_the_no_match_guidance(self):
        for query in ("how to bake sourdough bread", "wie wird das wetter morgen", "Rezept für Pfannkuchen"):
            with self.subTest(query=query):
                result = self.search(query)
                self.assertEqual(result["skills"], [])
                self.assertEqual(result["total"], 0)
                self.assertIsNone(result["next_offset"])
                self.assertIs(result["confident"], False)
                self.assertIn("match_hint", result)
                self.assertIn("guidance", result)

    def test_positives_and_short_keywords_still_hit(self):
        for query, expected in (("ssrf", "prevent-server-side-request-forgery"), ("retry", "set-grpc-deadlines-and-retries"),
                                ("idempotent", "design-idempotency-keys"), ("caching", "design-cache-invalidation"),
                                ("one-way-hash", "store-and-verify-passwords"),
                                ("Merge Konflikte lösen", "resolve-git-merge-conflicts-safely"),
                                ("cross site scriptng", "prevent-cross-site-scripting"),
                                ("Datenwettlauf erkennen Go", "detect-data-races"),
                                ("Rückwärtskompatible API Versionierung", "evolve-api-contracts"),
                                ("Cache Invalidierung Strategie", "design-cache-invalidation")):
            with self.subTest(query=query):
                ids = [hit["id"] for hit in self.search(query, limit=3)["skills"]]
                self.assertIn(expected, ids)

    def test_the_result_schema_is_unchanged_for_hits_and_for_no_match(self):
        hit_result = self.search("Docker Image verkleinern")
        self.assertEqual(list(hit_result)[: len(RESULT_KEYS)], RESULT_KEYS)
        for key, kind in RESULT_TYPES.items():
            self.assertIsInstance(hit_result[key], kind)
        self.assertEqual([name for name, _ in HIT_FIELDS], [k for k in hit_result["skills"][0]][: len(HIT_FIELDS)])
        empty = self.search("how to bake sourdough bread")
        self.assertEqual(list(empty)[: len(RESULT_KEYS)], RESULT_KEYS)
        for key, kind in RESULT_TYPES.items():
            self.assertIsInstance(empty[key], kind)

    def test_the_tag_filter_still_applies_before_the_gate(self):
        result = self.search("ssrf", tags=["security"])
        self.assertTrue(result["skills"])
        self.assertEqual(self.search("how to bake sourdough bread", tags=["security"])["skills"], [])


if __name__ == "__main__":
    unittest.main()


class VariantSignalTests(unittest.TestCase):
    def test_a_variant_family_signal_keeps_the_hits_and_the_variants_note(self):
        from poneglyph import library
        root = Path(__file__).resolve().parent / "fixtures" / "variant-catalog"
        found = library.call("search", {"query": "present the data results", "limit": 100},
                             lambda: library.load_skill_catalog([root]))
        self.assertTrue(found["skills"])
        self.assertIn("variants", found)

    def test_an_empty_result_has_no_variants_note_and_is_no_error(self):
        from poneglyph import library
        root = Path(__file__).resolve().parent / "fixtures" / "variant-catalog"
        found = library.call("search", {"query": "zzqxjv", "limit": 100},
                             lambda: library.load_skill_catalog([root]))
        self.assertEqual(found["skills"], [])
        self.assertNotIn("variants", found)
