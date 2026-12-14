"""Regression tests for the findings of a code review of search v2."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from index_helpers import IndexTestCase, cli_command, cli_env  # noqa: E402
import eval_search  # noqa: E402
from poneglyph import index_search  # noqa: E402
from poneglyph.index_search import IndexRanker, fold  # noqa: E402
from poneglyph.index import _snippet, lexicon, load_index  # noqa: E402
from poneglyph.search import QueryError  # noqa: E402
from poneglyph.sources import Source, iter_source_files  # noqa: E402


def entry(key, **fields):
    source, _, id_ = key.partition("/")
    base = {"id": id_, "key": key, "kind": "skill", "source": source, "title": id_, "description": "",
            "tags": [], "categories": [source], "body": "", "example_task": None, "shadowed_by": None}
    base.update(fields)
    return base


class QueryBounds(unittest.TestCase):  # finding 1
    def test_oversized_query_is_rejected_and_work_is_bounded(self):
        ranker = IndexRanker([entry("w/kleidung", description="Kleidung")])
        with self.assertRaises(QueryError):
            ranker.rank("a" * 5000)
        with self.assertRaises(QueryError):
            ranker.rank("x" * 100)  # only an oversized token: nothing searchable
        self.assertEqual(ranker.rank("kleidung " + "y" * 100)[0]["key"], "w/kleidung")  # long token ignored
        many = " ".join(f"wort{chr(97 + i // 26)}{chr(97 + i % 26)}x" for i in range(120))
        self.assertLessEqual(len(ranker._terms(many)), index_search.MAX_QUERY_TERMS)

    def test_idf_cache_is_bounded(self):
        ranker = IndexRanker([entry("w/a", description="alpha")])
        for number in range(index_search.IDF_CACHE_LIMIT + 50):
            ranker._idf_for(f"stem{number}")
        self.assertLessEqual(len(ranker._idf_cache), index_search.IDF_CACHE_LIMIT)


class ExactMatches(unittest.TestCase):  # finding 2
    def test_qualified_key_and_dotted_id_win_and_path_like_input_does_not(self):
        ranker = IndexRanker([
            entry("workflows/example", description="first"),
            entry("library/example", description="second", shadowed_by="workflows/example"),
            entry("library/dot.net", description="runtime"),
            entry("library/dotnet", description="dot net dot net dot net", tags=["dot", "net"]),
        ])
        self.assertEqual(ranker.rank("library/example")[0]["key"], "library/example")
        self.assertEqual(ranker.rank("example")[0]["key"], "workflows/example")  # bare id: the owner
        self.assertEqual(ranker.rank("dot.net")[0]["key"], "library/dot.net")
        plain = ranker.rank("example")[0]["score"]
        traversal = ranker.rank("../../example")[0]["score"]
        self.assertLess(traversal, plain)


class Unicode(unittest.TestCase):  # finding 3
    def test_decomposed_and_precomposed_spellings_fold_alike(self):
        composed = "Passwörter Größe Café"
        decomposed = unicodedata.normalize("NFD", composed)
        self.assertNotEqual(composed, decomposed)
        self.assertEqual(fold(composed), fold(decomposed))
        self.assertEqual(fold(decomposed), "passwoerter groesse cafe")


class LexiconSnapshot(unittest.TestCase):  # finding 7
    def test_edits_are_picked_up_and_hash_matches_parsed_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / "synonyms.json"
            path.write_text(json.dumps({"alpha": ["eins"]}), encoding="utf-8")
            with patch.object(index_search, "DATA_DIR", folder), patch("poneglyph.index._LEXICON", None):
                first = lexicon()
                self.assertEqual(first.synonyms, {"alpha": ["eins"]})
                path.write_text(json.dumps({"alpha": ["zwei"]}), encoding="utf-8")
                os.utime(path, ns=(10**18, 10**18))
                second = lexicon()
                self.assertEqual(second.synonyms, {"alpha": ["zwei"]})
                self.assertNotEqual(first.fingerprint, second.fingerprint)
            import hashlib
            digest = hashlib.sha256(b"synonyms.json\0" + path.read_bytes()).hexdigest()
            self.assertEqual(index_search.load_lexicon(folder).fingerprint, digest)


class EvalHarness(unittest.TestCase):  # findings 8, 9
    def test_qualified_expectations_match_keys(self):
        class Index:
            by_id = {"x": 1}
            by_key = {"library/x": 1, "workflows/x": 1}

            def search(self, query, limit=10):
                return [{"id": "x", "key": "workflows/x"}, {"id": "x", "key": "library/x"}]
        result = eval_search.evaluate([{"line": 1, "q": "x", "expect": ["library/x"], "bot": "", "lang": ""}], Index())
        self.assertEqual(result["rows"][0]["rank"], 2)

    def test_load_set_validates_rows_and_keeps_state_local(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "set.jsonl"
            path.write_text('Code-Snippet\n{"q": "a", "expect": ["x"]}\n```\n', encoding="utf-8")
            cases, skipped = eval_search.load_set(path)
            self.assertEqual(len(cases), 1)
            self.assertEqual(skipped, [1, 3])
            self.assertEqual(eval_search.load_set(path)[1], [1, 3])  # not accumulated across runs
            for text in ('[{"q": "a", "expect": ["x"]}]\n', '{"q": "a", "expect": ["x"],}\n',
                         '{"q": 5, "expect": ["x"]}\n', '{"q": "a", "expect": [1]}\n', '', 'Code-Snippet\n'):
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(SystemExit, msg=text):
                    eval_search.load_set(path)


class RawBytes(IndexTestCase):  # finding 10
    def test_open_raw_is_byte_exact_in_a_subprocess(self):
        samples = {
            "crlf": b"# CRLF\r\n\r\nline\r\n",
            "nofinal": b"# No final newline\n\ntext",
            "multi": b"# Many\n\ntext\n\n\n",
            "utf8": "# Umlaute\n\nGr\u00f6\u00dfe \u2014 caf\u00e9 \u65e5\u672c\n".encode("utf-8"),
            "invalid": b"# Bad\n\nbyte \xff\xfe here\n",
        }
        for name, data in samples.items():
            (self.guides / f"{name}.md").write_bytes(data)
        subprocess.run([*cli_command(), "update"], capture_output=True, check=True, env=cli_env())
        for name, data in samples.items():
            done = subprocess.run([*cli_command(), "open", name, "--raw"], capture_output=True, env=cli_env())
            self.assertEqual(done.returncode, 0, name)
            self.assertEqual(done.stdout, data, name)


class Delivery(IndexTestCase):  # finding 11
    def test_duplicate_bare_ids_are_both_delivered(self):
        self.write(self.library / "routine-cheap-gate-and-backoff" / "SKILL.md",
                   "---\nname: routine-cheap-gate-and-backoff\ndescription: copy in the library\n---\nother body\n")
        done = subprocess.run([sys.executable, str(ROOT / "tools" / "delivery_test.py")],
                              capture_output=True, text=True, env=cli_env())
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("3/3", done.stdout)


class Snippets(unittest.TestCase):  # finding 12
    def test_short_terms_match_whole_words_and_long_lines_are_centred(self):
        self.assertIn("git command", _snippet("a github line\nthe git command works", ["git"]))
        filler = "word " * 60
        line = filler + "the needle sits here " + filler
        shown = _snippet(line, ["needle"])
        self.assertIn("needle", shown)
        self.assertLessEqual(len(shown), 170)


class Revisions(unittest.TestCase):  # finding 13
    def test_only_superseded_revisions_are_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("a.md", "a-r1.md", "a-r2.md", "b-r1.md", "c.md", "c-r10.md", "d-r1.md", "d-r10.md", "e-r.md"):
                (root / name).write_text("x", encoding="utf-8")
            source = Source(name="n", path=str(root), patterns=("*.md",), drop_revisions=True)
            self.assertEqual([p.name for p in iter_source_files(source)],
                             ["a.md", "b-r1.md", "c.md", "d-r10.md", "e-r.md"])


if __name__ == "__main__":
    unittest.main()
