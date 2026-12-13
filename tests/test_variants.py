"""Variant-aware search (docs/variants.md) over tests/fixtures/variant-catalog.

The fixture holds example skills with variant metadata for six families (UI visual style,
writing tone, marketing channel, data output, code paradigm, framework), a few generic skills
without a variant and unrelated skills for the negatives.
"""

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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from poneglyph import library, lint  # noqa: E402
from poneglyph.cli import main  # noqa: E402
from poneglyph.index import load_index  # noqa: E402
from poneglyph.mcp.skill_tools import tool_definitions  # noqa: E402
from poneglyph.variants import Variant, canonical, detect, rerank, variant_from, vocabulary  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "variant-catalog"
PLAIN = ROOT / "tests" / "fixtures" / "search-catalog"

# English queries: (query, expected first hit, expected selected variant of the family)
VARIANT_QUERIES = [
    ("minimalist landing page", "design-ui-minimal", "minimal-swiss"),
    ("clean minimal ui for a todo app", "design-ui-minimal", "minimal-swiss"),
    ("brutalist portfolio website", "design-ui-brutalism", "brutalism"),
    ("neo brutalism landing page", "design-ui-brutalism", "brutalism"),
    ("glassmorphism login card", "design-ui-glassmorphism", "glassmorphism"),
    ("frosted glass navigation bar", "design-ui-glassmorphism", "glassmorphism"),
    ("landing page with glass blur effect", "design-ui-glassmorphism", "glassmorphism"),
    ("editorial blog layout", "design-ui-editorial", "editorial"),
    ("magazine style landing page", "design-ui-editorial", "editorial"),
    ("admin panel design for a shop", "design-ui-dashboard", "dashboard-data-dense"),
    ("playful landing page for a kids app", "design-ui-playful", "playful"),
    ("luxury hotel website design", "design-ui-luxury", "luxury"),
    ("premium elegant landing page", "design-ui-luxury", "luxury"),
    ("retro 80s landing page", "design-ui-retro", "retro"),
    ("vintage website design", "design-ui-retro", "retro"),
    ("formal email to a customer", "write-formal-text", "formal"),
    ("write a formal letter declining an offer", "write-formal-text", "formal"),
    ("casual email to the team", "write-casual-text", "casual"),
    ("rewrite this text in a conversational tone", "write-casual-text", "casual"),
    ("marketing copy for a product launch", "write-marketing-copy", "marketing"),
    ("write persuasive sales copy", "write-marketing-copy", "marketing"),
    ("technical documentation for the API", "write-technical-docs", "technical"),
    ("write a README in a technical tone", "write-technical-docs", "technical"),
    ("LinkedIn post about our launch", "post-on-linkedin", "linkedin"),
    ("write a post for linkedin", "post-on-linkedin", "linkedin"),
    ("tweet about the launch", "post-on-x", "x"),
    ("X thread announcing the release", "post-on-x", "x"),
    ("post on X about our new feature", "post-on-x", "x"),
    ("monthly newsletter for subscribers", "write-newsletters", "newsletter"),
    ("write the email newsletter", "write-newsletters", "newsletter"),
    ("monthly sales report from the data", "build-data-report", "report"),
    ("summarize the survey data in a report", "build-data-report", "report"),
    ("live dashboard for sales metrics", "build-data-dashboard", "dashboard"),
    ("grafana dashboard for our data", "build-data-dashboard", "dashboard"),
    ("refactor this module to functional style with pure functions", "write-functional-code", "functional"),
    ("functional programming approach for the parser", "write-functional-code", "functional"),
    ("object oriented design for the billing module", "write-object-oriented-code", "oop"),
    ("refactor the code to classes with inheritance", "write-object-oriented-code", "oop"),
    ("build a signup form in react", "build-forms-react", "react"),
    ("vue form validation", "build-forms-vue", "vue"),
    ("svelte signup form", "build-forms-svelte", "svelte"),
    ("build a rest api with django", "build-rest-api-django", "django"),
]
# German queries (the fleet index folds and stems German; the MCP catalog expects English terms)
GERMAN_QUERIES = [
    ("schlichte minimalistische Webseite", "design-ui-minimal", "minimal-swiss"),
    ("Webseite im Brutalismus Stil", "design-ui-brutalism", "brutalism"),
    ("formellen Brief an einen Kunden schreiben", "write-formal-text", "formal"),
    ("lockere Nachricht ans Team schreiben", "write-casual-text", "casual"),
]
# A family is implied but no variant named: the default (or best) variant and the alternatives.
AMBIGUOUS_QUERIES = [
    ("design a landing page ui", "ui-visual-style", "design-ui-minimal", 7),
    ("post about our launch on social media", "marketing-channel", "post-on-linkedin", 2),
    ("present the data results", "data-output", "build-data-report", 1),
    ("build a form for the frontend", "framework", "build-forms-react", 4),
]
# No variant may be selected, and the first hit is the plain answer.
NEGATIVE_QUERIES = [
    ("hash passwords with argon2", "hash-passwords"),
    ("retry with backoff", "retry-with-backoff"),
    ("write a bug report", "write-bug-reports"),
    ("write clear text", "write-clear-text"),
]


