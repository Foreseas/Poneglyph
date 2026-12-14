"""Quality gate: the frozen public eval sets against the bundled skill library.

Skipped unless PONEGLYPH_EVAL=1. Run with
    PONEGLYPH_EVAL=1 python3 -m pytest tests/test_search_eval_thresholds.py
The holdout set was written independently of the code and must not be used for tuning.
"""

from __future__ import annotations

import hashlib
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
HOLDOUT = FIXTURES / "holdout-public.jsonl"
HOLDOUT_SHA256 = "b37beeb0cada1cf3a4190298cc190336cb4bb5c9e8cf1215a03264a5c6a70ee2"
NEGATIVES_MIN = 90.0
NEGATIVES_HOLDOUT_FLOOR = 60.0  # measured 62.2; a regression guard, not a target
NEGATIVES_HOLDOUT = FIXTURES / "negatives-holdout.jsonl"
NEGATIVES_HOLDOUT_SHA256 = "42dbfd4b5a71d37b7b28d0e00ed58db83f2d2bae3c62b5bb6c61f670e8386f17"
THRESHOLDS = {"holdout-public.jsonl": (85.0, 95.0), "devset-public.jsonl": (90.0, 95.0),
              "devset-keywords.jsonl": (95.0, 95.0)}
DEV_NEGATIVES_MIN = {"devset-negatives-everyday.jsonl": 90.0, "devset-negatives-tech.jsonl": 70.0}


@unittest.skipUnless(os.environ.get("PONEGLYPH_EVAL") == "1", "set PONEGLYPH_EVAL=1 to run the quality gate")
class SearchQualityGate(unittest.TestCase):
    def test_frozen_sets_meet_thresholds(self):
        import eval_search
        from poneglyph.index import load_index
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
                os.environ, {"PONEGLYPH_VAR": tmp, "PONEGLYPH_CONFIG_DIR": str(Path(tmp) / "none"),
                             "PONEGLYPH_EXTRA_SOURCES": ""}):
            index = load_index(refresh=True)
            for name, (top1, top3) in THRESHOLDS.items():
                cases, _ = eval_search.load_set(FIXTURES / name)
                result = eval_search.evaluate(cases, index)
                self.assertGreaterEqual(result["top1"], top1, f"{name} top-1")
                self.assertGreaterEqual(result["top3"], top3, f"{name} top-3")
            cases, _ = eval_search.load_set(FIXTURES / "devset-negatives.jsonl", negatives=True)
            rejected = eval_search.evaluate_negatives(cases, index)
            self.assertGreaterEqual(rejected["share"], NEGATIVES_MIN, "devset-negatives.jsonl rejected share")
            for name, floor in DEV_NEGATIVES_MIN.items():
                cases, _ = eval_search.load_set(FIXTURES / name, negatives=True)
                self.assertGreaterEqual(eval_search.evaluate_negatives(cases, index)["share"], floor, name)
            cases, _ = eval_search.load_set(NEGATIVES_HOLDOUT, negatives=True)
            rejected = eval_search.evaluate_negatives(cases, index)
            self.assertGreaterEqual(rejected["share"], NEGATIVES_HOLDOUT_FLOOR, "negatives-holdout.jsonl rejected share")


class FrozenFixtures(unittest.TestCase):
    def test_holdout_fixture_is_unchanged(self):
        self.assertEqual(hashlib.sha256(HOLDOUT.read_bytes()).hexdigest(), HOLDOUT_SHA256)

    def test_negatives_holdout_fixture_is_unchanged(self):
        self.assertEqual(hashlib.sha256(NEGATIVES_HOLDOUT.read_bytes()).hexdigest(), NEGATIVES_HOLDOUT_SHA256)


if __name__ == "__main__":
    unittest.main()
