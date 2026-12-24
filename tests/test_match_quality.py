"""Additive match-quality fields of the MCP skill_search result and the tool descriptions."""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.mcp.__main__ import build_server  # noqa: E402

OLD_RESULT_KEYS = ["skills", "total", "offset", "next_offset", "catalog_fingerprint", "open_tool", "hint"]
OLD_HIT_KEYS = ["id", "name", "description", "version", "tags", "requires", "example_task", "fingerprint",
                "score", "matched_terms", "low_confidence"]


class MatchQualityTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("PONEGLYPH_SKILL_ROOT", None)  # bundled library only
        self.server = build_server()
        self._id = 0

    def rpc(self, method, params):
        self._id += 1
        return self.server.handle({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params})["result"]

    def search(self, query, **extra):
        result = self.rpc("tools/call", {"name": "skill_search", "arguments": {"query": query, **extra}})
        self.assertIs(result["isError"], False)
        return json.loads(result["content"][0]["text"])

    def test_strong_hit(self):
        found = self.search("retry backoff")
        self.assertIs(found["confident"], True)
        self.assertNotIn("match_hint", found)
        top = found["skills"][0]
        self.assertEqual((top["match_quality"], top["low_confidence"]), ("strong", False))

    def test_off_topic_query_is_an_empty_no_match(self):
        # "lentil soup recipe" is off-topic: the no-match gate returns an empty list with the guidance.
        found = self.search("lentil soup recipe")
        self.assertEqual((found["skills"], found["total"]), ([], 0))
        self.assertIs(found["confident"], False)
        self.assertIn("No matching skill", found["match_hint"])
        self.assertIn("guidance", found)

    def test_no_hit_at_all(self):
        # A fixed term that no bundled skill contains.
        found = self.search("zzqxjv")
        self.assertEqual((found["skills"], found["total"]), ([], 0))
        self.assertIs(found["confident"], False)
        self.assertIn("No matching skill", found["match_hint"])

    def test_quality_follows_the_existing_weak_flag_on_every_hit(self):
        found = self.search("password hashing", limit=100)
        for hit in found["skills"]:
            self.assertEqual(hit["match_quality"], "weak" if hit["low_confidence"] else "strong")
        self.assertIs(found["confident"], any(not hit["low_confidence"] for hit in found["skills"]))

    def test_old_fields_are_unchanged(self):
        for query in ("retry backoff", "lentil soup recipe", "zzqxjv", "request"):
            with self.subTest(query=query):
                found = self.search(query, limit=100)
                added = {"confident", "match_hint", "answer"}
                # "variants" is optional and additive (docs/variants.md), appended after the old fields
                self.assertEqual([k for k in found if k not in added | {"guidance", "variants"}], OLD_RESULT_KEYS)
                if "variants" in found:
                    self.assertEqual(list(found)[-1], "variants")
                    self.assertIsInstance(found["variants"], list)
                self.assertEqual(found["open_tool"], "skill_open")
                self.assertTrue(found["hint"].startswith("Open a matching skill"))
                for hit in found["skills"]:
                    # "variant" is optional and additive (docs/variants.md), appended after the old fields
                    self.assertEqual([k for k in hit if k not in ("match_quality", "variant")], OLD_HIT_KEYS)
                    if "variant" in hit:
                        self.assertEqual(list(hit)[-1], "variant")
                        self.assertEqual(set(hit["variant"]), {"family", "name", "default"})
                scores = [hit["score"] for hit in found["skills"]]
                self.assertEqual(scores, sorted(scores, reverse=True))
                # one page, bounded by the limit, whatever the size of the library
                page = len(found["skills"])
                self.assertEqual(page, min(found["total"], 100))
                self.assertEqual(found["next_offset"], page if found["total"] > page else None)

    def test_answer_is_one_decision(self):
        clear = self.search("export a csv for excel", limit=1)["answer"]
        self.assertEqual((clear["outcome"], [s["id"] for s in clear["skills"]]), ("open", ["export-csv-safely"]))
        self.assertEqual(list(clear["skills"][0]), ["id", "description", "check"])
        self.assertIn("skill_open", clear["next"])
        health = self.search("heat stroke first aid")["answer"]
        self.assertEqual(health["outcome"], "choose")  # health skills are chosen, never opened unasked
        self.assertEqual(health["skills"][0]["id"], "prevent-heat-exhaustion-and-recognize-heatstroke-warning-signs")
        self.assertEqual(self.search("lentil soup recipe")["answer"],
                         {"outcome": "none", "next": "Answer without a skill.", "skills": []})
        self.assertEqual(self.search("glassmorphism login card")["answer"]["outcome"], "open")  # the variant is named

    def test_skill_list_is_untouched(self):
        result = self.rpc("tools/call", {"name": "skill_list", "arguments": {"limit": 2}})
        listed = json.loads(result["content"][0]["text"])
        self.assertEqual(list(listed), OLD_RESULT_KEYS)
        for skill in listed["skills"]:
            self.assertNotIn("match_quality", skill)

    def test_descriptions_say_when_to_call_each_tool(self):
        tools = {tool["name"]: tool["description"] for tool in self.rpc("tools/list", {})["tools"]}
        self.assertIn("before answering a task that could have a matching skill", tools["skill_search"])
        self.assertIn("match_quality", tools["skill_search"])
        self.assertIn("confident", tools["skill_search"])
        self.assertIn("after skill_search or skill_list", tools["skill_open"])
        self.assertIn("skill_search finds nothing", tools["skill_list"])
        self.assertIn("fingerprint", tools["skill_search"])  # the old sentence is still there


if __name__ == "__main__":
    unittest.main()
