"""Signals of the no-match gate and the first-tag boost, plus the per-process ranker cache of the MCP catalog."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from poneglyph.index_search import IndexRanker, Lexicon, expansions, synonym_words  # noqa: E402
from test_no_match import corpus  # noqa: E402


def entry(name: str, *, tags=(), description="", example=None) -> dict:
    return {"id": name, "key": f"library/{name}", "kind": "skill", "source": "library", "title": name.replace("-", " "),
            "description": description, "tags": list(tags), "categories": ["library"], "body": "",
            "example_task": example, "synonyms": [], "expansions": []}


def engine(*extra: dict) -> IndexRanker:
    entries = corpus() + list(extra)
    lexicon = Lexicon()
    for item in entries:
        item["synonyms"] = synonym_words(item, lexicon)
        item["expansions"] = expansions(item, lexicon)
    return IndexRanker(entries, lexicon)


def top(ranker: IndexRanker, query: str) -> dict:
    return ranker.rank(query)[0]


class GateSignals(unittest.TestCase):
    def test_a_word_of_the_example_task_does_not_name_the_entry(self):
        ranker = engine(entry("tune-widgets", tags=["widgets"], description="Tune widgets for speed.",
                              example="Tune the widgets on my laptop in Berlin"))
        hit = top(ranker, "laptop berlin weather forecast")
        self.assertEqual(hit["key"], "library/tune-widgets")  # the overlap is still ranked...
        self.assertEqual(hit["specific_hits"], 0)  # ...but it names nothing
        self.assertFalse(ranker.is_confident(hit))

    def test_a_typo_repair_counts_only_in_strong_fields(self):
        described = engine(entry("guard-accessors", tags=["accessors"], description="Validate every setter call."))
        hit = top(described, "wetter")
        self.assertEqual(hit["specific_hits"], 0)
        self.assertFalse(described.is_confident(hit))
        tagged = engine(entry("guard-setters", tags=["setter"], description="Validate accessors."))
        self.assertEqual(top(tagged, "settr")["specific_hits"], 1)

    def test_a_one_word_query_naming_a_tag_is_an_answer(self):
        shared = [entry(f"other-{n}", tags=["misc", "ssrf"], description="Mentions ssrf once.") for n in range(5)]
        ranker = engine(entry("prevent-forgery", tags=["ssrf"] + [f"tag{n}" for n in range(40)],
                              description="Block server side request forgery."), *shared)
        hit = top(ranker, "ssrf")
        self.assertTrue(hit["named_alone"])
        self.assertTrue(ranker.is_confident(hit))

    def test_a_common_word_alone_is_not_an_answer(self):
        ranker = engine(entry("write-widgets", tags=["write"], description="Write widgets."))
        self.assertFalse(top(ranker, "write")["named_alone"])

    def test_the_first_tag_outranks_a_mention_in_a_long_tag_list(self):
        mentions = entry("follow-redirects", tags=["redirects", "ssrf", "http"],
                         description="Follow redirects without ssrf or loops.")
        topic = entry("prevent-forgery", tags=["ssrf"] + [f"tag{n}" for n in range(60)],
                      description="Block server side request forgery.")
        self.assertEqual(top(engine(mentions, topic), "ssrf")["key"], "library/prevent-forgery")


class RankerCache(unittest.TestCase):
    def test_same_content_reuses_the_ranker_and_a_change_builds_a_new_one(self):
        from poneglyph.library import load_skill_catalog
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "cache-probe").mkdir()
            skill = root / "cache-probe" / "SKILL.md"
            skill.write_text("---\nname: cache-probe\ndescription: Probe the ranker cache.\n"
                             "metadata:\n  version: 1.0.0\n---\n\n# Probe\n", encoding="utf-8")
            first, second = load_skill_catalog([root]), load_skill_catalog([root])
            self.assertIs(first._get_ranker(), second._get_ranker())
            self.assertIs(first._get_index_ranker(), second._get_index_ranker())
            skill.write_text(skill.read_text(encoding="utf-8") + "More text.\n", encoding="utf-8")
            third = load_skill_catalog([root])
            self.assertIsNot(third._get_ranker(), first._get_ranker())
            self.assertIsNot(third._get_index_ranker(), first._get_index_ranker())
            self.assertEqual(third.browse(query="probe")["skills"][0]["id"], "cache-probe")


if __name__ == "__main__":
    unittest.main()
