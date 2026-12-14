"""A query that spells an entry's exact identifier gets that entry first, ahead of its family default."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from poneglyph import library  # noqa: E402
from poneglyph.index import load_index  # noqa: E402
from poneglyph.variants import Variant, literal_key, variant_from  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "variant-catalog"


def variant_ids() -> list[str]:
    catalog = library.load_skill_catalog([FIXTURE])
    return sorted(skill.id for skill in catalog._skills.values()
                  if (v := variant_from(skill.metadata)) is not None and not v.default)


def mcp_search(query: str, context: str | None = None) -> dict:
    arguments = {"query": query, "limit": 10}
    if context is not None:
        arguments["context"] = context
    return library.call("search", arguments, lambda: library.load_skill_catalog([FIXTURE]))


class LiteralKeyTests(unittest.TestCase):
    def test_full_key_unique_id_and_ambiguous_id(self):
        style = Variant("ui-visual-style", "minimal", True)
        catalog = [("team/render-cards", style), ("team/render-panels", style), ("a/shared", None), ("b/shared", None)]
        self.assertEqual(literal_key(catalog, "team/render-cards"), "team/render-cards")
        self.assertEqual(literal_key(catalog, " Render-Cards "), "team/render-cards")
        self.assertIsNone(literal_key(catalog, "shared"))  # two entries share the id
        self.assertEqual(literal_key(catalog, "b/shared"), "b/shared")
        self.assertIsNone(literal_key(catalog, "render cards"))


class McpLiteralTests(unittest.TestCase):
    def test_every_non_default_variant_id_ranks_first(self):
        for skill_id in variant_ids():
            with self.subTest(id=skill_id):
                self.assertEqual(mcp_search(skill_id)["skills"][0]["id"], skill_id)

    def test_conflicting_context_does_not_outrank_the_exact_id(self):
        found = mcp_search("build-forms-vue", context="package.json: react, react-dom, vite")
        self.assertEqual(found["skills"][0]["id"], "build-forms-vue")
        scores = [hit["score"] for hit in found["skills"]]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_a_family_query_still_promotes_the_default(self):
        found = mcp_search("design a landing page ui")
        note = next(n for n in found["variants"] if n["family"] == "ui-visual-style")
        self.assertEqual(note["pick"]["id"], "design-ui-minimal")


class IndexLiteralTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        config = Path(temporary.name) / "sources.json"
        config.write_text('{"sources": []}', encoding="utf-8")
        env = patch.dict(os.environ, {"PONEGLYPH_VAR": temporary.name, "PONEGLYPH_CONFIG": str(config),
                                      "PONEGLYPH_CONFIG_DIR": str(Path(temporary.name) / "none"),
                                      "PONEGLYPH_EXTRA_SOURCES": ""})
        env.start()
        self.addCleanup(env.stop)
        self.index = load_index([str(FIXTURE)])

    def test_every_non_default_variant_id_and_key_ranks_first(self):
        for skill_id in variant_ids():
            with self.subTest(id=skill_id):
                hits, notes = self.index.search_variants(skill_id)
                self.assertEqual(hits[0]["id"], skill_id)
                key = hits[0]["key"]
                self.assertEqual(self.index.search_variants(key)[0][0]["key"], key)
                picks = [n["pick"]["id"] for n in notes if n["pick"]]
                self.assertTrue(all(pick.split("/")[-1] == skill_id for pick in picks[:1]), notes)


if __name__ == "__main__":
    unittest.main()
