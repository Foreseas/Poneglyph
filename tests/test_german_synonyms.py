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

    def top(self, query: str) -> str:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["search", query, "--json"]), 0)
        return json.loads(out.getvalue())["results"][0]["id"]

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


if __name__ == "__main__":
    unittest.main()
