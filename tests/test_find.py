"""`poneglyph find`: a short list to choose from, and the check labels and topics it shows."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph import cli  # noqa: E402
from poneglyph.cli import main  # noqa: E402
from poneglyph.find import BRIEF, BRIEF_LIMITS, CHOICES, brief  # noqa: E402
from poneglyph.index import load_index  # noqa: E402
from poneglyph.topics import OTHER, TOPIC_INFO, topics_for  # noqa: E402
from poneglyph.trust import LEVELS, not_covered, trust_of  # noqa: E402


class Brief(unittest.TestCase):
    """One or two sentences of a description, short enough to compare eight of them."""

    def test_the_opening_goes_and_the_limits_stay(self):
        self.assertEqual(brief("use this when you clean a drain by hand. Not for burst pipes."),
                         "When you clean a drain by hand. Not for burst pipes.")
        self.assertEqual(brief("Use this skill for release notes."), "For release notes.")
        self.assertEqual(brief("Use Redis streams safely."), "Use Redis streams safely.")
        self.assertEqual(brief(""), "")

    def test_a_long_text_is_cut_at_a_word_and_still_names_its_limits(self):
        text = brief("use this when " + "sorting many small parts, " * 30 + "always. Not for " + "very large parts " * 20 + ".")
        first, limits = text.split("\u2026 Not for")
        self.assertLessEqual(len(first), BRIEF)
        self.assertTrue(first.endswith(("sorting", "many", "small", "parts")), first[-20:])
        self.assertLessEqual(len("Not for" + limits), BRIEF_LIMITS)
        self.assertTrue(limits.endswith("\u2026"))

    def test_the_limits_are_found_in_every_wording_and_with_dots_inside(self):
        long = "use this when " + "sorting many small parts, " * 30 + "always. "
        for limits in ("Not for corporate CA X.509 certificates.", "Not for developer CHANGELOG.md files.",
                       "Not for incompatible species (e.g. apple onto cherry).", "Not for areas above 0.5 m².",
                       "Not when deletions are required.", "Not formal legal advice."):
            self.assertTrue(brief(long + limits).endswith("\u2026 " + limits), limits)
            self.assertTrue(brief(long + limits + " More text.").endswith("\u2026 " + limits), limits)
        self.assertEqual(brief("Sort parts. Covers labels (Edge case / Not vulnerable) and Not found pages."),
                         "Sort parts. Covers labels (Edge case / Not vulnerable) and Not found pages.")

    def test_a_word_longer_than_the_line_is_cut_too(self):
        self.assertEqual(len(brief("x" * 900)), BRIEF)


class CheckLabels(unittest.TestCase):
    def test_every_level_from_its_metadata(self):
        cases = {
            "sources": {"status": "verified", "sources-checked": "2026-12-23"},
            "sources-partly": {"status": "partial"},
            "helped": {"status": "unverified", "evaluation": "blind paired evaluation: 1 probe, with-skill 20/20 vs 14/20 without"},
            "no-gain": {"status": "unverified", "evaluation": "blind paired evaluation: 1 probe, with-skill 20/20 vs 20/20 without"},
        }
        self.assertEqual(set(cases), set(LEVELS))
        for level, metadata in cases.items():
            self.assertEqual(trust_of(metadata)["level"], level)
        self.assertEqual(trust_of(cases["sources"])["text"], "checked against sources on 2026-12-23")
        self.assertEqual(trust_of(cases["helped"])["text"], "tested on 1 question: 20/20 with it, 14/20 without")

    def test_several_questions_are_summed(self):
        text = "with-skill 18/20, 20/20 and 19/20 vs 15/20, 20/20 and 19/20 without"
        self.assertEqual(trust_of({"evaluation": text}),
                         {"level": "helped", "text": "tested on 3 questions: 18/20, 20/20, 19/20 with it, 15/20, 20/20, 19/20 without"})
        self.assertEqual(trust_of({"evaluation": "with-skill 10/20 vs 12/20 without"})["level"], "no-gain")

    def test_without_a_check_there_is_no_label(self):
        for metadata in ({}, {"version": "1.0"}, {"status": "unverified"}, {"not-checked": "examples were not executed"},
                         {"status": "draft"}, {"evaluation": "planned"}):
            self.assertIsNone(trust_of(metadata), metadata)

    def test_what_a_comparison_left_out_is_told_only_when_there_was_one(self):
        note = {"not-checked": "examples were\n  not executed"}
        self.assertEqual(not_covered({"status": "verified", **note}), "examples were not executed")
        self.assertEqual(not_covered({"status": "partial", **note}), "examples were not executed")
        self.assertEqual(not_covered({"status": "verified"}), "")
        for metadata in (note, {"status": "unverified", **note}, {"evaluation": "with-skill 20/20 vs 14/20 without", **note}):
            self.assertEqual(not_covered(metadata), "", metadata)


class Topics(unittest.TestCase):
    def test_tags_and_name_words_decide(self):
        self.assertEqual(topics_for("prune-roses", ["garden"]), ["garden-and-plants"])
        self.assertEqual(topics_for("do-something", []), [OTHER])
        self.assertNotIn("design-and-accessibility", topics_for("design-distributed-locks", ["concurrency"]))
        self.assertIn(OTHER, TOPIC_INFO)


class BundledLibrary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        env = patch.dict(os.environ, {"PONEGLYPH_VAR": temporary.name, "PONEGLYPH_EXTRA_SOURCES": "",
                                      "PONEGLYPH_CONFIG_DIR": str(Path(temporary.name) / "none")})
        env.start()
        cls.addClassCleanup(env.stop)
        cls.index = load_index(refresh=True)

    def run_cli(self, *argv) -> tuple[int, str]:
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(list(argv))
        return code, out.getvalue()

    def test_a_task_gets_a_list_to_choose_from(self):
        code, out = self.run_cli("find", "export a csv for excel")
        lines = out.splitlines()
        self.assertEqual((code, len(lines)), (0, 1 + 2 * CHOICES + 2))
        self.assertTrue(lines[0].startswith(f"{CHOICES} of {len(self.index.entries)} skills for \"export a csv for excel\""))
        self.assertEqual(lines[1], "- export-csv-safely  (tested, helped)")
        self.assertTrue(lines[2].startswith("  When generating CSV or spreadsheet exports"))
        # No ready-made command for the first one: the descriptions decide, not the order.
        self.assertEqual(lines[-2], "Read the one that fits: poneglyph open NAME")
        self.assertIn("go on without a skill", lines[-1])
        self.assertNotIn("# Export CSV safely", out)

    def test_every_name_in_the_list_can_be_opened(self):
        for skill in self.index.find("heat stroke first aid")["skills"]:
            self.assertEqual(self.index.resolve(skill["name"])["key"], skill["key"])

    def test_a_question_without_a_skill_still_shows_the_closest_ones(self):
        code, out = self.run_cli("find", "book a table for two")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith('No skill matches "book a table for two" well. The closest of '))
        self.assertEqual(out.count("\n- "), CHOICES)
        code, out = self.run_cli("find", "xqzvkw")
        self.assertEqual((code, len(out.splitlines())), (0, 2))
        self.assertTrue(out.startswith('No skill contains a word of "xqzvkw" ('))

    def test_json_has_the_same_list(self):
        found = json.loads(self.run_cli("find", "--json", "--limit", "3", "export a csv for excel")[1])
        self.assertEqual(list(found), ["query", "total_indexed", "good_match", "skills"])
        self.assertTrue(found["good_match"])
        self.assertEqual(len(found["skills"]), 3)
        self.assertEqual(list(found["skills"][0]), ["name", "summary", "key", "title", "description", "source", "kind", "path",
                                                   "trust", "match"])
        self.assertFalse(json.loads(self.run_cli("find", "--json", "book a table for two")[1])["good_match"])

    def test_the_limit_is_checked(self):
        for limit in ("0", "21"):
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main(["find", "--limit", limit, "csv"]), 2)
            self.assertIn("--limit must be from 1 to 20", err.getvalue())

    def test_a_badly_described_emergency_still_offers_the_skill(self):
        found = self.index.find("Meine Mutter redet plötzlich undeutlich und ein Mundwinkel hängt")
        self.assertIn("recognize-stroke-signs-and-act-fast", [s["name"] for s in found["skills"]])

    def test_the_exact_name_comes_first(self):
        for name in ("write-crash-safe-files", "library/write-crash-safe-files"):
            found = self.index.find(name)
            self.assertEqual((found["good_match"], found["skills"][0]["name"]), (True, "write-crash-safe-files"))

    def test_open_names_the_check_and_the_other_files(self):
        lines = self.run_cli("open", "rotate-secrets-without-downtime")[1].splitlines()
        self.assertTrue(lines[0].startswith("[poneglyph] library/rotate-secrets-without-downtime · skill · "))
        self.assertTrue(lines[1].startswith("[poneglyph] checked against sources on "))
        self.assertIn("references/secret-rotation-tables.md", lines[2])
        self.assertEqual(lines[3], "")
        code, out = self.run_cli("open", "rotate-secrets-without-downtime", "--file", "references/secret-rotation-tables.md")
        self.assertEqual(code, 0)
        self.assertIn("# Secret-rotation decision tables", out)

    def test_filters_apply(self):
        found = self.index.find("export a csv for excel", category="garden-and-plants")
        self.assertNotIn("export-csv-safely", [s["name"] for s in found["skills"]])

    def test_an_unusable_question_is_an_error(self):
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(main(["find", "!!!"]), 2)
        self.assertIn("error:", err.getvalue())

    def test_label_counts_of_the_library(self):
        levels = Counter(entry["trust"]["level"] if entry["trust"] else None for entry in self.index.entries)
        self.assertEqual(set(levels), {*LEVELS, None})

    def test_every_skill_has_a_topic(self):
        self.assertEqual([e["id"] for e in self.index.entries if not e["topics"]], [])
        code, out = self.run_cli("categories", "--topics", "--json")
        topics = json.loads(out)
        self.assertGreater(len(topics), 20)
        self.assertTrue(all(item["about"] for item in topics))
        self.assertEqual(len(self.index.list(category=topics[0]["topic"])), topics[0]["entries"])

    def test_search_names_the_check_and_opens_only_a_clear_hit(self):
        out = self.run_cli("search", "password", "hashing")[1]
        self.assertIn(" · tested, helped]", out)
        self.assertNotIn("not checked", out)
        self.assertIn("Read one with: poneglyph open library/store-and-verify-passwords", out)
        weak = self.run_cli("search", "change a flat car tire")[1]
        self.assertIn("(weak match)", weak)
        self.assertNotIn("Read one with:", weak)
        self.assertIn("No clear match: open one only if its description fits your task.", weak)


class EvaluationTool(unittest.TestCase):
    def test_the_list_is_measured_by_the_place_of_the_right_skill(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        import eval_search

        class Index:
            lists = {
                "first": (True, ["claim-warranty-for-defects", "write-flashcards"]),
                "second": (True, ["write-flashcards", "claim-warranty-for-defects"]),
                "weak": (False, ["claim-warranty-for-defects"]),
                "missing": (True, ["write-flashcards"]),
            }

            def find(self, query):
                good, names = self.lists[query]
                return {"good_match": good, "skills": [{"key": f"library/{name}"} for name in names]}

        # the expected skill has a twin for the same task, which is right as well (overlaps.json)
        expect = ["check-warranty-vs-statutory-guarantee-for-defective-goods"]
        cases = [{"line": n, "q": q, "expect": expect, "lang": "en"} for n, q in enumerate(Index.lists)]
        self.assertEqual(eval_search.evaluate_find(cases, Index())["share"],
                         {"first": 50.0, "in the list": 75.0, "no good match": 25.0})
        cases = [{"line": n, "q": q, "expect": [], "lang": "en"} for n, q in enumerate(("weak", "missing"))]
        self.assertEqual(eval_search.evaluate_find(cases, Index())["share"], {"no good match": 50.0})


class ProgramName(unittest.TestCase):
    def test_hints_name_the_installed_program(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp).resolve() / "Poneglyph" / "bin" / "launch.py"
            with patch.object(sys, "argv", [str(script)]):
                name = cli._program()
        self.assertIn("Poneglyph/bin/poneglyph", name)
        for argv0 in ("poneglyph", "launch.py", "/usr/bin/poneglyph", ""):
            with patch.object(sys, "argv", [argv0]):
                self.assertEqual(cli._program(), "poneglyph")


if __name__ == "__main__":
    unittest.main()
