"""German search terms for the bundled library: data hygiene and a few end-to-end German queries."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from poneglyph.index_search import _clean_terms  # noqa: E402
from poneglyph.cli import main  # noqa: E402

DATA = ROOT / "src" / "poneglyph" / "data"
LIBRARY = ROOT / "src" / "poneglyph" / "skill_library"
STOPWORDS = {"ab", "fuer", "als", "der", "die", "das", "den", "dem", "ein", "eine", "einen", "in", "im", "auf",
             "mit", "von", "zu", "und", "oder", "am", "an", "aus", "bei", "nach", "vor", "um", "ueber", "unter"}


def load(name: str) -> dict:
    return {k: v for k, v in json.loads((DATA / name).read_text(encoding="utf-8")).items() if not k.startswith("_")}


class GermanSynonymDataTests(unittest.TestCase):
    def test_keys_are_bundled_skills_without_duplicates(self):
        german = load("synonyms-de.json")
        bundled = {path.name for path in LIBRARY.iterdir() if path.is_dir()}
        self.assertEqual(set(german) - bundled, set())
        self.assertEqual(set(german) & set(load("synonyms.json")), set())

    def test_every_bundled_skill_has_search_terms(self):
        covered = set(load("synonyms.json")) | set(load("synonyms-de.json"))
        bundled = {path.name for path in LIBRARY.iterdir() if path.is_dir()}
        self.assertEqual(sorted(bundled - covered), [])

    def test_terms_survive_the_load_filter_and_avoid_stopwords_and_api(self):
        for skill, terms in load("synonyms-de.json").items():
            self.assertTrue(terms, skill)
            self.assertEqual(_clean_terms(terms), terms, skill)
            for term in terms:
                words = term.split()
                self.assertFalse(STOPWORDS & set(words), f"{skill}: {term}")
                self.assertNotIn("api", words, f"{skill}: {term}")


class GermanQueryTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        os.environ.pop("PONEGLYPH_SKILL_ROOT", None)
        os.environ["PONEGLYPH_CONFIG_DIR"] = tmp.name
        os.environ["PONEGLYPH_VAR"] = tmp.name

    def search(self, query: str) -> dict:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["search", query, "--json"]), 0)
        return json.loads(out.getvalue())

    def top(self, query: str) -> str:
        return self.search(query)["results"][0]["id"]

    def test_german_queries_find_the_skill(self):
        cases = {
            "Docker Image verkleinern": "write-small-secure-dockerfiles",
            "Merge Konflikte lösen": "resolve-git-merge-conflicts-safely",
            "Speicherplatz voll auf dem Server": "diagnose-disk-space-exhaustion",
            "Sitzungsprotokoll schreiben": "write-meeting-minutes",
            "MongoDB Injection verhindern": "prevent-nosql-injection",
        }
        for query, expected in cases.items():
            with self.subTest(query=query):
                self.assertEqual(self.top(query), expected)

    def test_generic_sign_words_keep_the_topic_skill_first(self):
        # Topic words alone, with "erkennen"/"Symptome", and with generic sign words
        # in either order must all name the same first-aid skill.
        cases = {
            "Schlaganfall": "recognize-stroke-signs-and-act-fast",
            "Schlaganfall erkennen": "recognize-stroke-signs-and-act-fast",
            "Schlaganfall Symptome": "recognize-stroke-signs-and-act-fast",
            "Schlaganfall Anzeichen": "recognize-stroke-signs-and-act-fast",
            "Anzeichen Schlaganfall": "recognize-stroke-signs-and-act-fast",
            "Schlaganfall Warnzeichen": "recognize-stroke-signs-and-act-fast",
            "Hitzschlag erkennen": "prevent-heat-exhaustion-and-recognize-heatstroke-warning-signs",
            "Hitzschlag Anzeichen": "prevent-heat-exhaustion-and-recognize-heatstroke-warning-signs",
            "Anzeichen Hitzschlag": "prevent-heat-exhaustion-and-recognize-heatstroke-warning-signs",
            "Hitzschlag Warnzeichen": "prevent-heat-exhaustion-and-recognize-heatstroke-warning-signs",
            "Unterkühlung aufwärmen": "recognize-hypothermia-stages-and-rewarm-safely",
            "Unterkühlung Anzeichen": "recognize-hypothermia-stages-and-rewarm-safely",
            "Anzeichen Unterkühlung": "recognize-hypothermia-stages-and-rewarm-safely",
            "Anaphylaxie Anzeichen": "recognize-anaphylaxis-and-use-an-epinephrine-auto-injector",
            "Krankheitszeichen Schlaganfall": "recognize-stroke-signs-and-act-fast",
        }
        for query, expected in cases.items():
            with self.subTest(query=query):
                found = self.search(query)
                self.assertTrue(found["results"], query)
                self.assertEqual(found["results"][0]["id"], expected)
                self.assertFalse(found["results"][0].get("low_confidence"), query)

    def test_generic_sign_word_with_nonsense_topic_is_no_match(self):
        for query in ("Anzeichen xyznonsense", "xyznonsense Anzeichen",
                      "Warnzeichen qwertzquark", "Krankheitszeichen zzzyyyxxx"):
            with self.subTest(query=query):
                found = self.search(query)
                self.assertEqual(found["results"], [])
                self.assertEqual(found.get("message"), "No matching skill found")


if __name__ == "__main__":
    unittest.main()