def catalog_search(query: str, context: str | None = None) -> dict:
    arguments = {"query": query, "limit": 100}
    if context is not None:
        arguments["context"] = context
    return library.call("search", arguments, lambda: library.load_skill_catalog([FIXTURE]))


def note_of(payload: dict, family: str) -> dict | None:
    return next((note for note in payload.get("variants", []) if note["family"] == family), None)


class VocabularyTests(unittest.TestCase):
    def test_metadata_keys(self):
        self.assertEqual(variant_from({"variant-family": "ui-visual-style", "variant": "retro"}),
                         Variant("ui-visual-style", "retro", False))
        self.assertTrue(variant_from({"variant-family": "a", "variant": "b", "variant-default": "true"}).default)
        for metadata in ({}, {"variant": "retro"}, {"variant-family": "UI", "variant": "x"}, None, "x"):
            self.assertIsNone(variant_from(metadata))

    def test_aliases_resolve_to_the_vocabulary_name(self):
        self.assertEqual(canonical("ui-visual-style", "minimal"), "minimal-swiss")
        self.assertEqual(canonical("ui-visual-style", "material-3"), "material")
        self.assertIsNone(canonical("ui-visual-style", "cyberpunk"))

    def test_every_family_has_variants_with_strong_signals(self):
        for family, spec in vocabulary().items():
            with self.subTest(family=family):
                self.assertTrue(spec["variants"])
                for name, lists in spec["variants"].items():
                    self.assertTrue(lists["strong"], name)

    def test_strong_weak_and_not_signals(self):
        self.assertEqual(detect("glassmorphism")["ui-visual-style"].variants, ("glassmorphism",))
        self.assertNotIn("ui-visual-style", detect("glass of water"))  # weak word without a cue
        self.assertEqual(detect("glass card for the landing page")["ui-visual-style"].variants, ("glassmorphism",))
        self.assertEqual(detect("write a bug report").get("data-output"), None)
        self.assertEqual(detect("functional requirements for the login code").get("code-paradigm"), None)
        self.assertEqual(detect("Glasmorphismus für die Webseite")["ui-visual-style"].variants, ("glassmorphism",))

    def test_added_channel_and_output_variants_are_known(self):
        expected = {"marketing-channel": ("landing-page", "cold-outreach"),
                    "data-output": ("executive-summary", "meeting-minutes", "research-brief")}
        for family, names in expected.items():
            for name in names:
                with self.subTest(family=family, variant=name):
                    self.assertIn(name, vocabulary()[family]["variants"])
                    self.assertEqual(canonical(family, name), name)
                    self.assertEqual(variant_from({"variant-family": family, "variant": name}),
                                     Variant(family, name, False))

    def test_added_channel_and_output_variants_are_detected(self):
        cases = [
            ("write the landing page copy", "marketing-channel", "landing-page"),
            ("Landingpage-Text fuer ein neues Produkt", "marketing-channel", "landing-page"),
            ("cold outreach email to prospects", "marketing-channel", "cold-outreach"),
            ("Kaltakquise per E-Mail", "marketing-channel", "cold-outreach"),
            ("executive summary of the quarterly results", "data-output", "executive-summary"),
            ("write the meeting minutes", "data-output", "meeting-minutes"),
            ("Sitzungsprotokoll schreiben", "data-output", "meeting-minutes"),
            ("prepare a research brief on the market", "data-output", "research-brief"),
        ]
        for query, family, name in cases:
            with self.subTest(query=query):
                self.assertIn(name, detect(query)[family].variants)

    def test_plain_landing_page_design_names_no_channel(self):
        # "landing page" alone is a UI cue, not the landing-page copy channel
        signal = detect("design a landing page ui").get("marketing-channel")
        self.assertTrue(signal is None or "landing-page" not in signal.variants)

    def test_query_wins_over_context(self):
        signal = detect("vue signup form", "package.json react react-dom")["framework"]
        self.assertEqual((signal.variants, signal.source), (("vue",), "query"))
        signal = detect("signup form", "package.json react react-dom")["framework"]
        self.assertEqual((signal.variants, signal.source), (("react",), "context"))

    def test_rerank_leaves_hits_without_variants_alone(self):
        hits = [{"id": "a", "score": 10}, {"id": "b", "score": 5}]
        self.assertEqual(rerank(hits, [("a", None), ("b", None)], "glassmorphism"), (hits, []))


