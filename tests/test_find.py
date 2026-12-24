"""`poneglyph find`: one decision for a task, and the check labels and topics it shows."""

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
from poneglyph.find import CAREFUL_TAGS, CHOICE_SHARE, CHOOSE, MAX_CHOICES, NONE, OPEN, decide, is_careful  # noqa: E402
from poneglyph.index import load_index  # noqa: E402
from poneglyph.index_search import SURE_LEAD, SURE_MIN  # noqa: E402
from poneglyph.topics import OTHER, TOPIC_INFO, topics_for  # noqa: E402
from poneglyph.trust import LEVELS, trust_of  # noqa: E402


def hit(name: str, score: int = 1000, level: str = "unchecked") -> dict:
    return {"id": name, "key": f"library/{name}", "score": score, "trust": {"level": level, "text": level}}


class Decision(unittest.TestCase):
    def names(self, hits, **options) -> tuple[str, list[str]]:
        options = {"sure": False, "careful": False, "overlaps": {}, **options}
        outcome, chosen = decide(hits, **options)
        return outcome, [item["id"] for item in chosen]

    def test_the_three_outcomes(self):
        hits = [hit("a"), hit("b", 900), hit("c", 800), hit("d", 700)]
        self.assertEqual(self.names([]), (NONE, []))
        self.assertEqual(self.names(hits, sure=True), (OPEN, ["a"]))
        self.assertEqual(self.names(hits), (CHOOSE, ["a", "b", "c"]))
        self.assertEqual(MAX_CHOICES, 3)

    def test_a_distant_hit_is_no_candidate(self):
        near, far = int(1000 * CHOICE_SHARE), int(1000 * CHOICE_SHARE) - 1
        self.assertEqual(self.names([hit("a"), hit("b", near), hit("c", far)]), (CHOOSE, ["a", "b"]))

    def test_health_skills_are_chosen_never_opened(self):
        self.assertEqual(self.names([hit("a"), hit("b", 900)], sure=True, careful=True), (CHOOSE, ["a", "b"]))
        self.assertTrue(is_careful(["Health"]))
        self.assertTrue(is_careful(["burns", "first-aid"]))
        self.assertFalse(is_careful(["healthcheck"]))

    def test_a_skill_for_the_same_task_takes_no_place_in_the_choice(self):
        overlaps = {"a": {"b"}, "b": {"a"}}
        self.assertEqual(self.names([hit("a"), hit("b", 950), hit("c", 900)], overlaps=overlaps), (CHOOSE, ["a", "c"]))

    def test_the_better_checked_of_two_equal_skills_leads(self):
        overlaps = {"a": {"b"}, "b": {"a"}}
        pair = [hit("a"), hit("b", 800, "sources"), hit("c", 700)]
        self.assertEqual(self.names(pair, sure=True, overlaps=overlaps), (OPEN, ["b"]))
        self.assertEqual(self.names(pair, overlaps=overlaps), (CHOOSE, ["b", "c"]))
        self.assertEqual(self.names([hit("a"), hit("b", 300, "sources")], sure=True, overlaps=overlaps), (OPEN, ["a"]))
        self.assertEqual(self.names([hit("a"), hit("b", 900, "sources")], sure=True), (OPEN, ["a"]))  # not the same task


