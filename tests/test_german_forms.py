"""German sentences: verb forms, split-off prefixes and everyday words."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.everyday import FILLER_WORDS  # noqa: E402
from poneglyph.german import infinitives, split_prefixes  # noqa: E402
from poneglyph.index import load_index  # noqa: E402
from poneglyph.index_search import FILLER_INFORMATION, STOPWORDS, IndexRanker, Lexicon, fold, stem  # noqa: E402


class VerbForms(unittest.TestCase):
    def test_regular_and_irregular_forms(self):
        for form, verb in (("zahlt", "zahlen"), ("wechselt", "wechseln"), ("meldet", "melden"), ("kaufte", "kaufen"),
                           ("gekaufte", "kaufen"), ("abgemeldet", "abmelden"), ("abzumelden", "abmelden"),
                           ("eingerichtet", "einrichten"), ("laedt", "laden"), ("heruntergeladen", "herunterladen"),
                           ("abgebrochen", "abbrechen"), ("zerrissene", "zerreissen"), ("anzuzeigen", "anzeigen")):
            self.assertIn(verb, infinitives(form), form)

    def test_a_split_prefix_belongs_to_the_verb_of_its_clause(self):
        self.assertEqual(split_prefixes("mein laptop stuerzt ab").get("stuerzt"), "ab")
        self.assertEqual(split_prefixes("wie melde ich mein konto ab, wenn ich umziehe").get("umziehe"), None)
        self.assertEqual(split_prefixes("schaden an der versicherung melden"), {})  # a preposition, not a prefix
        self.assertEqual(split_prefixes("ab"), {})
        self.assertEqual(infinitives("stuerzt", "ab")[0], "abstuerzen")
        self.assertIn("abmelden", infinitives("melde", "ab"))

    def test_the_ranker_keeps_only_verbs_of_the_glossary(self):
        words = Lexicon(translations={stem("abstuerzen"): {"crash"}, stem("laden"): {"charge"}}, german={"abstuerzen", "laden"})
        entry = {"key": "a/fix-crashes", "id": "fix-crashes", "title": "Fix a crash", "description": "Find out why it crashes.",
                 "tags": ["crash"], "kind": "skill"}
        ranker = IndexRanker([entry], words)
        self.assertEqual(ranker._verbs("stuerzt", "ab"), ["abstuerzen"])
        self.assertEqual(ranker._verbs("stuerzt"), [])
        self.assertEqual(ranker._verbs("lint"), [])  # English words stay what they are
        self.assertEqual([hit["key"] for hit in ranker.rank("mein laptop stürzt ab")], ["a/fix-crashes"])


class EverydayWords(unittest.TestCase):
    def test_the_list_is_folded_and_adds_to_the_stopwords(self):
        self.assertEqual(sorted(FILLER_WORDS & STOPWORDS), [])
        self.assertEqual([word for word in FILLER_WORDS if fold(word) != word or not word.isalpha()], [])

    def test_they_say_little_however_rare_they_are_in_the_skills(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"PONEGLYPH_VAR": tmp, "PONEGLYPH_CONFIG_DIR": tmp + "/none"}):
            index = load_index(refresh=True)
            index.search("password hashing")
            ranker = index._ranker
            terms = {term.text: term for term in ranker._terms("Mein Laptop stürzt ab, obwohl er ziemlich neu ist")}
            self.assertTrue(terms["obwohl"].filler)
            self.assertLessEqual(ranker._information(terms["obwohl"]), FILLER_INFORMATION)
            self.assertGreater(ranker._information(terms["laptop"]), FILLER_INFORMATION)
            self.assertIn("abstuerzen", [alt.token for alt in terms["stuerzt"].alts])

    def test_a_long_german_sentence_finds_its_skill(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"PONEGLYPH_VAR": tmp, "PONEGLYPH_CONFIG_DIR": tmp + "/none"}):
            index = load_index(refresh=True)
            for question, skill in (
                    ("Ich schlafe nie vor halb zwei ein und bin morgens völlig kaputt", "improve-sleep-habits"),
                    ("Umzug in sechs Wochen innerhalb der Stadt planen", "plan-a-house-move"),
                    ("Meine Monstera ist zu lang geworden, ich möchte Stecklinge ziehen", "propagate-houseplants-from-stem-cuttings")):
                found = index.find(question)
                self.assertNotEqual(found["outcome"], "none", question)
                offered = {s["id"] for s in found["skills"]} | {k.split("/")[1] for s in found["skills"] for k in s["same_task"]}
                self.assertIn(skill, offered, question)


if __name__ == "__main__":
    unittest.main()