class CatalogVariantTests(unittest.TestCase):
    def test_named_variants_win(self):
        for query, expected, selected in VARIANT_QUERIES:
            with self.subTest(query=query):
                found = catalog_search(query)
                self.assertEqual(found["skills"][0]["id"], expected)
                family = found["skills"][0]["variant"]["family"]
                note = note_of(found, family)
                self.assertEqual((note["selected"], note["pick"]["id"]), (selected, expected))
                self.assertNotIn(expected, [alt["id"] for alt in note["alternatives"]])

    def test_scores_stay_sorted(self):
        for query, _, _ in VARIANT_QUERIES[:10]:
            scores = [hit["score"] for hit in catalog_search(query)["skills"]]
            self.assertEqual(scores, sorted(scores, reverse=True))

    def test_context_picks_the_framework(self):
        found = catalog_search("build a signup form", context="package.json: react, react-dom, vite")
        self.assertEqual(found["skills"][0]["id"], "build-forms-react")
        self.assertEqual(note_of(found, "framework")["source"], "context")
        found = catalog_search("build a rest api", context="pyproject.toml dependencies: fastapi, uvicorn")
        self.assertEqual(found["skills"][0]["id"], "build-rest-api-fastapi")

    def test_ambiguous_queries_get_the_default_and_alternatives(self):
        for query, family, pick, alternatives in AMBIGUOUS_QUERIES:
            with self.subTest(query=query):
                found = catalog_search(query)
                note = note_of(found, family)
                self.assertIsNone(note["selected"])
                self.assertEqual(note["pick"]["id"], pick)
                self.assertEqual(len(note["alternatives"]), alternatives)
                family_hits = [hit["id"] for hit in found["skills"] if hit.get("variant", {}).get("family") == family]
                self.assertEqual(family_hits[0], pick)

    def test_default_ranks_first_in_its_family(self):
        note = note_of(catalog_search("design a landing page ui"), "ui-visual-style")
        self.assertEqual(note["default"], {"id": "design-ui-minimal", "variant": "minimal"})

    def test_unavailable_variant_falls_back(self):
        note = note_of(catalog_search("angular signup form"), "framework")
        self.assertEqual((note["selected"], note["requested"], note["default"]), (None, ["angular"], None))
        self.assertEqual(note["pick"]["id"], "build-forms-react")

    def test_negatives_select_no_variant(self):
        for query, expected in NEGATIVE_QUERIES:
            with self.subTest(query=query):
                found = catalog_search(query)
                self.assertEqual(found["skills"][0]["id"], expected)
                self.assertNotIn("variants", found)
        for query in ("minimal reproducible example for a crash", "functional requirements for the login"):
            with self.subTest(query=query):
                self.assertTrue(all(note["selected"] is None for note in catalog_search(query).get("variants", [])))

    def test_catalogs_without_variants_are_unchanged(self):
        catalog = library.load_skill_catalog([PLAIN])
        for query in ("design a website", "glassmorphism login card", "retry with backoff", "dashboard"):
            with self.subTest(query=query):
                found = catalog.browse(query=query, context="react")
                self.assertNotIn("variants", found)
                self.assertTrue(all("variant" not in hit for hit in found["skills"]))

    def test_context_argument(self):
        schema = {tool["name"]: tool["input_schema"] for tool in tool_definitions()}["skill_search"]
        self.assertEqual(schema["properties"]["context"]["maxLength"], library.MAX_CONTEXT)
        self.assertNotIn("context", schema["required"])
        with self.assertRaises(library.SkillError):
            catalog_search("signup form", context="x" * (library.MAX_CONTEXT + 1))
        with self.assertRaises(library.SkillError):
            library.call("list", {"context": "react"}, lambda: library.load_skill_catalog([FIXTURE]))


