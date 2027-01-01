"""Direct tests for the trust labels read from skill metadata."""

from __future__ import annotations

import datetime
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.trust import LEVELS, not_covered, trust_of  # noqa: E402


class LevelsTests(unittest.TestCase):
    def test_keys_and_order_are_best_first(self) -> None:
        self.assertEqual(list(LEVELS), ["sources", "sources-partly", "helped", "no-gain"])

    def test_names(self) -> None:
        self.assertEqual(
            LEVELS,
            {
                "sources": "checked against sources",
                "sources-partly": "partly checked against sources",
                "helped": "tested, helped",
                "no-gain": "tested, no gain",
            },
        )


class StatusTests(unittest.TestCase):
    def test_verified_with_date_taken_from_surrounding_text(self) -> None:
        meta = {"status": "verified", "sources-checked": "docs, checked 2026-03-14 by hand"}
        self.assertEqual(
            trust_of(meta),
            {"level": "sources", "text": "checked against sources on 2026-03-14"},
        )

    def test_verified_without_date_has_no_suffix(self) -> None:
        for checked in ({}, {"sources-checked": ""}, {"sources-checked": None}, {"sources-checked": "docs"}):
            with self.subTest(checked=checked):
                self.assertEqual(
                    trust_of({"status": "verified", **checked}),
                    {"level": "sources", "text": "checked against sources"},
                )

    def test_status_is_case_and_whitespace_insensitive(self) -> None:
        for status in ("  Verified ", "VERIFIED", "\tverified\n"):
            with self.subTest(status=status):
                self.assertEqual(trust_of({"status": status})["level"], "sources")
        self.assertEqual(trust_of({"status": " PARTIAL "})["level"], "sources-partly")

    def test_partial(self) -> None:
        self.assertEqual(
            trust_of({"status": "partial", "sources-checked": "2026-01-01"}),
            {"level": "sources-partly", "text": "partly checked against sources"},
        )

    def test_date_object_and_numbers_are_read_through_str(self) -> None:
        meta = {"status": "verified", "sources-checked": datetime.date(2026, 5, 6)}
        self.assertEqual(trust_of(meta)["text"], "checked against sources on 2026-05-06")
        self.assertIsNone(trust_of({"status": 5, "evaluation": 7}))

    def test_status_takes_precedence_over_evaluation(self) -> None:
        meta = {"status": "partial", "evaluation": "with-skill 3/3 vs 0/3 without"}
        self.assertEqual(trust_of(meta)["level"], "sources-partly")

    def test_unknown_status_falls_back_to_evaluation(self) -> None:
        meta = {"status": "draft", "evaluation": "with-skill 3/3 vs 0/3 without"}
        self.assertEqual(trust_of(meta)["level"], "helped")


class EvaluationTests(unittest.TestCase):
    def test_helped_when_with_skill_share_is_higher(self) -> None:
        self.assertEqual(
            trust_of({"evaluation": "with-skill 2/3, 3/3 and 1/2 vs 1/3, 0/3 and 1/2 without"}),
            {"level": "helped", "text": "tested on 3 questions: 2/3, 3/3, 1/2 with it, 1/3, 0/3, 1/2 without"},
        )

    def test_no_gain_when_equal(self) -> None:
        self.assertEqual(
            trust_of({"evaluation": "with-skill 2/3 and 1/3 vs 1/3 and 2/3 without"}),
            {"level": "no-gain", "text": "tested on 2 questions: no gain, 2/3, 1/3 with it and 1/3, 2/3 without"},
        )

    def test_no_gain_when_lower(self) -> None:
        result = trust_of({"evaluation": "with-skill 0/3 vs 3/3 without"})
        self.assertEqual(result["level"], "no-gain")

    def test_singular_and_plural_question(self) -> None:
        one = trust_of({"evaluation": "with-skill 1/1 vs 0/1 without"})
        self.assertEqual(one["text"], "tested on 1 question: 1/1 with it, 0/1 without")
        two = trust_of({"evaluation": "with-skill 1/1, 1/1 vs 0/1, 0/1 without"})
        self.assertEqual(two["text"], "tested on 2 questions: 1/1, 1/1 with it, 0/1, 0/1 without")

    def test_share_is_weighted_over_all_questions(self) -> None:
        # 1/10 + 3/3 = 4/13 is higher than 2/10 + 1/3 = 3/13 even though per-question shares differ.
        result = trust_of({"evaluation": "with-skill 1/10 and 3/3 vs 2/10 and 1/3 without"})
        self.assertEqual(result["level"], "helped")

    def test_zero_denominators_do_not_crash(self) -> None:
        self.assertEqual(trust_of({"evaluation": "with-skill 0/0 vs 0/0 without"})["level"], "no-gain")
        self.assertEqual(trust_of({"evaluation": "with-skill 1/0 vs 0/0 without"})["level"], "helped")

    def test_text_around_the_pattern_is_ignored(self) -> None:
        meta = {"evaluation": "Blind run, with-skill 2/2 vs 1/2 without (two graders)."}
        self.assertEqual(trust_of(meta)["level"], "helped")

    def test_unmatched_or_missing_values_give_none(self) -> None:
        cases = [
            {},
            {"status": None},
            {"status": "", "evaluation": ""},
            {"evaluation": None},
            {"evaluation": "looks good"},
            {"evaluation": "with-skill 2/3 vs 1/3"},
            {"evaluation": "with-skill 2 vs 1 without"},
        ]
        for meta in cases:
            with self.subTest(meta=meta):
                self.assertIsNone(trust_of(meta))


class NotCoveredTests(unittest.TestCase):
    def test_empty_without_label_or_for_tested_levels(self) -> None:
        self.assertEqual(not_covered({}), "")
        self.assertEqual(not_covered({"not-checked": "pricing"}), "")
        helped = {"evaluation": "with-skill 3/3 vs 0/3 without", "not-checked": "pricing"}
        self.assertEqual(not_covered(helped), "")
        no_gain = {"evaluation": "with-skill 1/3 vs 1/3 without", "not-checked": "pricing"}
        self.assertEqual(not_covered(no_gain), "")

    def test_source_levels_return_not_checked_with_whitespace_collapsed(self) -> None:
        for status in ("verified", "partial"):
            with self.subTest(status=status):
                meta = {"status": status, "not-checked": "  pricing \n  and\tlimits  "}
                self.assertEqual(not_covered(meta), "pricing and limits")

    def test_missing_not_checked_is_empty(self) -> None:
        self.assertEqual(not_covered({"status": "verified"}), "")
        self.assertEqual(not_covered({"status": "partial", "not-checked": None}), "")

    def test_non_string_not_checked_is_read_through_str(self) -> None:
        self.assertEqual(not_covered({"status": "partial", "not-checked": 42}), "42")


if __name__ == "__main__":
    unittest.main()
