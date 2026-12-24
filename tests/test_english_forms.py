"""English words that no suffix rule joins: nouns and their verbs, two spellings, open and closed compounds."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.english import SAME_WORD, closed_compounds  # noqa: E402
from poneglyph.index import load_index  # noqa: E402
from poneglyph.index_search import stem, words  # noqa: E402


class WordPairs(unittest.TestCase):
    def test_noun_and_verb_share_a_stem(self):
        for noun, verb in (("preparation", "prepare"), ("validations", "validating"), ("cancellation", "cancelled"),
                           ("maintenance", "maintain"), ("removal", "removed"), ("migrationen", "migrate")):
            self.assertEqual(stem(noun), stem(verb), noun)

    def test_both_spellings_share_a_stem(self):
        for british, american in (("organised", "organize"), ("colours", "color"), ("analysing", "analyze"), ("mouldy", "moldy")):
            self.assertEqual(stem(british), stem(american), british)

    def test_look_alikes_stay_apart(self):
        for left, right in (("station", "state"), ("mission", "miss"), ("commitment", "commit"), ("reaction", "react"),
                            ("installment", "install"), ("coverage", "cover"), ("documentation", "documents")):
            self.assertNotEqual(stem(left), stem(right), left)

    def test_the_list_is_plain_and_not_chained(self):
        for word, same in SAME_WORD.items():
            self.assertTrue(word.isascii() and word.isalpha() and word == word.lower(), word)
            self.assertNotIn(same, SAME_WORD, word)
            self.assertEqual(stem(word), stem(same), word)


class Compounds(unittest.TestCase):
    def test_hyphens_and_phrasal_verbs(self):
        self.assertEqual(closed_compounds("designing sign-up forms and wi-fi"), ["signup", "wifi"])
        self.assertEqual(closed_compounds("set up a router and back up photos"), ["setup", "backup"])
        self.assertEqual(closed_compounds("a step-by-step guide, look up"), ["lookup"])
        self.assertEqual(closed_compounds("based on it, hold on"), [])

    def test_the_index_answers_both_spellings(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"PONEGLYPH_VAR": tmp, "PONEGLYPH_CONFIG_DIR": tmp + "/none"}):
            index = load_index(refresh=True)
            for question, skill in (("store user passwords in our signup", "store-and-verify-passwords"),
                                    ("media interview preparation", "prepare-for-media-and-journalist-interviews"),
                                    ("request payload validation", "validate-request-payloads-strictly")):
                self.assertEqual(index.search(question, limit=1)[0]["id"], skill, question)
            self.assertIn("signup", {word for word in index._ranker.meta_vocab})
        self.assertNotIn("signup", words("sign-up"))  # only entries carry the closed form


if __name__ == "__main__":
    unittest.main()
