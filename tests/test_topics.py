"""`poneglyph.topics`: the fixed topic table and how a skill gets one or two topics from it."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph import topics  # noqa: E402
from poneglyph.topics import OTHER, TABLE, TOPIC_INFO, TOPIC_TERMS, TOPICS, topics_for  # noqa: E402


class TableInvariants(unittest.TestCase):
    def test_topic_names_are_unique(self):
        names = [topic for topic, _, _ in TABLE]
        self.assertEqual(len(names), len(set(names)))

    def test_table_is_built_from_the_raw_list(self):
        self.assertEqual([topic for topic, _, _ in TABLE], [row[0] for row in TOPICS])

    def test_info_and_terms_keys_match_the_table(self):
        names = {topic for topic, _, _ in TABLE}
        self.assertEqual(set(TOPIC_TERMS), names)
        self.assertEqual(set(TOPIC_INFO), names | {OTHER})

    def test_other_is_not_a_table_topic(self):
        self.assertNotIn(OTHER, [topic for topic, _, _ in TABLE])
        self.assertNotIn(OTHER, TOPIC_TERMS)
        self.assertIn(OTHER, TOPIC_INFO)

    def test_every_topic_has_a_description_and_terms(self):
        for topic, info in TOPIC_INFO.items():
            self.assertTrue(info.strip(), topic)
        for topic, terms in TOPIC_TERMS.items():
            self.assertIsInstance(terms, frozenset)
            self.assertTrue(terms, topic)

    def test_terms_are_lowercase_words_without_spaces(self):
        for topic, terms in TOPIC_TERMS.items():
            for term in terms:
                self.assertRegex(term, r"^[a-z0-9]+(-[a-z0-9]+)*$", topic)

    def test_docstring_count_matches_the_table(self):
        found = re.search(r"(\d+) groups", topics.__doc__)
        self.assertIsNotNone(found)
        self.assertEqual(int(found.group(1)), len(TABLE))

    def test_all_names_exist(self):
        for name in topics.__all__:
            self.assertTrue(hasattr(topics, name), name)


class TopicsFor(unittest.TestCase):
    def test_a_whole_tag_matches(self):
        self.assertEqual(topics_for("prune-roses", ["garden"]), ["garden-and-plants"])

    def test_a_tag_must_match_as_a_whole(self):
        self.assertEqual(topics_for("x", ["gard"]), [OTHER])
        self.assertEqual(topics_for("x", ["gardens"]), [OTHER])

    def test_consecutive_words_of_the_name_match(self):
        self.assertEqual(topics_for("food-safety-checks", []), ["food-and-kitchen"])
        self.assertEqual(topics_for("quick-garden-tips", []), ["garden-and-plants"])

    def test_a_partial_word_of_the_name_does_not_match(self):
        self.assertEqual(topics_for("category-overview", []), [OTHER])
        self.assertEqual(topics_for("gard-tips", []), [OTHER])

    def test_non_consecutive_words_do_not_match(self):
        self.assertEqual(topics_for("first-aid", []), ["health"])
        self.assertEqual(topics_for("first-and-aid", []), [OTHER])
        self.assertEqual(topics_for("aid-first", []), [OTHER])

    def test_a_multi_word_term_needs_its_words_in_a_row(self):
        self.assertEqual(topics_for("rate-limit-tips", []), ["reliability-and-distributed-systems"])
        self.assertEqual(topics_for("rate-the-limit", []), [OTHER])

    def test_no_match_returns_other(self):
        self.assertEqual(topics_for("do-something", []), [OTHER])
        self.assertEqual(topics_for("", []), [OTHER])
        self.assertEqual(topics_for("zzz", ["qqq"]), [OTHER])

    def test_design_prefix_is_not_the_topic_design(self):
        self.assertNotIn("design-and-accessibility", topics_for("design-distributed-locks", ["concurrency"]))
        self.assertEqual(topics_for("design-a-thing", []), [OTHER])
        self.assertEqual(topics_for("ui-design", []), ["design-and-accessibility"])

    def test_a_tag_outweighs_a_name_word(self):
        self.assertEqual(topics_for("garden-notes", ["kitchen"]), ["food-and-kitchen"])

    def test_a_close_second_topic_is_returned(self):
        self.assertEqual(topics_for("soil", ["kitchen", "cooking", "garden"]),
                         ["food-and-kitchen", "garden-and-plants"])

    def test_a_clearly_lower_second_topic_is_dropped(self):
        self.assertEqual(topics_for("x", ["kitchen", "cooking", "garden"]), ["food-and-kitchen"])

    def test_a_single_name_word_is_never_a_second_topic(self):
        self.assertEqual(topics_for("garden", ["kitchen"]), ["food-and-kitchen"])

    def test_ties_go_to_the_alphabetically_first_topic(self):
        self.assertEqual(topics_for("x", ["garden", "kitchen"]), ["food-and-kitchen", "garden-and-plants"])
        self.assertEqual(topics_for("x", ["kitchen", "garden"]), ["food-and-kitchen", "garden-and-plants"])

    def test_at_most_two_topics(self):
        result = topics_for("x", ["kitchen", "garden", "pets"])
        self.assertEqual(result, ["food-and-kitchen", "garden-and-plants"])

    def test_the_result_does_not_depend_on_tag_order(self):
        tags = ["kitchen", "cooking", "garden", "soil", "pets"]
        self.assertEqual(topics_for("x", tags), topics_for("x", list(reversed(tags))))

    def test_matching_is_exact_case_and_separators(self):
        self.assertEqual(topics_for("x", ["Garden"]), [OTHER])
        self.assertEqual(topics_for("Quick-Garden", []), [OTHER])
        self.assertEqual(topics_for("quick_garden", []), [OTHER])

    def test_other_iterables_work_for_tags(self):
        expected = ["food-and-kitchen", "garden-and-plants"]
        self.assertEqual(topics_for("x", ("kitchen", "garden")), expected)
        self.assertEqual(topics_for("x", {"kitchen", "garden"}), expected)
        self.assertEqual(topics_for("x", frozenset(["kitchen", "garden"])), expected)
        self.assertEqual(topics_for("x", (tag for tag in ["kitchen", "garden"])), expected)
        self.assertEqual(topics_for("x", iter(())), [OTHER])

    def test_repeated_tags_count_once(self):
        self.assertEqual(topics_for("x", ["kitchen", "kitchen", "garden"]),
                         topics_for("x", ["kitchen", "garden"]))

    def test_the_result_is_a_new_list_of_known_topics(self):
        result = topics_for("x", ["kitchen"])
        self.assertIsInstance(result, list)
        self.assertLessEqual(len(result), 2)
        for topic in result:
            self.assertIn(topic, TOPIC_INFO)


if __name__ == "__main__":
    unittest.main()
