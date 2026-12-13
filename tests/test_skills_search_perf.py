"""Search index laziness and stem caching (A12-P)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.skills import _STEM_CACHE_SIZE, _Field, _stem, load_skill_catalog

QUERIES = [
    "password hashing", "one-way hash", "one-way-hash", "one-time-token",
    "end-to-end tests", "Passwort hashen", "how to",
]


def _phrase_fields_built(catalog) -> int:
    """How many indexed fields have built their compound phrase texts."""
    fields = [field for entry in catalog._search_index().values() for field in entry]
    fields += list(catalog._primary.values())
    return sum("text" in vars(field) or "stem_text" in vars(field) for field in fields)


class SearchLazinessTests(unittest.TestCase):
    def test_query_without_compound_builds_no_phrase_texts(self):
        catalog = load_skill_catalog()
        catalog.browse(query="password hashing", limit=100)
        catalog.browse(query="end to end tests", limit=100)
        self.assertEqual(_phrase_fields_built(catalog), 0)
        catalog.browse(query="one-way-hash", limit=100)
        self.assertGreater(_phrase_fields_built(catalog), 0)

    def test_results_do_not_depend_on_query_order_or_built_phrases(self):
        fresh = {query: load_skill_catalog().browse(query=query, limit=100) for query in QUERIES}
        shared = load_skill_catalog()
        for query in [*reversed(QUERIES), *QUERIES]:
            self.assertEqual(shared.browse(query=query, limit=100), fresh[query], query)

    def test_lazy_phrase_texts_match_their_eager_definition(self):
        field = _Field.of("One-way hashes, salted; end-to-end_tests", 1)
        self.assertEqual(field.text, " one way hashes | salted | end to end | tests |")
        self.assertEqual(field.stem_text, f" one way {_stem('hashes')} | {_stem('salted')} | end to end | {_stem('tests')} |")
        self.assertIs(field.text, field.text)


class StemCacheTests(unittest.TestCase):
    def test_stem_is_memoised_and_bounded(self):
        self.assertEqual(_stem.cache_info().maxsize, _STEM_CACHE_SIZE)
        _stem.cache_clear()
        first = _stem("throttling")
        hits = _stem.cache_info().hits
        self.assertEqual(_stem("throttling"), first)
        self.assertEqual(_stem.cache_info().hits, hits + 1)

    def test_cached_and_uncached_stems_agree(self):
        words = ["retries", "polished", "caching", "stopped", "classes", "boxes", "one", "2fa"]
        self.assertEqual([_stem(word) for word in words], [_stem.__wrapped__(word) for word in words])


if __name__ == "__main__":
    unittest.main()
