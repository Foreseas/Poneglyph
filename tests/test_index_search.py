"""Search v2 of the skill index: folding, stemming, typos, compounds, lexicon, ranking."""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from index_helpers import IndexTestCase  # noqa: E402
from poneglyph.index_search import (  # noqa: E402
    DATA_DIR, IndexRanker, Lexicon, _max_typos, cognates, entry_flags, fold, is_filler, lexicon_files, load_lexicon,
    osa_distance, query_words, split_compound, stem, synonym_words, words,
)
from poneglyph.index import load_index  # noqa: E402
from poneglyph.search import QueryError  # noqa: E402
from poneglyph.sources import load_sources  # noqa: E402


def entry(key, kind="skill", **fields):
    source, _, id_ = key.partition("/")
    base = {"id": id_, "key": key, "kind": kind, "source": source, "title": fields.pop("title", id_),
            "description": "", "tags": [], "categories": [source], "body": "", "example_task": None}
    base.update(fields)
    return base


class FoldingAndStemming(unittest.TestCase):
    def test_fold_umlauts_case_and_accents(self):
        self.assertEqual(fold("Größe Übung Ärger"), "groesse uebung aerger")
        self.assertEqual(fold("Café"), "cafe")
        self.assertEqual(words("Passwörter-Speicher_neu"), ["passwoerter", "speicher", "neu"])
        self.assertEqual(stem(fold("für")), stem("fuer"))

    def test_stemmer_conflates_english_and_german_forms(self):
        for a, b in [("retries", "retry"), ("timeouts", "timeout"), ("logging", "logs"), ("bugs", "bug"),
                     ("zeitzonen", "zeitzone"), ("rechnungen", "rechnung"), ("abfragen", "abfrage"),
                     ("kleidung", "kleidungen"), ("passwoerter", "passwoertern")]:
            self.assertEqual(stem(a), stem(b), (a, b))
        self.assertEqual(stem("api"), "api")  # short words stay
        self.assertEqual(stem("x509"), "x509")  # non-alphabetic words stay

    def test_query_words_drop_stopwords_in_both_languages(self):
        self.assertEqual(query_words("wie kann ich die Kleidung für Anna finden"), ["kleidung", "anna", "finden"])
        self.assertEqual(query_words("the and"), ["the", "and"])  # only stopwords: keep them
        with self.assertRaises(QueryError):
            query_words("!!!")


class Typos(unittest.TestCase):
    def test_osa_distance(self):
        self.assertEqual(osa_distance("backoff", "backoff", 2), 0)
        self.assertEqual(osa_distance("retyr", "retry", 2), 1)  # transposition counts once
        self.assertEqual(osa_distance("klediung", "kleidung", 2), 1)
        self.assertEqual(osa_distance("kleidng", "kleidung", 2), 1)
        self.assertEqual(osa_distance("abc", "xyz", 1), 2)  # capped at limit + 1

    def test_max_typos_boundaries(self):
        self.assertEqual(_max_typos("abcd"), 0)
        self.assertEqual(_max_typos("abcde"), 1)
        self.assertEqual(_max_typos("abcdefg"), 1)
        self.assertEqual(_max_typos("abcdefgh"), 1)
        self.assertEqual(_max_typos("abcdefghi"), 1)
        self.assertEqual(_max_typos("abcdefghij"), 2)

    def test_len8_and_len9_distance_two_not_fuzzy(self):
        ranker = IndexRanker([
            entry("library/salaries", description="salaries and pay."),
            entry("library/following", description="following trends."),
        ])
        self.assertEqual(osa_distance("calories", "salaries", 3), 2)
        self.assertEqual(ranker._fuzzy("calories"), [])
        self.assertEqual(osa_distance("zoqlowing", "following", 3), 2)
        self.assertEqual(ranker._fuzzy("zoqlowing"), [])

    def test_len10_distance_two_still_fuzzy(self):
        ranker = IndexRanker([
            entry("library/programmer", description="programmer craft."),
        ])
        typo = "zzogrammer"
        self.assertEqual(osa_distance(typo, "programmer", 3), 2)
        self.assertEqual(ranker._fuzzy(typo), ["programmer"])

    def test_typo_query_finds_entry_but_real_words_are_not_typos(self):
        ranker = IndexRanker([
            entry("library/design-backoff-and-timeouts", description="Retry with exponential backoff and jitter."),
            entry("library/handle-time", description="Time zones and clocks."),
        ], body_vocabulary=["statte"])
        hits = ranker.rank("exponental backof")
        self.assertEqual(hits[0]["key"], "library/design-backoff-and-timeouts")
        self.assertEqual(ranker._fuzzy("jittr"), ["jitter"])
        self.assertEqual(ranker._fuzzy("abcd"), [])  # too short for typo matching
        # a word that exists in some body is taken as written, not corrected
        self.assertEqual([a.token for a in ranker._terms("statte")[0].alts], ["statte"])

    def test_compound_split(self):
        known = {"kleidung", "stil", "passwort", "speicher"}.__contains__
        self.assertEqual(split_compound("kleidungsstil", known), ["kleidung", "stil"])
        self.assertEqual(split_compound("passwortspeicher", known), ["passwort", "speicher"])
        self.assertIsNone(split_compound("kurz", known))


