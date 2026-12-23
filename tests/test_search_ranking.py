"""Search ranking: stopwords, light stemming, field weights, the id/first-tag
bonus, tie-break and the body-only cutoff.

Ranking logic is pinned against the fixture catalog in tests/fixtures/search-catalog
and small temporary catalogs, so it does not depend on the bundled skills. Only a
few robust bundle anchors are smoke-tested.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.skills import BUNDLED_SKILLS, SkillError, load_skill_catalog

FIXTURE_CATALOG = Path(__file__).resolve().parent / "fixtures" / "search-catalog"

# Fixture queries and the skill that must rank first.
FIXTURE_TOP_ONE = {
    "test fails intermittently in CI": "stabilize-flaky-tests",
    "throttle API requests per client": "design-rate-limits",
    "throttling api clients": "design-rate-limits",
    "clean up the design of this page": "polish-web-interfaces",
    "make the website look polished": "polish-web-interfaces",
    "make my app look more professional": "polish-web-interfaces",
    "password hashing": "store-and-verify-passwords",
    "retry duplicate orders": "design-idempotency-keys",
    "unicode normalization": "handle-text-and-unicode",
    "http get request": "design-http-caching",
    "exactly once delivery": "design-idempotency-keys",
    "rate limit per client": "design-rate-limits",
    # Review P17: an abbreviation that is the skill's first tag.
    "ssrf": "prevent-server-side-request-forgery",
}
WEBSITE_ANCHORS = ["design-websites", "polish-web-interfaces", "build-responsive-layouts"]
# Robust bundle anchors: each query names the skill's own topic.
BUNDLE_TOP_ONE = {
    "sql injection": "prevent-sql-injection",
    "ssrf": "prevent-server-side-request-forgery",
    "password hashing": "store-and-verify-passwords",
    "keyset pagination cursor": "paginate-with-keyset-cursors",
    "flaky tests": "stabilize-flaky-tests",
    "rate limiting": "design-rate-limits",
    # Fix for 1254a84: "get" outranked the cache skill through a get-side-effects tag.
    "get request caching": "design-cache-invalidation",
    "get caching": "design-cache-invalidation",
    "cache GET responses": "design-cache-invalidation",
    # Controls for the hyphenated-compound fix: these must not move.
    "constant-time comparison": "prevent-timing-side-channels",
    "timing attack": "prevent-timing-side-channels",
    "consistent hashing": "design-consistent-hashing",
    "host header injection": "prevent-host-header-attacks",
    "graceful shutdown": "design-graceful-shutdown-and-health-checks",
    "make the website look polished": "polish-web-interfaces",
}


def top_ids(catalog, query: str, limit: int = 3) -> list[str]:
    return [hit["id"] for hit in catalog.browse(query=query, limit=limit)["skills"]]


class FixtureCatalogRankingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_skill_catalog([FIXTURE_CATALOG])
        cls.size = cls.catalog.browse()["total"]

    def test_fixture_catalog_is_valid(self):
        self.assertEqual(self.size, 16)

    def test_queries_rank_the_expected_skill_first(self):
        for query, expected in FIXTURE_TOP_ONE.items():
            with self.subTest(query=query):
                self.assertEqual(top_ids(self.catalog, query)[:1], [expected])

    def test_website_design_ranks_the_three_website_skills_on_top(self):
        self.assertEqual(top_ids(self.catalog, "website design"), WEBSITE_ANCHORS)

    def test_first_tag_abbreviation_beats_skills_that_mention_it_in_more_fields(self):
        hits = self.catalog.browse(query="ssrf")["skills"]
        self.assertEqual([hit["id"] for hit in hits], [
            "prevent-server-side-request-forgery", "deliver-and-verify-webhooks", "review-code-for-security-flaws",
        ])
        self.assertGreater(hits[0]["score"], hits[1]["score"])

    def test_domain_words_are_searchable_terms(self):
        for query, term in (("exactly once delivery", "once"), ("rate limit per client", "per")):
            with self.subTest(query=query):
                self.assertIn(term, self.catalog.browse(query=query)["skills"][0]["matched_terms"])

    def test_get_up_and_down_are_stopwords(self):
        for query in ("http get request", "clean up the design of this page", "scale up and down"):
            with self.subTest(query=query):
                for hit in self.catalog.browse(query=query, limit=100)["skills"]:
                    self.assertFalse({"get", "up", "down"} & set(hit["matched_terms"]), hit["id"])

    def test_german_function_words_do_not_match(self):
        # Before P17 this query matched handle-text-and-unicode through "und" alone.
        found = self.catalog.browse(query="Passwörter sicher speichern und prüfen")["skills"]
        self.assertEqual(found[0]["id"], "store-and-verify-passwords")
        self.assertFalse({"und"} & {term for hit in found for term in hit["matched_terms"]})
        hits = self.catalog.browse(query="Wie speichere ich Passwörter mit argon2")["skills"]
        self.assertEqual([hit["id"] for hit in hits], ["store-and-verify-passwords"])
        self.assertTrue({"argon2"} <= set(hits[0]["matched_terms"]))
        self.assertFalse({"wie", "ich", "mit"} & set(hits[0]["matched_terms"]))

    def test_multi_word_queries_match_only_part_of_the_catalog(self):
        for query in [query for query in FIXTURE_TOP_ONE if len(query.split()) > 1]:
            with self.subTest(query=query):
                self.assertLessEqual(self.catalog.browse(query=query)["total"], self.size // 2)

    def test_inflected_query_words_match_through_their_stem(self):
        # None of these query words occurs verbatim in the expected skill.
        for query, expected in (("throttled requests", "design-rate-limits"),
                                ("polishing", "polish-web-interfaces"),
                                ("retrying duplicated orders", "design-idempotency-keys")):
            with self.subTest(query=query):
                hits = self.catalog.browse(query=query)["skills"]
                self.assertEqual(hits[0]["id"], expected)
                self.assertEqual(hits[0]["matched_terms"], sorted(query.split()))

    def test_scores_are_sorted_integers(self):
        for query in FIXTURE_TOP_ONE:
            with self.subTest(query=query):
                scores = [hit["score"] for hit in self.catalog.browse(query=query, limit=100)["skills"]]
                self.assertEqual(scores, sorted(scores, reverse=True))
                self.assertTrue(all(type(score) is int for score in scores))


class BundleSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_skill_catalog([BUNDLED_SKILLS])

    def test_website_design_keeps_the_three_anchor_skills_on_top(self):
        top = top_ids(self.catalog, "website design")
        self.assertEqual(top[0], "design-websites")
        self.assertEqual(set(top), set(WEBSITE_ANCHORS))

    def test_topic_queries_rank_their_skill_first(self):
        for query, expected in BUNDLE_TOP_ONE.items():
            with self.subTest(query=query):
                self.assertEqual(top_ids(self.catalog, query)[:1], [expected])

    def test_hyphenated_compounds_with_stopword_parts_rank_their_skill_first(self):
        # Before the fix "one-way-hash" was reduced to "hash" and design-consistent-hashing
        # won through its id (128 to 119); "one-time-token" won by 2 points only.
        for query in ("one-way-hash", "one-time-token"):
            with self.subTest(query=query):
                hits = self.catalog.browse(query=query)["skills"]
                self.assertEqual(hits[0]["id"], "store-and-verify-passwords")
                self.assertIn(query, hits[0]["matched_terms"])
                self.assertGreaterEqual(hits[0]["score"], hits[1]["score"] * 1.5, hits[:2])

    def test_clean_up_the_design_keeps_prompt_injection_out_of_the_top_three(self):
        # With "up" searchable (1254a84) contain-prompt-injection-in-agents ranked third.
        top = top_ids(self.catalog, "clean up the design of this page")
        self.assertEqual(top[0], "polish-web-interfaces")
        self.assertIn("design-websites", top)
        self.assertNotIn("contain-prompt-injection-in-agents", top)


class SearchEdgeCaseTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.fixture = load_skill_catalog([FIXTURE_CATALOG])

    def test_empty_catalog(self):
        catalog = load_skill_catalog([self.root])
        for arguments in ({}, {"query": "cache"}, {"query": "the"}, {"query": "cache", "tags": ["x"]}):
            with self.subTest(arguments=arguments):
                page = catalog.browse(**arguments)
                self.assertEqual((page["skills"], page["total"], page["next_offset"]), ([], 0, None))

    def test_single_skill_catalog(self):
        write_fixture(self.root, "only-skill", description="Rotate keys.", body="A quokka appears.")
        catalog = load_skill_catalog([self.root])
        self.assertEqual(top_ids(catalog, "rotate"), ["only-skill"])
        # The cutoff is relative to the best hit, so a lone body-only hit stays.
        self.assertEqual(top_ids(catalog, "quokka wombat"), ["only-skill"])
        self.assertEqual(catalog.browse(query="unrelated")["total"], 0)
        page = catalog.browse(query="rotate", limit=1, offset=1)
        self.assertEqual((page["skills"], page["total"], page["next_offset"]), ([], 1, None))

    def test_unicode_queries_match_casefolded_words(self):
        for query in ("Größe", "GRÖSSE", "straße STRASSE", "🔥 unicode", "unicode\u200bnormalization"):
            with self.subTest(query=query):
                self.assertEqual(top_ids(self.fixture, query)[:1], ["handle-text-and-unicode"])

    def test_unusual_queries_never_crash_and_are_deterministic(self):
        queries = ["naïve café", "缓存 失效", "Привет мир", "١٢٣ ٤٥٦", "e\u0301", "a" * 1000,
                   " ".join(["cache"] * 166), "ssrf " * 199 + "ssrf", "C:\\path\\to\\file.txt",
                   "<script>alert(1)</script>", "x" + "\u0000" + "y"]
        for query in queries:
            with self.subTest(query=query[:40]):
                first = self.fixture.browse(query=query, limit=100)
                self.assertEqual(first, self.fixture.browse(query=query, limit=100))
                self.assertEqual(first, load_skill_catalog([FIXTURE_CATALOG]).browse(query=query, limit=100))

    def test_queries_without_words_or_too_long_are_rejected(self):
        for query in ("?!…", "🔥", "---", "\u200b", " ", "a" * 1001):
            with self.subTest(query=query[:20]):
                with self.assertRaises(SkillError):
                    self.fixture.browse(query=query)

    def test_large_catalog_preserves_rare_vs_common_idf_contrast(self):
        from poneglyph.search import Document, Ranker, query_terms
        docs = [
            Document(id="specific-target", tags=("raretopic", "layout"),
                     description="Build raretopic layouts.", example="Build a raretopic page."),
            Document(id="commontopic-generic", tags=("commontopic", "api"),
                     description="Commontopic for keys.", example="Commontopic keys.", body="commontopic"),
        ]
        for i in range(119):
            docs.append(Document(id=f"other-common-{i}", tags=("misc", "commontopic"), description="Commontopic item."))
        for i in range(12):
            docs.append(Document(id=f"other-rare-{i}", tags=("misc", "raretopic"), description="Raretopic item."))
        for i in range(1400):
            docs.append(Document(id=f"unrelated-domain-{i}", tags=(f"domain{i}",), description=f"Unrelated topic {i}."))
        ranker = Ranker(docs)
        hits = ranker.rank(query_terms("raretopic commontopic"))
        self.assertEqual(hits[0].id, "specific-target")



DETERMINISM_SCRIPT = """
import json, sys
from poneglyph.skills import load_skill_catalog
results = {}
for root in sys.argv[1:]:
    catalog = load_skill_catalog([root])
    for query in ("ssrf", "hashed", "website design", "clean up the design of this page",
                  "retry duplicate orders", "the how", "http get request", "exactly once delivery",
                  "scale up and down"):
        page = catalog.browse(query=query, limit=100)
        results[root + "|" + query] = [(hit["id"], hit["score"], hit["matched_terms"]) for hit in page["skills"]]
