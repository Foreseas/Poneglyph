"""Hardening of the skill index, the command line and the MCP transport on isolated catalogs."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for directory in ("src", "tools"):
    if str(ROOT / directory) not in sys.path:
        sys.path.insert(0, str(ROOT / directory))

import delivery_test  # noqa: E402
import eval_search  # noqa: E402
from index_helpers import IndexTestCase, cli_command, cli_env  # noqa: E402
from poneglyph import cli, index  # noqa: E402
from poneglyph.index_search import Lexicon  # noqa: E402
from poneglyph.sources import SourceError, add_local_source, load_sources  # noqa: E402


def doc(slug, **options):
    item = dict(id=slug, key="library/" + slug, source="library", kind="skill",
                title=slug, description="", tags=[], categories=["library"],
                body="", path="example.md", modified="", version=None, shadowed_by=None, trust=None, topics=[])
    item.update(options)
    return item


class IndexHardeningTest(IndexTestCase):
    def command(self, *args):
        return subprocess.run([*cli_command(), *args], env=cli_env(), timeout=30, capture_output=True)

    def test_same_id_twice_in_one_source_gets_distinct_keys(self):
        for file, tag, body in (("x.md", "cats", "Apple"), ("y.md", "dogs", "Pear")):
            self.write(self.guides / file, f"---\nname: readme\ntags: [{tag}]\n---\n# {body}")
        catalog = index.load_index()
        pair = [e for e in catalog.list() if e["id"] == "readme"]
        self.assertEqual(len({e["key"] for e in pair}), 2)
        for entry in pair:
            self.assertTrue(entry["key"].startswith("handbooks/readme~"))
            self.assertEqual(catalog.open(entry["key"])["content"],
                             Path(entry["path"]).read_bytes().decode("utf-8"))
        self.assertEqual(len(catalog.search("pear")), 1)
        for name in ("readme", "handbooks/readme"):
            with self.assertRaises(index.Ambiguous):
                catalog.resolve(name)
        self.assertEqual(catalog.resolve("wardrobe")["key"], "handbooks/wardrobe")  # unique keys unchanged

    def test_concurrent_source_adds_keep_both(self):
        for name in ("one", "two"):
            (self.tmp / name).mkdir()
        ready, done = self.tmp / "ready", self.tmp / "done"
        # The first writer pauses after reading the list; without a lock the second
        # writer finishes meanwhile and the first one then overwrites it.
        code = (
            "import sys, time\n"
            "from pathlib import Path\n"
            "from poneglyph import sources\n"
            "folder, ready, done = map(Path, sys.argv[1:])\n"
            "write = sources._write_local\n"
            "def delay(data):\n"
            "    ready.touch()\n"
            "    deadline = time.monotonic() + 1\n"
            "    while not done.exists() and time.monotonic() < deadline:\n"
            "        time.sleep(0.01)\n"
            "    write(data)\n"
            "sources._write_local = delay\n"
            "sources.add_local_source(str(folder))\n"
        )
        command = [sys.executable, "-c", code, str(self.tmp / "one"), str(ready), str(done)]
        with subprocess.Popen(command, env=cli_env()) as first:
            deadline = time.monotonic() + 10
            while not ready.exists() and first.poll() is None and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(ready.exists())
            second = self.command("sources", "add", str(self.tmp / "two"))
            done.touch()
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual(first.wait(timeout=20), 0)
        self.assertEqual({s.name for s in load_sources() if s.origin == "local"}, {"one", "two"})

    @unittest.skipIf(os.name == "nt", "POSIX byte file names")
    def test_undecodable_file_name(self):
        path = os.fsencode(self.guides) + b"/odd-\xff.md"
        with open(path, "wb") as stream:
            stream.write(b"# Non-ASCII file name")
        result = self.command("list", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        entries = json.loads(result.stdout.decode("utf-8"))["entries"]
        self.assertIn(path, [os.fsencode(e["path"]) for e in entries])
        self.assertIn(path, [os.fsencode(e["path"]) for e in index.load_index().entries])

    def test_malformed_stored_index_is_rebuilt(self):
        for text in ("[]", '{"entries": [{}], "sources": []}', '{"entries": 3}'):
            self.write(index.index_path(), text)
            self.assertIsNone(index.read_stored())
            self.assertIn("wardrobe", index.load_index().by_id)
        self.write(index.index_path(), '{"entries":[{}]}')
        self.assertEqual(self.command("update", "--json").returncode, 0)

    def test_an_index_with_a_label_that_is_gone_is_rebuilt(self):
        """Older versions stored "not checked yet" for a skill without any check; now it has no label."""
        index.load_index()
        stored = json.loads(index.index_path().read_text(encoding="utf-8"))
        for entry in stored["entries"]:
            entry["trust"] = {"level": "unchecked", "text": "not checked yet"} if entry["kind"] == "skill" else None
        self.write(index.index_path(), json.dumps(stored))
        self.assertIsNone(index.read_stored())
        self.assertEqual({entry["trust"] for entry in index.load_index().entries}, {None})

    def test_file_edited_during_scan_is_not_stored_as_current(self):
        original = index._entry
        changed = False

        def edit(source, path):
            nonlocal changed
            result = original(source, path)
            if path.name == "wardrobe.md" and not changed:
                path.write_bytes(b"# Recently edited\n")
                changed = True
            return result

        with patch.object(index, "_entry", edit):
            index.build_index()
        self.assertTrue(changed)
        current = index.load_index()
        self.assertEqual(current.resolve("wardrobe")["title"], "Recently edited")
        self.assertFalse(current.open("wardrobe")["changed_since_index"])

    def test_names_are_not_aliased_through_the_slug(self):
        for file in ("foo-bar.md", "entry.md", "blue.md", "blue.md.md"):
            self.write(self.guides / file, file)
        catalog = index.load_index()
        for bad in ("foo/bar", "foo\\bar", "../blue", "!!!", "", "handbooks/unknown"):
            with self.assertRaises(index.NotFound, msg=bad):
                catalog.resolve(bad)
        self.assertEqual(catalog.resolve("blue.md")["path"], str(self.guides / "blue.md"))
        self.assertEqual(catalog.resolve(str(self.guides / "foo-bar.md"))["id"], "foo-bar")
        self.assertEqual(catalog.resolve("Foo_Bar")["id"], "foo-bar")  # a bare name still slugs
        with self.assertRaises(index.Ambiguous):
            catalog.resolve("SKILL.md")
        entry = catalog.resolve("design-backoff-and-timeouts")
        self.assertEqual(catalog.resolve(str(Path(entry["id"]) / "SKILL.md")), entry)

    def test_raw_open_is_exact_and_fails_when_the_file_is_gone(self):
        path = self.guides / "odd.md"
        path.write_bytes(b"---\ntitle: Odd\n---\n\xff\r\n")
        catalog = index.load_index()
        self.assertFalse(catalog.open("odd")["changed_since_index"])
        self.assertEqual(self.command("open", "odd", "--raw").stdout, path.read_bytes())
        path.unlink()
        for extra in (["--raw"], [], ["--json"]):
            out, err = io.StringIO(), io.StringIO()
            with patch.object(cli, "_index", return_value=catalog), redirect_stdout(out), redirect_stderr(err):
                code = cli.main(["open", "odd", *extra])
            self.assertEqual(code, 2, extra)
            if extra == ["--json"]:
                self.assertIn("cannot read", json.loads(out.getvalue())["error"])
            else:
                self.assertEqual(out.getvalue(), "")
                self.assertIn("cannot read", err.getvalue())

    def test_delivery_needs_the_intended_key(self):
        target = self.write(self.guides / "test.md", "right")
        entry = {"key": "library/tool", "id": "tool", "path": str(target)}

        def fake_run(command):
            if "search" in command:
                return subprocess.CompletedProcess(command, 0, b'{"results":[{"key":"workflows/tool","id":"tool"}]}')
            return subprocess.CompletedProcess(command, 0, b"right")

        with patch.object(delivery_test, "run", fake_run):
            self.assertFalse(delivery_test.check([], entry)["delivered"])

    def test_linked_folders_below_a_source_are_skipped(self):
        target = self.write(self.tmp / "outside" / "SKILL.md", "# Outside")
        try:
            (self.library / "shortcut").symlink_to(target.parent, target_is_directory=True)
        except (NotImplementedError, OSError):
            self.skipTest("directory links unavailable")
        self.assertNotIn("shortcut", index.load_index().by_id)

    def test_a_linked_source_root_is_still_indexed(self):
        link = self.tmp / "guides-link"
        try:
            link.symlink_to(self.guides, target_is_directory=True)
        except (NotImplementedError, OSError):
            self.skipTest("directory links unavailable")
        self.write_config([{"name": "linked", "path": str(link), "kind": "guide", "patterns": ["*.md"]}])
        self.assertIn("wardrobe", index.load_index().by_id)

    def test_configuration_errors_are_reported_not_raised(self):
        self.write_config([{"name": "a", "path": str(self.tmp), "patterns": "*.md"}])
        for command in (["list"], ["search", "alpha"], ["update"], ["open", "x"]):
            result = self.command(*command, "--json")
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("patterns", json.loads(result.stdout)["error"])
            self.assertNotIn(b"Traceback", result.stderr)
        result = self.command("list")
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"error:", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        self.write_config([])
        for pattern in ("bad**glob", "../*.md"):
            with self.assertRaises(SourceError):
                add_local_source(str(self.guides), patterns=[pattern])
        self.assertFalse((self.var / "sources.local.json").exists())
        self.assertIn("error", json.loads(self.command("open", "unknown", "--json").stdout))

    def test_a_wrong_command_line_is_json_when_json_is_asked_for(self):
        for command in (["find", "--limit", "x", "csv"], ["find"], ["serach", "csv"], ["setup", "--client", "foo"]):
            with self.subTest(command=command):
                result = self.command(*command, "--json")
                self.assertEqual(result.returncode, 2)
                self.assertTrue(json.loads(result.stdout)["error"])
                self.assertEqual(result.stderr, b"")
                result = self.command(*command)
                self.assertEqual((result.returncode, result.stdout), (2, b""))
                self.assertIn(b"usage: poneglyph", result.stderr)
        self.assertEqual(self.command("find", "--", "zebra", "--json").returncode, 0)  # key words, not an option

    def test_a_wrong_command_gets_a_useful_hint(self):
        for command, hint in ((["serach", "csv"], b"did you mean 'search'?"), (["find", "csv", "--kind", "skil"], b"did you mean 'skill'?"),
                              (["export csv files"], b'poneglyph find "KEY WORDS"')):
            with self.subTest(command=command):
                self.assertIn(hint, self.command(*command).stderr)
        self.assertIn("did you mean 'search'?", json.loads(self.command("serach", "--json").stdout)["error"])

    def test_sources_add_and_remove_answer_in_json(self):
        where = str(self.guides)
        for before, after in ((["--json"], []), ([], ["--json"])):
            with self.subTest(before=before):
                added = self.command("sources", *before, "add", where, "--name", "extra-notes", *after)
                self.assertEqual(json.loads(added.stdout)["added"]["name"], "extra-notes", added.stderr)
                again = self.command("sources", *before, "add", where, "--name", "extra-notes", *after)
                self.assertEqual(again.returncode, 2)
                self.assertIn("already exists", json.loads(again.stdout)["error"])
                listed = self.command("sources", *before, "list", *after)
                self.assertIn("extra-notes", [item["name"] for item in json.loads(listed.stdout)])
                removed = self.command("sources", *before, "remove", "extra-notes", *after)
                self.assertEqual(json.loads(removed.stdout)["removed"]["name"], "extra-notes", removed.stderr)

    def test_an_unknown_source_or_category_of_a_count_is_named(self):
        for command in (["categories"], ["categories", "--tags"], ["categories", "--topics"], ["tags"]):
            with self.subTest(command=command):
                result = self.command(*command, "--source", "nope")
                self.assertEqual(result.returncode, 0)
                self.assertIn(b"no source named 'nope'", result.stderr)
        self.assertIn(b"category or tag 'nope'", self.command("tags", "--category", "nope").stderr)
        self.assertEqual(self.command("tags", "--source", "library").stderr, b"")

    def test_status_patterns_are_independent(self):
        folder = self.tmp / "user-config" / "lexicon"
        patterns = ["(?i)pending", "(?P<flag>waiting)", "(?P<flag>queued)", "("]
        self.write(folder / "flags.json", json.dumps({"draft": patterns}))
        for label in ("pending", "waiting", "queued", "other"):
            self.write(self.guides / (label + ".md"), "# " + label)
        catalog = index.load_index()
        for label in ("pending", "waiting", "queued", "other"):
            self.assertEqual(catalog.resolve(label)["draft"], label != "other", label)

    def test_environment_sources_are_never_written(self):
        index.build_index()
        saved = index.index_path().read_bytes()
        sample = self.write(self.tmp / "extra" / "quartz.md", "# quartz")
        with patch.dict(os.environ, {"PONEGLYPH_EXTRA_SOURCES": str(sample.parent)}):
            self.assertIn("quartz", index.load_index().by_id)
            self.assertEqual(index.index_path().read_bytes(), saved)
            index.build_index()
            self.assertEqual(index.index_path().read_bytes(), saved)
            update = self.command("update", "--json")
            self.assertEqual(update.returncode, 0, update.stderr)
            self.assertFalse(json.loads(update.stdout)["written"])
            self.assertEqual(index.index_path().read_bytes(), saved)
        update = self.command("update", "--json")
        self.assertTrue(json.loads(update.stdout)["written"])

    def test_a_mere_mention_is_no_match_and_does_not_hide_one(self):
        pool = [doc(f"item-{n}") for n in range(38)]
        pool.append(doc("alternate", body="alpha bravo charlie delta"))  # mentions the words, names nothing
        query = "alpha bravo charlie delta"
        with patch.object(index, "lexicon", return_value=Lexicon()):
            self.assertEqual(index.Index({"entries": pool}).search(query), [])
            pool.append(doc("actual", tags=["alpha"], description="alpha bravo"))
            catalog = index.Index({"entries": pool})
            hits = catalog.search(query, limit=1)
            self.assertEqual([e["id"] for e in hits], ["actual"])
            self.assertTrue(hits[0]["low_confidence"])
            guide = catalog.guidance(query, hits)
            self.assertEqual(guide["reason"], "only_weak")
            self.assertEqual(guide["closest"][0]["id"], "library/actual")

    def test_eval_rejects_unusable_queries(self):
        for query in ("!!!", "q" * 1001):
            with self.assertRaisesRegex(SystemExit, "line 12"):
                eval_search.evaluate_negatives([{"line": 12, "q": query, "lang": "en"}],
                                               index.Index({"entries": []}))


class TransportHardeningTest(IndexTestCase):
    def serve(self, payload: bytes) -> list:
        process = subprocess.run([sys.executable, "-m", "poneglyph.mcp"], input=payload,
                                 env=cli_env(), timeout=20, capture_output=True)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertNotIn(b"Traceback", process.stderr)
        return [json.loads(line) for line in process.stdout.decode("utf-8").splitlines()]

    def test_undecodable_line_is_a_parse_error(self):
        messages = self.serve(b'\xff\n{"jsonrpc":"2.0","id":9,"method":"ping"}\n')
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]["error"]["code"], -32700)
        self.assertEqual((messages[1]["id"], messages[1]["result"]), (9, {}))

    def test_lone_surrogate_id_is_echoed_as_an_escape(self):
        messages = self.serve(b'{"jsonrpc":"2.0","id":"\\ud800","method":"ping"}\n'
                              b'{"jsonrpc":"2.0","id":9,"method":"ping"}\n')
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]["id"], "\ud800")
        self.assertEqual((messages[1]["id"], messages[1]["result"]), (9, {}))


    def test_update_pull_missing_git_and_timeout_fail_cleanly(self):
        import io
        import subprocess
        from contextlib import redirect_stderr, redirect_stdout
        from unittest.mock import patch
        from poneglyph.cli import main

        for side_effect, expected in (
            (FileNotFoundError("git"), "git executable not found"),
            (subprocess.TimeoutExpired(["git"], 30), "timed out"),
        ):
            out, err = io.StringIO(), io.StringIO()
            with patch("poneglyph.cli.subprocess.run", side_effect=side_effect), \
                 redirect_stdout(out), redirect_stderr(err):
                code = main(["update", "--pull", "--json"])
            self.assertEqual((code, err.getvalue()), (2, ""))
            payload = json.loads(out.getvalue())
            self.assertIn(expected, payload["error"])

    def test_sources_list_json_error_and_invalid_adhoc_paths(self):
        import io
        from contextlib import redirect_stderr, redirect_stdout
        from poneglyph.cli import main
        from poneglyph.sources import SourceError, add_local_source, adhoc_source

        # Corrupt sources.json -> sources list --json returns valid JSON error on stdout
        self.write(self.config, "{bad json")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["sources", "--json", "list"])
        self.assertEqual((code, err.getvalue()), (2, ""))
        self.assertIn("error", json.loads(out.getvalue()))

        # Empty or null-byte paths rejected as SourceError (not uncaught ValueError)
        for bad in ("", "   ", "foo\x00bar"):
            with self.assertRaises(SourceError):
                adhoc_source(bad)
            with self.assertRaises(SourceError):
                add_local_source(bad)


if __name__ == "__main__":
    unittest.main()