class LexiconTests(unittest.TestCase):
    def write(self, folder: Path, name: str, data) -> None:
        (folder / name).write_text(json.dumps(data), encoding="utf-8")

    def test_untrusted_terms_are_filtered(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.write(folder, "synonyms.json", {"_comment": ["x"], "classic-style": [
                "Kleidung", "outfit", 5, {"a": 1}, "<script>", "a" * 70, "one two three four five six", "ok term"]})
            self.write(folder, "glossary.json", {"pairs": [{"en": "clothing", "de": ["Kleidung", "Klamotten"]},
                                                          {"en": "broken"}, "junk"]})
            lexicon = load_lexicon(folder)
        self.assertEqual(lexicon.synonyms, {"classic-style": ["Kleidung", "outfit", "ok term"]})
        self.assertEqual(lexicon.translate("clothing"), {"kleidung", "klamotten"})
        self.assertEqual(lexicon.translate("Klamotten"), {"clothing"})
        self.assertTrue(lexicon.fingerprint)

    def test_curated_phrases_become_synonym_words(self):
        lexicon = Lexicon({"classic-style": ["Kleidung", "Herren Mode"]}, {stem("clothing"): {"kleidung"}})
        item = entry("workflows/classic-style", description="use this when searching clothing")
        self.assertEqual(synonym_words(item, lexicon), ["kleidung", "herren", "mode"])

    def test_overlaps_are_symmetric_and_bad_groups_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.write(folder, "overlaps.json", {"groups": [["a", "b"], ["b", "c", 5], ["alone"], "junk", 7]})
            lexicon = load_lexicon(folder)
        self.assertEqual(lexicon.overlaps, {"a": {"b"}, "b": {"a", "c"}, "c": {"b"}})

    def test_checked_in_overlaps_name_real_skills(self):
        library = {path.parent.name for path in (DATA_DIR.parent / "skill_library").glob("*/SKILL.md")}
        overlaps = load_lexicon(DATA_DIR).overlaps
        self.assertTrue(overlaps)
        self.assertLessEqual(set(overlaps), library)

    def test_checked_in_phrases_belong_to_real_skills(self):
        library = {path.parent.name for path in (DATA_DIR.parent / "skill_library").glob("*/SKILL.md")}
        self.assertEqual({key for key in load_lexicon(DATA_DIR).synonyms if key not in library}, set())

    def test_checked_in_lexicon_is_clean_and_outside_the_skill_library(self):
        self.assertNotIn("skill_library", str(DATA_DIR))
        lexicon = load_lexicon()
        self.assertIn("store-and-verify-passwords", lexicon.synonyms)
        self.assertIn("kleidung", lexicon.translate("clothing"))
        for terms in lexicon.synonyms.values():
            for term in terms:
                self.assertLessEqual(len(term), 60)


class Ranking(unittest.TestCase):
    def test_synonym_weighs_less_than_own_words_and_skills_beat_notes(self):
        lexicon = Lexicon({"own-words": [], "via-synonym": ["kleidung"]}, {})
        ranker = IndexRanker([
            entry("workflows/via-synonym", synonyms=["kleidung"]),
            entry("workflows/own-words", description="Kleidung kaufen"),
            entry("handbooks/note", kind="guide", description="Kleidung kaufen"),
        ], lexicon)
        hits = {h["key"]: h["score"] for h in ranker.rank("kleidung")}
        self.assertEqual(next(iter(hits)), "workflows/own-words")
        self.assertGreater(hits["workflows/own-words"], hits["workflows/via-synonym"])
        # the same words in a guide score below the skill (kind factor)
        self.assertGreater(hits["workflows/own-words"], hits["handbooks/note"])

    def test_drafts_and_superseded_notes_rank_lower(self):
        draft = entry("k/draft", kind="knowledge", description="zebra notes",
                      body="Status: draft. Not reviewed yet.\n")
        old = entry("k/old", kind="knowledge", title="Anleitung (ersetzt)", description="zebra notes")
        fresh = entry("k/fresh", kind="knowledge", description="zebra notes")
        for item in (draft, old, fresh):
            item.update(entry_flags(item))
        self.assertEqual(entry_flags(draft), {"draft": True, "superseded": False})
        self.assertEqual(entry_flags(old)["superseded"], True)
        ranker = IndexRanker([draft, old, fresh])
        self.assertEqual([h["key"] for h in ranker.rank("zebra")], ["k/fresh", "k/draft", "k/old"])

    def test_exact_id_query_wins(self):
        ranker = IndexRanker([entry("w/cheap-gate", description="gate"),
                              entry("w/other", description="cheap gate cheap gate", tags=["cheap", "gate"])])
        self.assertEqual(ranker.rank("cheap-gate")[0]["key"], "w/cheap-gate")

    def test_ranked_hits_omit_unused_foreign_terms(self):
        ranker = IndexRanker([entry("lib/descale-kettle", description="Descale a kettle.")])
        hits = ranker.rank("descale kettle")
        self.assertTrue(hits)
        for hit in hits:
            self.assertNotIn("foreign_terms", hit)
            self.assertIn("specific_hits", hit)
            self.assertIn("specific_terms", hit)


CLASSIC = """---
name: classic-style
description: >-
  use this when searching clothing, shoes or accessories for a user, so picks
  match a classic preppy style
---
# Klassischer-Stil
"""


class IndexSearchV2(IndexTestCase):
    def test_outfit_kleidung_finds_classic_style_first(self):
        self.write(self.workflows / "classic-style" / "SKILL.md", CLASSIC)
        index = load_index(refresh=True)
        for query in ("outfit kleidung", "Klamotten", "klediung stil", "kleidungsstil"):
            self.assertEqual(index.search(query)[0]["id"], "classic-style", query)

    def test_index_stores_synonyms_flags_and_vocabulary(self):
        self.write(self.workflows / "classic-style" / "SKILL.md", CLASSIC)
        self.write(self.tmp / "user-config" / "lexicon" / "synonyms.json",
                   json.dumps({"classic-style": ["Kleidung", "Klamotten"]}))
        index = load_index(refresh=True)
        item = index.resolve("classic-style")
        self.assertIn("kleidung", item["synonyms"])
        self.assertNotIn("expansions", item)  # translations are looked up at search time
        self.assertFalse(item["draft"])
        self.assertIn("lexicon", index.data)
        self.assertIsInstance(index.data["body_vocabulary"], list)


class QueryUnderstanding(unittest.TestCase):
    """How the words of a question are read before anything is ranked."""

    def ranker(self, *extra: dict, lexicon: Lexicon | None = None) -> IndexRanker:
        plain = [entry(f"lib/other-{n}", title=f"Unrelated topic {n}", description=f"Notes on subject {n}") for n in range(40)]
        return IndexRanker([*extra, *plain], lexicon or Lexicon())

    def test_everyday_words_name_no_topic(self):
        for word in ("morgen", "eigentlich", "everything", "usually", "7", "42"):
            self.assertTrue(is_filler(word), word)
        for word in ("passwort", "bad", "kind", "start", "2fa", "404"):  # Bad and Kind are nouns in German
            self.assertFalse(is_filler(word), word)
        hit = self.ranker(entry("lib/descale-kettle", description="Descale a kettle.")).rank("usually descale my kettle outdoors")[0]
        self.assertEqual((hit["specific_hits"], hit["specific_terms"]), (2, 3))  # outdoors is a word, not a filler

    def test_a_question_of_everyday_words_only_is_still_searched(self):
        terms = self.ranker()._terms("everything usually")
        self.assertEqual([term.filler for term in terms], [False, False])

    def test_two_words_an_entry_writes_as_one(self):
        ranker = self.ranker(entry("lib/recognize-heatstroke", description="Recognize heatstroke early."),
                             entry("lib/recognize-stroke", description="Recognize a stroke early."))
        self.assertEqual(ranker.rank("heat stroke")[0]["key"], "lib/recognize-heatstroke")
        self.assertEqual(ranker.rank("stroke")[0]["key"], "lib/recognize-stroke")

    def test_a_curated_phrase_beats_the_same_words_scattered(self):
        lexicon = Lexicon({"whole": ["night alarm chirps"], "scattered": ["night bus", "alarm clock", "bird chirps"]})
        entries = [entry(f"lib/{name}", synonyms=synonym_words({"id": name}, lexicon)) for name in ("whole", "scattered")]
        hits = {hit["key"]: hit for hit in self.ranker(*entries, lexicon=lexicon).rank("alarm chirps at night")}
        self.assertGreater(hits["lib/whole"]["score"], hits["lib/scattered"]["score"])
        self.assertEqual(hits["lib/whole"]["phrase_share"], 1.0)

    def test_a_single_word_is_no_phrase(self):
        lexicon = Lexicon({"request-hedging": ["hedge"]})
        ranker = self.ranker(entry("lib/request-hedging", synonyms=["hedge"]), lexicon=lexicon)
        self.assertEqual(ranker.rank("plant a hedge")[0]["phrase_share"], 0.0)

    def test_german_verbs_lead_to_their_english_cognates(self):
        vocabulary = ["normalize", "normalization", "invalidate", "invalidation", "replication", "partition", "valid", "part"]
        self.assertEqual(cognates("normalisierung", vocabulary), ["normalization", "normalize"])
        self.assertEqual(cognates("invalidiert", vocabulary), ["invalidate", "invalidation"])
        self.assertEqual(cognates("replizieren", vocabulary), ["replication"])
        self.assertEqual(cognates("partitionieren", vocabulary), ["partition"])
        self.assertEqual(cognates("papier", vocabulary), [])
        self.assertEqual(cognates("frieren", vocabulary), [])

    def test_unrelated_words_keep_their_own_stem(self):
        for one, other in (("rechnung", "rechner"), ("leiter", "leitung"), ("messer", "messen"), ("wartung", "warten"),
                           ("wandern", "wand"), ("shower", "show"), ("folder", "fold"), ("dresser", "dress")):
            self.assertNotEqual(stem(one), stem(other), (one, other))
        for one, other in (("rechnung", "rechnungen"), ("leiter", "leitern"), ("showers", "shower"), ("buchen", "buchung")):
            self.assertEqual(stem(one), stem(other), (one, other))


class LexiconFlags(unittest.TestCase):
    def test_flags_file_adds_site_specific_status_markers(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "flags.json").write_text(json.dumps({"draft": ["awaiting review", "("]}), encoding="utf-8")
            lexicon = load_lexicon(folder)
        self.assertEqual(lexicon.draft_patterns, ("awaiting review",))  # the invalid expression is dropped
        note = entry("k/note", kind="knowledge", body="Status: Awaiting review by the team.\n")
        self.assertEqual(entry_flags(note), {"draft": False, "superseded": False})
        self.assertEqual(entry_flags(note, lexicon), {"draft": True, "superseded": False})

    def test_user_config_lexicon_directory_is_merged(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp)
            (config / "lexicon").mkdir()
            (config / "lexicon" / "synonyms.json").write_text(json.dumps({"local-skill": ["zebra"]}), encoding="utf-8")
            with patch.dict(os.environ, {"PONEGLYPH_CONFIG_DIR": str(config)}):
                lexicon = load_lexicon()
                signature = lexicon_files()
        self.assertEqual(lexicon.synonyms["local-skill"], ["zebra"])
        self.assertIn("store-and-verify-passwords", lexicon.synonyms)
        self.assertTrue(any(name.endswith("synonyms.json") and "lexicon" in name for name, _, _ in signature))



class LazyBodyCountEquivalence(unittest.TestCase):
    def test_unicode_umlauts_diacritics_and_inflections_match_full_body(self):
        doc_entry = entry(
            "lib/unicode",
            body=(
                "Überprüfung von Passwörtern, Größe, Straße, Äpfel, Öl, Café, naïve, "
                "Façade, Cœur, Æther, Øresund, queries, retried, running, stopped."
            ),
        )
        ranker = IndexRanker([doc_entry])
        doc = ranker.docs["lib/unicode"]
        probe = [
            "ueberpruefung", "passwoerter", "groesse", "strasse", "aepfel", "oel",
            "cafe", "naive", "facade", "coeur", "aether", "oresund",
            "query", "retry", "run", "stop", "absentterm",
        ]
        for word in probe:
            st = stem(word)
            doc.body_counts = None
            lazy_val = ranker._body_count(doc, st)
            full_val = ranker._body(doc).get(st, 0)
            with self.subTest(word=word, stem=st):
                self.assertEqual(lazy_val, full_val)
                if word != "absentterm":
                    self.assertGreater(lazy_val, 0)


    def test_lazy_meta_postings_and_stem_suffix_table_consistency(self):
        from poneglyph.index_search import _DE_SUFFIXES, _OWN_STEMS, _english_stem, fold, words

        # ASCII fast path in words() matches fold()
        for sample in ("", "Hello-World 123", "Passwörter überprüfen", "café naïve"):
            self.assertEqual(words(sample), re.findall(r"[a-z0-9]+", fold(sample)))

        # Suffix-indexed stem() matches linear _DE_SUFFIXES scan
        probe_words = [
            "sicherungen", "möglichkeiten", "freundlichkeiten", "wohnung", "sicherheit",
            "sauberkeit", "vertraulich", "automatisch", "speichern", "beantragen",
            "benutzer", "kleines", "großem", "sprache", "steuern", "passwords",
            "bugs", "logs", "boss", "pass", "redis", "oauth", "json", "api",
        ]
        for w in probe_words:
            folded = fold(w)
            t = _english_stem(folded) if len(folded) > 3 and folded.isalpha() and not (
                len(folded) == 4 and folded.endswith("s") and not folded.endswith(("ss", "us", "is"))
            ) else None
            if len(folded) <= 3 or not folded.isalpha():
                expected = folded
            elif len(folded) == 4 and folded.endswith("s") and not folded.endswith(("ss", "us", "is")):
                expected = folded[:-1]
            else:
                expected = t
                for _ in range(2):
                    for suf in _DE_SUFFIXES:
                        if expected.endswith(suf) and len(expected) - len(suf) >= 4:
                            expected = expected[:-len(suf)]
                            break
                    else:
                        break
            self.assertEqual(stem(folded), _OWN_STEMS.get(folded, expected))

        # Lazy meta postings populate on demand and stay consistent across calls
        entries = [
            entry("lib/alpha", description="Password hashing with Argon2id", synonyms=["passwort", 123]),
            entry("lib/beta", description="Docker compose networking", synonyms=["container", None]),
        ]
        ranker = IndexRanker(entries)
        self.assertEqual(ranker._meta_postings, {})
        first = ranker.rank("password hashing", ["lib/alpha", "lib/beta"])
        second = ranker.rank("password hashing", ["lib/alpha", "lib/beta"])
        self.assertEqual(first, second)
        self.assertEqual(first[0]["key"], "lib/alpha")
        self.assertIn(stem("password"), ranker._meta_postings)


    def test_german_ascii_umlaut_transliteration_and_english_preservation(self):
        # ASCII transliterations (ae/oe/ue/ss) fold identically to German umlauts
        pairs = [
            ("Passwörter", "Passwoerter"),
            ("Änderung", "Aenderung"),
            ("Prüfung", "Pruefung"),
            ("Größe", "Groesse"),
            ("Straße", "Strasse"),
            ("Kündigung", "Kuendigung"),
            ("Verträge", "Vertraege"),
        ]
        for umlaut, ascii_form in pairs:
            self.assertEqual(fold(umlaut), fold(ascii_form))
            self.assertEqual(stem(fold(umlaut)), stem(fold(ascii_form)))

        # English words with ae/oe/ue/ss are never corrupted
        for word in ("queue", "blue", "issue", "true", "class", "pass"):
            self.assertEqual(fold(word), word)

    def test_german_compound_parts_receive_glossary_translation(self):
        lex = Lexicon(translations={
            stem("passwort"): {"password"},
            stem("richtlinie"): {"policy"},
        })
        entries = [
            entry("lib/password-policy", title="Enforce password policy", description="Rules for password policy"),
            *[entry(f"lib/other-{i}", title=f"Unrelated topic {i}", description=f"Notes on subject {i}") for i in range(12)],
        ]
        keys = [e["key"] for e in entries]
        ranker = IndexRanker(entries, lexicon=lex)
        hits = ranker.rank("Passwortrichtlinie", keys)
        self.assertTrue(hits)
        self.assertEqual(hits[0]["key"], "lib/password-policy")
        explained = ranker.explain("Passwortrichtlinie", keys)
        alt_tokens = {
            t["term"]: {a["token"] for a in t["alternatives"]}
            for t in explained["terms"]
        }
        self.assertIn("password", alt_tokens.get("passwort", set()))
        self.assertIn("policy", alt_tokens.get("richtlinie", set()))

    def test_body_vocabulary_matches_words_reference(self):
        from poneglyph.index_search import body_vocabulary, words
        samples = [
            "Passwörter schützen: Argon2id, scrypt, bcrypt, PBKDF2 und café-naïve!",
            "abc123 12345 short word5 alpha_beta gamma-delta Wohngeldantrag",
            "",
        ]
        expected = sorted({w for text in samples for w in words(text) if len(w) >= 5 and w.isalpha()})
        self.assertEqual(body_vocabulary(samples), expected)


    def test_exact_score_tie_prefers_broader_field_evidence(self):
        from unittest.mock import patch
        entries = [
            entry("lib/alpha-entry", title="Quantum widget", description="Quantum widget notes"),
            entry("lib/zeta-entry", title="Quantum widget", description="Quantum widget notes"),
            *[entry(f"lib/other-{i}", title=f"Other {i}", description=f"Unrelated {i}") for i in range(6)],
        ]
        ranker = IndexRanker(entries, lexicon=Lexicon())
        def fake_alt_score(doc, alt):
            if doc.key == "lib/alpha-entry":
                return 10.0, True, 2
            if doc.key == "lib/zeta-entry":
                return 10.0, True, 5
            return 0.0, False, 0
        with patch.object(ranker, "_alt_score", side_effect=fake_alt_score):
            hits = ranker.rank("quantum", [e["key"] for e in entries])
        self.assertEqual([h["key"] for h in hits[:2]], ["lib/zeta-entry", "lib/alpha-entry"])
        self.assertEqual(hits[0]["score"], hits[1]["score"])

if __name__ == "__main__":
    unittest.main()
