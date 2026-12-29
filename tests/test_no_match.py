"""The no-match gate: a coincidental word overlap is reported as "No matching skill found"."""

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

from poneglyph.cli import main  # noqa: E402
from poneglyph.index_search import ANSWER_MIN, GATE_MIN_ENTRIES, IndexRanker, Lexicon, stem, synonym_words  # noqa: E402
from poneglyph.index import NO_MATCH_MESSAGE, load_index  # noqa: E402

TOPICS = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel", "india", "juliet"]


def corpus(count: int = 40) -> list[dict]:
    entries = []
    for number in range(count):
        topic = TOPICS[number % len(TOPICS)]
        entries.append({
            "id": f"handle-{topic}-{number}", "key": f"library/handle-{topic}-{number}", "kind": "skill",
            "source": "library", "title": f"Handle {topic} {number}", "description": f"Use this to handle {topic} data safely.",
            "tags": [topic], "categories": ["library"], "body": "", "example_task": None, "synonyms": [],
        })
    entries.append({
        "id": "write-crash-safe-files", "key": "library/write-crash-safe-files", "kind": "skill", "source": "library",
        "title": "Write crash safe files", "description": "Make files that a program saves survive crashes.",
        "tags": ["files", "durability"], "categories": ["library"], "body": "", "example_task": None,
        "synonyms": [],
    })
    return entries


def ranker(lexicon: Lexicon | None = None, entries: list[dict] | None = None) -> IndexRanker:
    lexicon = lexicon or Lexicon()
    entries = entries if entries is not None else corpus()
    for item in entries:
        item["synonyms"] = synonym_words(item, lexicon)
    return IndexRanker(entries, lexicon)


class Gate(unittest.TestCase):
    def test_generic_verb_translation_alone_is_not_an_answer(self):
        lexicon = Lexicon({}, {stem("schreiben"): {"write"}, stem("bewerbung"): {"application"}})
        engine = ranker(lexicon)
        hits = engine.rank("bewerbung schreiben")
        self.assertEqual(hits[0]["key"], "library/write-crash-safe-files")  # the raw ranking still finds the overlap
        self.assertFalse(engine.is_confident(hits[0]))

    def test_topic_word_naming_the_entry_is_an_answer(self):
        engine = ranker()
        for query in ("crash safe files", "write crash safe files"):
            hits = engine.rank(query)
            self.assertTrue(engine.is_confident(hits[0]), query)
            self.assertEqual(hits[0]["key"], "library/write-crash-safe-files")

    def test_a_single_weak_topic_word_is_not_enough(self):
        engine = ranker()
        hits = engine.rank("safely")  # only a description word of many entries
        self.assertFalse(engine.is_confident(hits[0]))

    def test_exact_id_always_counts(self):
        engine = ranker()
        hits = engine.rank("handle-alpha-0")
        self.assertTrue(engine.is_confident(hits[0]))

    def test_only_common_words_name_no_topic(self):
        engine = ranker()
        hits = engine.rank("write files")
        self.assertEqual(hits[0]["specific_terms"], 0)
        self.assertTrue(engine.is_confident(hits[0]))  # ...but the entry is named by those words

    def test_small_indexes_are_not_gated(self):
        entries = corpus(3)
        engine = ranker(entries=entries)
        self.assertLess(len(engine.docs), GATE_MIN_ENTRIES)
        hits = engine.rank("safely")
        self.assertTrue(engine.is_confident(hits[0]))