class CheckLabels(unittest.TestCase):
    def test_every_level_from_its_metadata(self):
        cases = {
            "sources": {"status": "verified", "sources-checked": "2026-12-23"},
            "sources-partly": {"status": "partial"},
            "helped": {"status": "unverified", "evaluation": "blind paired evaluation: 1 probe, with-skill 20/20 vs 14/20 without"},
            "no-gain": {"status": "unverified", "evaluation": "blind paired evaluation: 1 probe, with-skill 20/20 vs 20/20 without"},
            "unchecked": {"status": "unverified"},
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

    def test_own_notes_without_check_fields_get_no_label(self):
        self.assertIsNone(trust_of({}))
        self.assertIsNone(trust_of({"version": "1.0"}))
        self.assertEqual(trust_of({}, assume_unchecked=True)["level"], "unchecked")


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

    def test_a_clear_task_gets_the_skill_itself(self):
        code, out = self.run_cli("find", "export a csv for excel")
        lines = out.splitlines()
        self.assertEqual(code, 0)
        self.assertTrue(lines[0].startswith("[poneglyph] library/export-csv-safely · tested on 1 question: "))
        self.assertTrue(lines[1].startswith("[poneglyph] file: ") and lines[1].endswith("SKILL.md"))
        self.assertIn("same task: library/prevent-csv-formula-injection", lines[2])
        self.assertIn("\n# Export CSV safely\n", out)
        self.assertNotIn("example-task:", out)  # the frontmatter is no help for the task
        self.assertIn("not permission", lines[-1])

    def test_name_only_prints_no_text(self):
        code, out = self.run_cli("find", "--name-only", "export a csv for excel")
        self.assertIn("Read it with: poneglyph open library/export-csv-safely", out)
        self.assertNotIn("# Export CSV safely", out)

    def test_a_health_question_lists_descriptions(self):
        code, out = self.run_cli("find", "heat stroke first aid")
        self.assertEqual(code, 0)
        self.assertIn("could fit", out.splitlines()[0])
        self.assertIn("1. library/prevent-heat-exhaustion-and-recognize-heatstroke-warning-signs", out)
        self.assertIn("checked against sources", out)
        self.assertIn("If none fits, continue without a skill.", out)
        self.assertNotIn("## When to use", out)
        # No ready-made command for the first of several: the descriptions decide.
        self.assertIn("Read one with: poneglyph open NAME", self.run_cli("find", "wie lange muss ein ei kochen")[1])

    def test_no_skill_is_a_clear_answer_with_exit_code_zero(self):
        code, out = self.run_cli("find", "rezept für lasagne")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith('No clear skill for "rezept für lasagne" ('))
        self.assertEqual(len(out.splitlines()), 3)
        code, out = self.run_cli("find", "--json", "xqzvkw")
        self.assertEqual((code, json.loads(out)["outcome"], json.loads(out)["closest"]), (0, "none", []))
        self.assertIn("Continue without a skill.", self.run_cli("find", "xqzvkw")[1])

    def test_json_has_the_same_decision(self):
        found = json.loads(self.run_cli("find", "--json", "export a csv for excel")[1])
        self.assertEqual(found["outcome"], "open")
        self.assertEqual(list(found["skills"][0]), ["id", "key", "title", "description", "source", "path", "trust", "match",
                                                   "weak", "same_task", "content"])
        self.assertTrue(found["skills"][0]["content"].startswith("# Export CSV safely\n"))
        self.assertGreaterEqual(found["skills"][0]["match"], SURE_MIN)
        chosen = json.loads(self.run_cli("find", "--json", "heat stroke first aid")[1])
        self.assertEqual(chosen["outcome"], "choose")
        self.assertNotIn("content", chosen["skills"][0])

    def test_no_health_skill_is_ever_opened_by_its_own_words(self):
        careful = [e for e in self.index.entries if {t.casefold() for t in e["tags"]} & CAREFUL_TAGS]
        self.assertGreater(len(careful), 50)
        for entry in careful[::6]:
            found = self.index.find(entry["title"])
            self.assertNotEqual((found["outcome"], found["skills"][0]["id"]), ("open", entry["id"]), entry["id"])

    def test_a_badly_described_emergency_still_offers_the_skill(self):
        found = self.index.find("Meine Mutter redet plötzlich undeutlich und ein Mundwinkel hängt")
        self.assertEqual(found["outcome"], "choose")
        self.assertEqual(found["skills"][0]["id"], "recognize-stroke-signs-and-act-fast")

    def test_a_near_tie_is_a_choice_however_well_both_fit(self):
        found = self.index.find("wooden drawer sticks")
        self.assertEqual(found["outcome"], "choose")
        self.assertIn("unstick-a-swollen-wooden-dresser-drawer-with-paraffin-wax", [s["id"] for s in found["skills"]])
        ranker = self.index._ranker
        self.assertTrue(ranker.is_sure({"match": 0.9, "lead": SURE_LEAD}))
        self.assertFalse(ranker.is_sure({"match": 0.9, "lead": SURE_LEAD - 0.1}))

    def test_the_exact_name_is_always_sure(self):
        for name in ("write-crash-safe-files", "library/write-crash-safe-files"):
            found = self.index.find(name)
            self.assertEqual((found["outcome"], found["skills"][0]["id"]), ("open", "write-crash-safe-files"))

    def test_filters_apply(self):
        found = self.index.find("export a csv for excel", category="garden-and-plants")
        self.assertNotIn("export-csv-safely", [s["id"] for s in found["skills"]])

    def test_an_unusable_question_is_an_error(self):
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(main(["find", "!!!"]), 2)
        self.assertIn("error:", err.getvalue())

    def test_label_counts_of_the_library(self):
        levels = Counter(entry["trust"]["level"] for entry in self.index.entries)
        self.assertEqual(set(levels), set(LEVELS))
        self.assertEqual(sum(levels.values()), len(self.index.entries))

    def test_every_skill_has_a_topic(self):
        self.assertEqual([e["id"] for e in self.index.entries if not e["topics"]], [])
        code, out = self.run_cli("categories", "--topics", "--json")
        topics = json.loads(out)
        self.assertGreater(len(topics), 20)
        self.assertTrue(all(item["about"] for item in topics))
        self.assertEqual(len(self.index.list(category=topics[0]["topic"])), topics[0]["entries"])

    def test_search_names_the_check_and_opens_only_a_clear_hit(self):
        out = self.run_cli("search", "password", "hashing")[1]
        self.assertIn(" · not checked yet]", out)
        self.assertIn("Read one with: poneglyph open library/store-and-verify-passwords", out)
        weak = self.run_cli("search", "change a flat car tire")[1]
        self.assertIn("(weak match)", weak)
        self.assertNotIn("Read one with:", weak)
        self.assertIn("No clear match: open one only if its description fits your task.", weak)


class EvaluationTool(unittest.TestCase):
    def test_each_outcome_is_counted_once(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        import eval_search

        class Index:
            answers = {
                "right": {"outcome": "open", "skills": [{"id": "claim-warranty-for-defects"}]},
                "wrong": {"outcome": "open", "skills": [{"id": "write-flashcards"}]},
                "choice": {"outcome": "choose", "skills": [{"id": "write-flashcards"}, {"id": "claim-warranty-for-defects"}]},
                "named": {"outcome": "none", "skills": [], "closest": ["library/claim-warranty-for-defects"]},
                "lost": {"outcome": "none", "skills": [], "closest": []},
            }

            def find(self, query):
                return self.answers[query]

        # the expected skill has a twin for the same task, which is right as well (overlaps.json)
        expect = ["check-warranty-vs-statutory-guarantee-for-defective-goods"]
        cases = [{"line": n, "q": q, "expect": expect, "lang": "en"} for n, q in enumerate(Index.answers)]
        self.assertEqual(eval_search.evaluate_find(cases, Index())["share"],
                         {name: 20.0 for name in eval_search.FIND_WITH_SKILL})
        cases = [{"line": n, "q": q, "expect": [], "lang": "en"} for n, q in enumerate(("lost", "wrong", "choice", "named"))]
        self.assertEqual(eval_search.evaluate_find(cases, Index())["share"], {"clear no": 50.0, "offered": 25.0, "opened wrong": 25.0})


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