print(json.dumps(results, sort_keys=True))
"""


class DeterminismAcrossProcessesTests(unittest.TestCase):
    def test_results_do_not_depend_on_the_hash_seed(self):
        source = str(Path(__file__).resolve().parents[1] / "src")
        outputs = set()
        for seed in ("0", "1", "4242", "987654321"):
            environment = dict(os.environ, PYTHONHASHSEED=seed, PYTHONPATH=source, PYTHONDONTWRITEBYTECODE="1")
            completed = subprocess.run(
                [sys.executable, "-c", DETERMINISM_SCRIPT, str(FIXTURE_CATALOG), str(BUNDLED_SKILLS)],
                capture_output=True, text=True, encoding="utf-8", env=environment, timeout=120, check=True,
            )
            outputs.add(completed.stdout)
        self.assertEqual(len(outputs), 1)
        self.assertTrue(json.loads(outputs.pop()))


class StemmingAndStopwordTests(unittest.TestCase):
    def test_inflections_share_a_stem(self):
        from poneglyph.search import stem as _stem

        groups = [
            ("polish", "polished", "polishes", "polishing"),
            ("look", "looks", "looked", "looking"),
            ("request", "requests", "requested"),
            ("throttle", "throttled", "throttles", "throttling"),
            ("retry", "retries", "retried"),
            ("cache", "caches", "cached", "caching"),
            ("hash", "hashes", "hashed", "hashing"),
            ("test", "tests", "tested", "testing"),
            ("stop", "stopped", "stopping"),
            ("timezone", "timezones"),
            ("intermittent", "intermittently"),
        ]
        for group in groups:
            with self.subTest(group=group):
                self.assertEqual({_stem(word) for word in group}, {_stem(group[0])})

    def test_stemming_leaves_unrelated_and_short_words_apart(self):
        from poneglyph.search import stem as _stem

        for word in ("app", "api", "css", "ci", "429", "utf8", "string", "status", "class", "bus"):
            with self.subTest(word=word):
                self.assertEqual(_stem(word), word)
        for left, right in (("app", "apply"), ("class", "clas"), ("install", "instal"), ("sing", "s")):
            with self.subTest(pair=(left, right)):
                self.assertNotEqual(_stem(left), _stem(right))

    def test_stemming_is_a_fixed_table(self):
        from poneglyph.search import stem as _stem

        expected = {
            "polished": "polish", "looks": "look", "requests": "request", "throttling": "throttl",
            "throttle": "throttl", "retries": "retry", "classes": "class", "boxes": "box",
            "padding": "pad", "installed": "install", "speed": "speed", "really": "real",
            "deliveries": "delivery", "string": "string", "invalidation": "invalidation",
        }
        self.assertEqual({word: _stem(word) for word in expected}, expected)

    def test_stopwords_are_dropped_from_query_terms(self):
        from poneglyph.search import content_terms as _terms, tokens as _tokens

        self.assertEqual(
            _terms(_tokens("How do I make my app look more professional?")),
            {"app": "app", "look": "look", "professional": "professional"},
        )
        self.assertEqual(_terms(_tokens("clean up the design of this page")),
                         {"clean": "clean", "design": "design", "page": "page"})
        self.assertEqual(_terms(_tokens("HTTP GET once per client, scale up and down")),
                         {"http": "http", "once": "once", "per": "per", "client": "client", "scale": "scal"})
        self.assertEqual(_terms(_tokens("Wie kann ich meine Passwörter mit Argon2 und Salz speichern?")),
                         {"passwörter": "passwörter", "argon2": "argon2", "salz": "salz", "speichern": "speichern"})
        # P18: the ASCII spelling of "für" is a stopword as well.
        self.assertEqual(_terms(_tokens("Salz fuer Passwoerter")), _terms(_tokens("Salz Passwoerter")))
        self.assertNotIn("fuer", _terms(_tokens("Salz fuer Passwoerter")))
        # "one" stays a stopword: it occurs in almost every skill (P18 measurement).
        self.assertEqual(_terms(_tokens("one-time token")), {"time": "time", "token": "token"})

    def test_hyphenated_compounds_with_a_stopword_part_are_kept_whole(self):
        from poneglyph.search import compounds as _compounds

        self.assertEqual(_compounds("One-Way-Hash for one-time-tokens"),
                         {"one-way-hash": "one way hash", "one-time-tokens": "one time token"})
        self.assertEqual(_compounds("how-to, read-only"), {"how-to": "how to", "read-only": "read only"})
        # Compounds without a stopword keep all their parts as terms already.
        self.assertEqual(_compounds("constant-time comparison, rate-limit"), {})
        self.assertEqual(_compounds("one way hash"), {})
        self.assertEqual(_compounds("--- one- -way"), {})
        self.assertEqual(_compounds("snake_case-of"), {"case-of": "case of"})


def write_fixture(root: Path, name: str, *, description: str, tags: str = "fixture",
                  example: str = "Run the fixture.", body: str = "Fixture instructions.") -> None:
    directory = root / name
    directory.mkdir()
    (directory / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\nmetadata:\n"
        f'  version: "1.0.0"\n  tags: "{tags}"\n  example-task: "{example}"\n---\n\n# {name}\n\n{body}\n',
        encoding="utf-8",
    )


class FixtureRankingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def ids(self, query: str) -> list[str]:
        return [hit["id"] for hit in load_skill_catalog([self.root]).browse(query=query, limit=100)["skills"]]

    def test_exact_match_counts_slightly_more_than_a_stem_match(self):
        write_fixture(self.root, "exact-skill", description="Make it polished.")
        write_fixture(self.root, "stem-skill", description="Make it polish.")
        hits = load_skill_catalog([self.root]).browse(query="polished")["skills"]
        self.assertEqual([hit["id"] for hit in hits], ["exact-skill", "stem-skill"])
        self.assertGreater(hits[0]["score"], hits[1]["score"])
        self.assertLess(hits[0]["score"], hits[1]["score"] * 1.5)

    def test_get_does_not_lift_a_get_side_effects_tag_above_the_cache_skill(self):
        # Fix for 1254a84: "get" was searchable and matched the tag and the prose.
        write_fixture(self.root, "invalidate-caches", description="Keep cached data fresh and invalidate stale cache entries.",
                      tags="caching, cache-invalidation", example="Every request shows stale prices after an update; fix the caching.")
        write_fixture(self.root, "stop-request-forgery", description="Reject forged cross-site requests that change state.",
                      tags="csrf, get-side-effects, request-forgery",
                      example="A GET request deletes the account; block forged requests.",
                      body="Never change state on GET. Check the origin of every request.")
        self.assertEqual(self.ids("get request caching"), ["invalidate-caches", "stop-request-forgery"])
        self.assertEqual(self.ids("get caching"), ["invalidate-caches"])
        self.assertEqual(self.ids("cache GET responses"), ["invalidate-caches"])

    def test_up_does_not_lift_prose_with_phrasal_verbs_into_clean_up_results(self):
        # Fix for 1254a84: "up" matched "set up", "back up" and "follow up".
        write_fixture(self.root, "polish-pages", description="Polish a page so its design looks clean and consistent.",
                      tags="polish, clean-up, design")
        write_fixture(self.root, "contain-agents", description="Design agents that pick up untrusted page text without obeying it.",
                      tags="agents, prompt-injection", example="Set up a sandbox, back up the logs and follow up on alerts.",
                      body="Keep it up to date; look up every tool call.")
        write_fixture(self.root, "build-websites", description="Design and build a website page by page.",
                      tags="website, design, landing-page")
        self.assertEqual(self.ids("clean up the design of this page"), ["polish-pages", "build-websites", "contain-agents"])

    def test_metadata_outweighs_the_body(self):
        write_fixture(self.root, "body-skill", description="Unrelated work.", body="Handle quokka data.")
        write_fixture(self.root, "zeta-skill", description="Handle quokka data.")
        self.assertEqual(self.ids("quokka"), ["zeta-skill", "body-skill"])

    def test_equal_scores_prefer_coverage_in_id_tags_or_description_before_the_id(self):
        # alpha and beta each occur in the metadata of two skills, so both are
        # equally rare. aaa-skill scores 4x5 (example) + 1x5 (body) = 25 per
        # rarity unit, the others 5x5 = 25 from their description; aaa-skill
        # covers no term in id, tags or description, so it ranks last.
        write_fixture(self.root, "aaa-skill", description="Unrelated work.",
                      example="Alpha run.", body="Beta notes.")
        write_fixture(self.root, "zzz-skill", description="Alpha.")
        write_fixture(self.root, "mmm-skill", description="Beta.")
        write_fixture(self.root, "nnn-skill", description="Beta.")
        hits = load_skill_catalog([self.root]).browse(query="alpha beta")["skills"]
        self.assertEqual(len({hit["score"] for hit in hits}), 1, hits)
        self.assertEqual([hit["id"] for hit in hits], ["mmm-skill", "nnn-skill", "zzz-skill", "aaa-skill"])

    def test_body_only_hits_are_cut_from_multi_term_queries_only(self):
        write_fixture(self.root, "strong-skill", description="Rotate quokka wombat keys.")
        write_fixture(self.root, "weak-skill", description="Unrelated work.", body="A quokka appears.")
        self.assertEqual(self.ids("quokka wombat"), ["strong-skill"])
        self.assertEqual(self.ids("quokka"), ["strong-skill", "weak-skill"])

    def test_a_hyphenated_compound_counts_as_a_whole_term(self):
        write_fixture(self.root, "spread-hash-rings", description="Spread keys over a hash ring.",
                      tags="hash, hash-ring")
        write_fixture(self.root, "store-tokens", description="Store reset tokens under a one-way hash.",
                      tags="tokens, one-way-hash")
        write_fixture(self.root, "pick-names", description="Pick one name, find a way out and hash it.",
                      tags="pick-one, way-out, hash")
        for query in ("one-way-hash", "one-way hash"):
            with self.subTest(query=query):
                hits = load_skill_catalog([self.root]).browse(query=query)["skills"]
                self.assertEqual(hits[0]["id"], "store-tokens")
                # The phrase never spans two tags or two parts of a sentence.
                pick = next(hit for hit in hits if hit["id"] == "pick-names")
                self.assertEqual(pick["matched_terms"], ["hash"])
        self.assertEqual(self.ids("one way hash")[0], "spread-hash-rings")

    def test_a_query_of_only_stopwords_falls_back_to_matching_them(self):
        write_fixture(self.root, "how-skill", description="How to rotate keys.")
        write_fixture(self.root, "other-skill", description="Rotate keys.")
        self.assertEqual(self.ids("how to"), ["how-skill"])
        # "the" occurs in both example tasks; "how" only in how-skill.
        self.assertEqual(self.ids("the how"), ["how-skill", "other-skill"])
        # A compound made only of stopwords falls back the same way.
        self.assertEqual(self.ids("how-to"), self.ids("how to"))


if __name__ == "__main__":
    unittest.main()
