"""Quality gate: the frozen question sets against the bundled skill library.

Skipped unless PONEGLYPH_EVAL=1 (the CI job "search quality" sets it). Run with
    PONEGLYPH_EVAL=1 python3 -m pytest tests/test_search_eval_thresholds.py

The floors lie a few points below what was measured when they were set (docs/search-v2-proof.md): they catch
a change that makes the search worse, they are no target. The held-out sets must not be used for tuning, so a
failure here names the set and the share, never the question.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "search_eval"
# Held-out sets: name -> sha256. They stay as they are; a wrong case is removed only together with its hash.
HELD_OUT = {
    "holdout-public.jsonl": "b37beeb0cada1cf3a4190298cc190336cb4bb5c9e8cf1215a03264a5c6a70ee2",
    "library-holdout.jsonl": "aeab94985fcfa5e476a52524deaa1d1496d71f73a2a55b994f83de19a38e301b",
    "tasks-de-holdout.jsonl": "629c14d2613ef63ff8b21c3d6fb4e5ff8a2db416a1d2f01eadcf4b9a237f1fc2",
    "short-holdout.jsonl": "015f023cc5ccaff32331423bd2add65651c18cff189d2b1f970e742222c68bac",
    "negatives-holdout.jsonl": "29e00e0762af1ceaa523de2a6fcfc89574345cdc0620fc2be91a9a4316f4532d",
    "library-negatives-holdout.jsonl": "784094ff518bcbe40b71ad79bfaa675fc7a25d8182ebb3a55fcdafb92c5f9ff7",
}
# Lowest accepted share of questions whose skill is the first hit, and among the first three (percent).
WITH_SKILL = {
    "holdout-public.jsonl": (92.0, 94.0), "library-holdout.jsonl": (76.0, 78.0), "tasks-de-holdout.jsonl": (69.0, 75.0),
    "short-holdout.jsonl": (90.0, 93.0), "devset-public.jsonl": (93.0, 96.0), "devset-keywords.jsonl": (96.0, 98.0),
    "library-devset.jsonl": (81.0, 86.0), "tasks-de-devset.jsonl": (78.0, 87.0), "short-devset.jsonl": (90.0, 95.0),
    "devset-answered.jsonl": (57.0, 66.0),
}
# devset-negatives-tech: 98.0 % with 1,182 skills, 91.8 % with the 37 Roblox skills of December 2026. None of those answers a question of
# this set; they use words such as "controller" and "console", which made four other hits pass the gate just barely (0.22 to 0.27). A gate
# at 0.28 would refuse them, but also 6 % more of the held-out German tasks, so it stays at 0.2.
# Lowest accepted share of questions without a skill that get "no matching skill" (percent).
WITHOUT_SKILL = {
    "negatives-holdout.jsonl": 86.0, "library-negatives-holdout.jsonl": 87.0, "library-negatives-dev.jsonl": 84.0,
    "devset-negatives.jsonl": 87.0, "devset-negatives-everyday.jsonl": 79.0, "devset-negatives-tech.jsonl": 90.0,
}
# Lowest accepted share of questions whose skill is in the list of `poneglyph find` (percent).
IN_THE_LIST = {
    "holdout-public.jsonl": 96.0, "library-holdout.jsonl": 92.0, "tasks-de-holdout.jsonl": 91.0, "short-holdout.jsonl": 95.0,
    "devset-public.jsonl": 97.0, "devset-keywords.jsonl": 97.0, "library-devset.jsonl": 95.0, "tasks-de-devset.jsonl": 95.0,
    "short-devset.jsonl": 97.0, "devset-answered.jsonl": 90.0,
}


@unittest.skipUnless(os.environ.get("PONEGLYPH_EVAL") == "1", "set PONEGLYPH_EVAL=1 to run the quality gate")
class SearchQualityGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from poneglyph.index import load_index
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        env = patch.dict(os.environ, {"PONEGLYPH_VAR": temporary.name, "PONEGLYPH_EXTRA_SOURCES": "",
                                      "PONEGLYPH_CONFIG_DIR": str(Path(temporary.name) / "none")})
        env.start()
        cls.addClassCleanup(env.stop)
        cls.index = load_index(refresh=True)

    def test_questions_with_a_skill(self):
        import eval_search
        for name, (first, among_three) in WITH_SKILL.items():
            with self.subTest(set=name):
                cases, _ = eval_search.load_set(FIXTURES / name)
                result = eval_search.evaluate(cases, self.index)
                self.assertEqual(result["unknown_expect"], [], "expected skills that do not exist")
                self.assertGreaterEqual(result["top1"], first, "right skill first")
                self.assertGreaterEqual(result["top3"], among_three, "right skill among the first three")

    def test_questions_without_a_skill(self):
        import eval_search
        for name, floor in WITHOUT_SKILL.items():
            with self.subTest(set=name):
                cases, _ = eval_search.load_set(FIXTURES / name, negatives=True)
                self.assertGreaterEqual(eval_search.evaluate_negatives(cases, self.index)["share"], floor)

    def test_the_short_list_holds_the_right_skill(self):
        import eval_search
        self.assertEqual(set(IN_THE_LIST), set(WITH_SKILL))
        for name, floor in IN_THE_LIST.items():
            with self.subTest(set=name):
                cases, _ = eval_search.load_set(FIXTURES / name)
                self.assertGreaterEqual(eval_search.evaluate_find(cases, self.index)["share"]["in the list"], floor)


class FrozenFixtures(unittest.TestCase):
    def test_held_out_sets_are_unchanged(self):
        for name, digest in HELD_OUT.items():
            with self.subTest(set=name):
                self.assertEqual(hashlib.sha256((FIXTURES / name).read_bytes()).hexdigest(), digest)

    def test_every_set_has_a_floor_and_no_question_is_in_two_kinds_of_sets(self):
        names = {path.name for path in FIXTURES.glob("*.jsonl")}
        self.assertEqual(names, set(WITH_SKILL) | set(WITHOUT_SKILL))
        questions = {name: {json.loads(line)["q"].strip().casefold() for line in
                            (FIXTURES / name).read_text(encoding="utf-8").splitlines() if line.startswith("{")} for name in names}
        for held in HELD_OUT:
            for other in names - set(HELD_OUT):
                self.assertEqual(questions[held] & questions[other], set(), f"{held} and {other} share questions")


if __name__ == "__main__":
    unittest.main()