class BundledLibrary(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        env = patch.dict(os.environ, {"PONEGLYPH_VAR": temporary.name, "PONEGLYPH_EXTRA_SOURCES": ""})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("PONEGLYPH_CONFIG", None)
        self.index = load_index(refresh=True)

    def test_queries_without_a_skill_return_nothing(self):
        for query in ("bewerbung schreiben", "rezept für lasagne", "write a poem about autumn", "datei umbenennen im supermarkt",
                      "wetter api für den balkon", "fix my bike tire"):
            with self.subTest(query=query):
                self.assertEqual(self.index.search(query), [])

    def test_real_queries_still_find_their_skill(self):
        for query, expected in (("password hashing", "store-and-verify-passwords"),
                                ("Passwörter sicher speichern", "store-and-verify-passwords"),
                                ("retry with backoff and jitter", "design-backoff-and-timeouts"),
                                ("write-crash-safe-files", "write-crash-safe-files")):
            with self.subTest(query=query):
                self.assertEqual(self.index.search(query)[0]["id"], expected)

    def test_negatives_harness_counts_rejections(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        import eval_search
        path = Path(tempfile.mkdtemp()) / "negatives.jsonl"
        path.write_text('{"q": "bewerbung schreiben", "lang": "de"}\n{"q": "password hashing", "lang": "en"}\n', encoding="utf-8")
        cases, _ = eval_search.load_set(path, negatives=True)
        result = eval_search.evaluate_negatives(cases, self.index)
        self.assertEqual((result["n"], result["rejected"]), (2, 1))
        self.assertEqual(result["misses"][0]["q"], "password hashing")

    def test_cli_prints_the_message_and_exits_zero(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["search", "bewerbung", "schreiben"])
        self.assertEqual(code, 0)
        self.assertEqual(out.getvalue().splitlines()[0],
                         f'{NO_MATCH_MESSAGE} for "bewerbung schreiben" ({len(self.index.entries)} entries indexed).')
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["search", "bewerbung schreiben", "--json"])
        payload = json.loads(out.getvalue())
        self.assertEqual((code, payload["results"], payload["message"]), (0, [], NO_MATCH_MESSAGE))


class GenericCutoffTests(unittest.TestCase):
    def test_cutoff_is_a_share_up_to_the_reference_size(self):
        from poneglyph.index_search import generic_cutoff
        self.assertAlmostEqual(generic_cutoff(40), 4.0)
        self.assertAlmostEqual(generic_cutoff(80), 8.0)

    def test_cutoff_grows_with_the_square_root_above_it(self):
        from poneglyph.index_search import generic_cutoff
        self.assertAlmostEqual(generic_cutoff(320), 16.0)
        self.assertAlmostEqual(generic_cutoff(1280), 32.0)
        self.assertLess(generic_cutoff(320) / 320, generic_cutoff(80) / 80)



class ContractionTests(unittest.TestCase):
    def test_contraction_fragments_are_excluded_from_query_words(self):
        from poneglyph.index_search import query_words
        self.assertEqual(query_words("headphones won't pair"), ["headphones", "won", "pair"])
        self.assertEqual(query_words("it's working, they've tried, I'll check"), ["working", "tried", "check"])


def _unrelated_entries(count: int, prefix: str = "unrelated") -> list[dict]:
    return [
        {"key": f"lib/{prefix}-ceramic-{i}", "id": f"{prefix}-ceramic-{i}",
         "title": f"Glaze ceramic {prefix} {i}",
         "description": f"Fire studio pottery glaze batch {prefix}{i} in a kiln.",
         "tags": [f"{prefix}ceramic{i}", f"{prefix}kiln{i}"], "categories": ["general"],
         "kind": "skill", "body": "wedge clay and fire the kiln"}
        for i in range(count)
    ]


class LargeCatalogScalingTests(unittest.TestCase):
    def test_effective_docs_damps_idf_and_score_scale_above_1000_entries(self):
        from poneglyph.index_search import IDF_DAMPING_START, IndexRanker
        entries = [
            {"key": f"lib/skill-{i}", "id": f"skill-{i}", "title": f"Skill {i}",
             "description": f"Domain {i} workflow", "tags": [f"tag{i}"], "categories": ["general"],
             "kind": "skill", "body": ""}
            for i in range(1200)
        ]
        ranker = IndexRanker(entries)
        self.assertLess(ranker._effective_docs(), len(entries))
        self.assertGreater(ranker._effective_docs(), IDF_DAMPING_START)
        self.assertGreater(ranker._idf_for("tag0"), ranker._idf_for("workflow"))

    def test_gate_scale_grows_more_slowly_than_ranking_idf_above_damping_start(self):
        import math
        from poneglyph.index_search import IDF_DAMPING_START, IndexRanker, REFERENCE_ENTRIES
        entries = [
            {"key": f"lib/skill-{i}", "id": f"skill-{i}", "title": f"Skill {i}",
             "description": f"Domain {i} workflow", "tags": [f"tag{i}"], "categories": ["general"],
             "kind": "skill", "body": ""}
            for i in range(1200)
        ]
        ranker = IndexRanker(entries)
        rare = lambda n: math.log(1 + (max(n, 1.0) - 0.5) / 1.5)
        idf_scale = rare(ranker._effective_docs()) / rare(REFERENCE_ENTRIES)
        self.assertLess(ranker._gate_docs(), ranker._effective_docs())
        self.assertGreater(ranker._gate_docs(), IDF_DAMPING_START)
        self.assertLess(ranker._score_scale(), idf_scale)

    def test_adding_unrelated_documents_does_not_drop_a_found_skill(self):
        from poneglyph.index_search import GATE_MIN_ENTRIES, IndexRanker
        target = {
            "key": "lib/write-crash-safe-files", "id": "write-crash-safe-files",
            "title": "Write crash safe files",
            "description": "Make files that a program saves survive crashes.",
            "tags": ["files", "durability", "crash"], "categories": ["general"],
            "kind": "skill", "body": "fsync the file then rename.",
        }
        base = [
            {"key": f"lib/handle-topic-{i}", "id": f"handle-topic-{i}",
             "title": f"Handle topic {i}", "description": f"Use this to handle topic {i} records.",
             "tags": [f"topic{i % 9}"], "categories": ["general"], "kind": "skill", "body": "notes"}
            for i in range(40)
        ] + [target]
        query = "crash safe files"
        small = IndexRanker(base)
        self.assertGreaterEqual(len(small.docs), GATE_MIN_ENTRIES)
        small_hits = small.rank(query)
        self.assertEqual(small_hits[0]["key"], target["key"])
        self.assertTrue(small.is_confident(small_hits[0]))
        grown = IndexRanker(base + _unrelated_entries(800))
        grown_hits = grown.rank(query)
        self.assertEqual(grown_hits[0]["key"], target["key"])
        self.assertTrue(grown.is_confident(grown_hits[0]), grown_hits[0]["match"])
        self.assertGreaterEqual(grown_hits[0]["match"], small_hits[0]["match"] - 0.02)

    def test_fuzzy_typo_repairs_do_not_chain_into_glossary_translations(self):
        from poneglyph.index_search import IndexRanker, Lexicon
        entries = [
            {"key": "lib/book-rooms", "id": "book-rooms", "title": "Book Rooms",
             "description": "Manage transaction bookings.", "tags": ["buchen", "transaction"],
             "categories": ["general"], "kind": "skill", "body": ""},
        ]
        lex = Lexicon(translations={"buch": {"transaction"}})
        ranker = IndexRanker(entries, lex)
        terms = ranker._terms("kuchen")
        alt_tokens = {a.token for a in terms[0].alts}
        self.assertIn("buchen", alt_tokens)
        self.assertNotIn("transaction", alt_tokens)

    def test_duplicate_topic_stems_count_once_in_specific_hits(self):
        from poneglyph.index_search import IndexRanker
        entries = [
            {"key": "lib/tire-chains", "id": "tire-chains", "title": "Tire Chains",
             "description": "Install snow chains on tires.", "tags": ["reifen", "winter"],
             "categories": ["general"], "kind": "skill", "body": ""},
        ]
        ranker = IndexRanker(entries)
        hits = ranker.rank("reifen reifen")
        self.assertEqual(hits[0]["specific_terms"], 1)
        self.assertEqual(hits[0]["specific_hits"], 1)


class ConfidenceAndTieBreakRefinementTests(unittest.TestCase):
    def _catalog(self, size: int = 35):
        return [
            {"key": f"lib/skill-{i}", "id": f"skill-{i}", "title": f"Skill {i}",
             "description": f"Topic {i}", "tags": [f"tag{i}"], "categories": ["general"],
             "kind": "skill", "body": ""}
            for i in range(size)
        ]

    def test_tie_break_prefers_shorter_id_over_alphabetical_key(self):
        from poneglyph.index_search import IndexRanker
        entries = [
            {"key": "lib/alpha-daemon-hardening-for-linux-services", "id": "alpha-daemon-hardening-for-linux-services",
             "title": "Alpha Daemon Hardening", "description": "Harden daemon.", "tags": ["daemon"],
             "categories": ["general"], "kind": "skill", "body": ""},
            {"key": "lib/write-daemon-services", "id": "write-daemon-services",
             "title": "Write Daemon Services", "description": "Write daemon.", "tags": ["daemon"],
             "categories": ["general"], "kind": "skill", "body": ""},
        ]
        hits = IndexRanker(entries).rank("daemon")
        self.assertEqual(hits[0]["key"], "lib/write-daemon-services")

    def test_match_strength_grows_with_each_signal(self):
        ranker = IndexRanker(self._catalog())
        score = 400 * ranker._score_scale()
        base = ranker.match_strength(score, 0.5, 1.2)
        self.assertGreater(ranker.match_strength(2 * score, 0.5, 1.2), base)
        self.assertGreater(ranker.match_strength(score, 0.9, 1.2), base)
        self.assertGreater(ranker.match_strength(score, 0.5, 2.0), base)
        self.assertLess(ranker.match_strength(score, 0.5, 0.5), base)  # behind another hit
        for value in (base, ranker.match_strength(0, 0, 0), ranker.match_strength(1e9, 1, 1e9)):
            self.assertTrue(0 <= value <= 1)

    def test_a_large_lead_counts_only_up_to_a_limit(self):
        ranker = IndexRanker(self._catalog())
        score = 400 * ranker._score_scale()
        self.assertEqual(ranker.match_strength(score, 0.5, 3.0), ranker.match_strength(score, 0.5, 3000.0))

    def test_the_gate_follows_the_match_strength(self):
        ranker = IndexRanker(self._catalog())
        self.assertEqual(ranker.confidence_reason({"match": ANSWER_MIN}), (True, "match_strength"))
        self.assertEqual(ranker.confidence_reason({"match": ANSWER_MIN - 0.01}), (False, "match_below_floor"))
        self.assertEqual(ranker.confidence_reason({"match": 0.0, "exact": True}), (True, "exact_id"))
        self.assertEqual(ranker.confidence_reason({"match": 0.0, "named_alone": True}), (True, "named_alone"))
        self.assertEqual(ranker.confidence_reason({"match": 0.0, "phrase": True}), (True, "phrase_match"))

    def test_a_skill_for_the_same_task_is_no_rival(self):
        entries = self._catalog() + [
            {"key": f"lib/{name}", "id": name, "title": name.replace("-", " "), "description": "Rotate log files.",
             "tags": ["logs"], "categories": ["general"], "kind": "skill", "body": ""}
            for name in ("rotate-log-files", "rotate-log-files-daily")]
        pair = {"rotate-log-files": frozenset({"rotate-log-files-daily"}),
                "rotate-log-files-daily": frozenset({"rotate-log-files"})}
        query = "rotate output files server"
        rivals = IndexRanker(entries).rank(query)[0]
        partners = IndexRanker(entries, Lexicon(overlaps=pair)).rank(query)[0]
        self.assertEqual(rivals["score"], partners["score"])
        self.assertGreater(partners["lead"], rivals["lead"])
        self.assertGreater(partners["match"], rivals["match"])


if __name__ == "__main__":
    unittest.main()