class FleetVariantTests(unittest.TestCase):
    """The CLI search path over the fixture only (the bundled library is left out)."""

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

    def test_named_variants_win_in_english_and_german(self):
        for query, expected, selected in VARIANT_QUERIES + GERMAN_QUERIES:
            with self.subTest(query=query):
                hits, notes = self.index.search_variants(query)
                self.assertEqual(hits[0]["id"], expected)
                self.assertIn(selected, [note["selected"] for note in notes])

    def test_ambiguous_and_negative_queries(self):
        hits, notes = self.index.search_variants("design a landing page ui")
        note = next(n for n in notes if n["family"] == "ui-visual-style")
        self.assertEqual((note["selected"], note["pick"]["id"].split("/")[-1]), (None, "design-ui-minimal"))
        for query, expected in NEGATIVE_QUERIES:
            with self.subTest(query=query):
                hits, notes = self.index.search_variants(query)
                self.assertEqual(hits[0]["id"], expected)
                self.assertEqual(notes, [])

    def test_cli_prints_the_variant_line_and_reads_context_files(self):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["search", "--source", str(FIXTURE), "glassmorphism", "login", "card"])
        self.assertIn("Variant (ui-visual-style): glassmorphism, from the query", out.getvalue())
        self.assertIn("Alternatives: brutalism", out.getvalue())
        project = Path(tempfile.mkdtemp()) / "package.json"
        project.write_text('{"dependencies": {"react": "^19", "react-dom": "^19"}}', encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out):
            main(["search", "--source", str(FIXTURE), "--context-file", str(project), "--json", "build", "a", "signup", "form"])
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["results"][0]["id"], "build-forms-react")
        self.assertEqual(payload["results"][0]["variant"], {"family": "framework", "name": "react", "default": False})
        self.assertEqual(payload["variants"][0]["source"], "context")

    def test_cli_skills_search_passes_context(self):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["skills", "search", "--root", str(FIXTURE), "--context", "fastapi service", "build a rest api"])
        self.assertEqual(json.loads(out.getvalue())["skills"][0]["id"], "build-rest-api-fastapi")


def write_skill(root: Path, name: str, extra: str) -> Path:
    folder = root / name
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(
        f'---\nname: {name}\ndescription: "A skill used to test the variant lint rules."\nmetadata:\n'
        f'  version: "1.0.0"\n{extra}---\n\n# Test\n\nBody.\n', encoding="utf-8")
    return folder


class VariantLintTests(unittest.TestCase):
    def rules(self, extra: str) -> list[str]:
        root = Path(tempfile.mkdtemp())
        return [f["rule"] for f in lint.lint_skill(write_skill(root, "test-skill", extra))["findings"]]

    def test_fixture_catalog_is_clean_in_strict_mode(self):
        results = lint.lint_paths([FIXTURE])
        self.assertEqual(lint.exit_code(results, strict=True), 0)

    def test_shape_rules(self):
        self.assertEqual(self.rules(""), [])
        self.assertEqual(self.rules('  variant-family: "ui-visual-style"\n  variant: "retro"\n'), [])
        self.assertEqual(self.rules('  variant-family: "ui-visual-style"\n'), ["variant-incomplete"])
        self.assertEqual(self.rules('  variant-default: "true"\n'), ["variant-incomplete"])
        self.assertEqual(self.rules('  variant-family: "UI Style"\n  variant: "retro"\n'), ["variant-invalid"])
        self.assertEqual(self.rules('  variant-family: "ui-visual-style"\n  variant: "retro"\n  variant-default: "yes"\n'),
                         ["variant-invalid"])
        self.assertEqual(self.rules('  variant-family: "ui-visual-style"\n  variant: "cyberpunk"\n'), ["variant-unknown"])
        self.assertEqual(self.rules('  variant-family: "cooking"\n  variant: "vegan"\n'), ["variant-unknown"])

    def test_two_defaults_in_one_family_warn(self):
        root = Path(tempfile.mkdtemp())
        for name, variant in (("first-skill", "retro"), ("second-skill", "luxury")):
            write_skill(root, name, f'  variant-family: "ui-visual-style"\n  variant: "{variant}"\n  variant-default: "true"\n')
        results = lint.lint_paths([root])
        self.assertEqual([[f["rule"] for f in r["findings"]] for r in results],
                         [["variant-default-conflict"], ["variant-default-conflict"]])
        self.assertEqual(lint.exit_code(results, strict=True), 1)


if __name__ == "__main__":
    unittest.main()
