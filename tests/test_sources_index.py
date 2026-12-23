"""Sources and the skill index: scanning, ids, categories, freshness, update."""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from index_helpers import NESTED_SKILL, IndexTestCase  # noqa: E402
from poneglyph import sources as sources_module  # noqa: E402
from poneglyph.index import Ambiguous, NotFound, build_index, diff, index_path, load_index, read_stored  # noqa: E402
from poneglyph.search import QueryError  # noqa: E402
from poneglyph.sources import (  # noqa: E402
    SourceError,
    _source_from,
    add_local_source,
    adhoc_source,
    load_sources,
    remove_local_source,
)


class SourceTests(IndexTestCase):
    def test_default_file_lists_only_the_bundled_library(self):
        os.environ.pop("PONEGLYPH_CONFIG")
        names = {s.name: s for s in load_sources()}
        self.assertEqual(list(names), ["library"])
        self.assertEqual(names["library"].root, sources_module.PACKAGE_DIR / "skill_library")
        self.assertEqual(names["library"].origin, "default")

    def test_user_config_adds_sources_after_the_defaults(self):
        os.environ.pop("PONEGLYPH_CONFIG")
        config_dir = self.tmp / "user-config"
        self.write(config_dir / "sources.json", json.dumps({"sources": [
            {"name": "team-notes", "path": str(self.tmp / "notes"), "kind": "knowledge",
             "patterns": ["*.md"], "exclude": ["_*"], "drop_revisions": True}]}))
        sources = load_sources()
        self.assertEqual([s.name for s in sources], ["library", "team-notes"])
        notes = sources[1]
        self.assertEqual((notes.origin, notes.exclude, notes.drop_revisions), ("user", ("_*",), True))
        self.assertEqual(sources_module.user_sources_path(), config_dir / "sources.json")
        with self.assertRaisesRegex(SourceError, "user-config source"):
            remove_local_source("team-notes")

    def test_config_dir_follows_the_environment(self):
        with patch.dict(os.environ, {"PONEGLYPH_CONFIG_DIR": ""}):
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(self.tmp / "xdg")}):
                self.assertEqual(sources_module.config_dir(), self.tmp / "xdg" / "poneglyph")
            os.environ.pop("XDG_CONFIG_HOME", None)
            self.assertEqual(sources_module.config_dir(), Path.home() / ".config" / "poneglyph")

    def test_var_dir_precedence_and_resolution(self):
        install = self.tmp / "install"
        install.mkdir()
        custom_var = self.tmp / "custom-var"
        xdg_state = self.tmp / "xdg-state"
        env = {
            "PONEGLYPH_VAR": str(custom_var),
            "XDG_STATE_HOME": str(xdg_state),
        }
        with patch.object(sources_module, "INSTALL_ROOT", install):
            (install / "pyproject.toml").write_text("", encoding="utf-8")
            with patch.dict(os.environ, env, clear=False):
                self.assertEqual(sources_module.var_dir(), custom_var)

        with patch.object(sources_module, "INSTALL_ROOT", install):
            (install / "pyproject.toml").write_text("", encoding="utf-8")
            with patch.dict(os.environ, {"PONEGLYPH_VAR": "", "XDG_STATE_HOME": str(xdg_state)}, clear=False):
                os.environ.pop("PONEGLYPH_VAR", None)
                self.assertEqual(sources_module.var_dir(), install / "var")

        installed = self.tmp / "site-packages-root"
        installed.mkdir()
        with patch.object(sources_module, "INSTALL_ROOT", installed):
            with patch.dict(os.environ, {"PONEGLYPH_VAR": "", "XDG_STATE_HOME": str(xdg_state)}, clear=False):
                os.environ.pop("PONEGLYPH_VAR", None)
                self.assertEqual(sources_module.var_dir(), xdg_state / "poneglyph")

        with patch.object(sources_module, "INSTALL_ROOT", installed):
            with patch.dict(os.environ, {"PONEGLYPH_VAR": ""}, clear=False):
                os.environ.pop("PONEGLYPH_VAR", None)
                os.environ.pop("XDG_STATE_HOME", None)
                self.assertEqual(sources_module.var_dir(), Path.home() / ".local" / "state" / "poneglyph")
            with patch.dict(os.environ, {"PONEGLYPH_VAR": "", "XDG_STATE_HOME": "   "}, clear=False):
                os.environ.pop("PONEGLYPH_VAR", None)
                self.assertEqual(sources_module.var_dir(), Path.home() / ".local" / "state" / "poneglyph")

    def test_add_and_remove_local_source(self):
        extra = self.tmp / "extra-knowledge"
        self.write(extra / "note.md", "# Note\n\nquokka facts")
        source = add_local_source(str(extra), category="notes")
        self.assertEqual((source.name, source.category, source.origin), ("extra-knowledge", "notes", "local"))
        self.assertTrue((self.var / "sources.local.json").is_file())
        self.assertIn("extra-knowledge", [s.name for s in load_sources()])
        with self.assertRaisesRegex(SourceError, "already exists"):
            add_local_source(str(extra))
        with self.assertRaisesRegex(SourceError, "default source"):
            remove_local_source("workflows")
        remove_local_source("extra-knowledge")
        self.assertNotIn("extra-knowledge", [s.name for s in load_sources()])
        with self.assertRaisesRegex(SourceError, "no local source"):
            remove_local_source("extra-knowledge")

    def test_invalid_config(self):
        for bad, message in (([{"name": "Bad Name", "path": "/x"}], "invalid source name"),
                             ([{"name": "a"}], "path must be a string"),
                             ([{"name": "a", "path": "/x", "kind": "other"}], "kind must be"),
                             ([{"name": "a", "path": "/x"}, {"name": "a", "path": "/y"}], "duplicate source name")):
            with self.subTest(message=message):
                self.write_config(bad)
                with self.assertRaisesRegex(SourceError, message):
                    load_sources()
        self.config.write_text("{broken", encoding="utf-8")
        with self.assertRaisesRegex(SourceError, "cannot read"):
            load_sources()

    def test_add_rejects_missing_directory(self):
        with self.assertRaisesRegex(SourceError, "not a directory"):
            add_local_source(str(self.tmp / "nope"))

    def test_add_local_source_derives_valid_names(self):
        for dirname, expected in (("_notes", "notes"), ("___", "source")):
            with self.subTest(dirname=dirname):
                folder = self.tmp / dirname
                folder.mkdir()
                self.write(folder / "note.md", "# note\n")
                source = add_local_source(str(folder))
                self.assertEqual(source.name, expected)
                remove_local_source(source.name)

        long_name = "a" * 80
        folder = self.tmp / long_name
        folder.mkdir()
        self.write(folder / "note.md", "# note\n")
        source = add_local_source(str(folder))
        self.assertLessEqual(len(source.name), 64)
        self.assertRegex(source.name, r"^[a-z0-9][a-z0-9._-]*$")
        remove_local_source(source.name)

    def test_adhoc_source_slug_normalization(self):
        root = self.tmp / "___adhoc-dir"
        root.mkdir()
        source = adhoc_source(str(root))
        self.assertLessEqual(len(source.name), 64)
        self.assertRegex(source.name, r"^extra[a-z0-9-]*$")

    def test_source_from_strict_field_types(self):
        base = {"name": "demo", "path": "/tmp/demo"}
        cases = [
            ({"name": None, "path": "/x"}, "name must be a string"),
            ({"name": 1, "path": "/x"}, "name must be a string"),
            ({"name": "ok", "path": 2}, "path must be a string"),
            ({"name": "ok", "path": "  "}, "has no path"),
            ({"name": "ok", "path": "/x\0y"}, "has no path"),
            ({"name": "ok", "path": "/x", "kind": 1}, "kind must be a string"),
            ({"name": "ok", "path": "/x", "category": []}, "category must be a string"),
            ({"name": "ok", "path": "/x", "description": False}, "description must be a string"),
            ({"name": "ok", "path": "/x", "drop_revisions": "true"}, "drop_revisions must be a boolean"),
            ({"name": "ok", "path": "/x", "drop_revisions": 1}, "drop_revisions must be a boolean"),
            ({"name": "ok", "path": "/x", "patterns": []}, "patterns must be"),
            ({"name": "ok", "path": "/x", "patterns": False}, "patterns must be"),
            ({"name": "ok", "path": "/x", "patterns": ""}, "patterns must be"),
            ({"name": "ok", "path": "/x", "exclude": False}, "exclude must be"),
            ({"name": "ok", "path": "/x", "exclude": 0}, "exclude must be"),
        ]
        for data, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(SourceError, message):
                    _source_from({**base, **data}, "test")
        empty_exclude = _source_from({**base, "exclude": []}, "test")
        self.assertEqual(empty_exclude.exclude, ())

    def test_deeply_nested_sources_json_raises_source_error(self):
        depth = 10_000
        nested = "[" * depth + "1" + "]" * depth
        bad = self.tmp / "nested.json"
        bad.write_text(f'{{"sources": {nested}}}', encoding="utf-8")
        with patch.dict(os.environ, {"PONEGLYPH_CONFIG": str(bad)}, clear=False):
            with self.assertRaisesRegex(SourceError, "cannot read"):
                load_sources()


class IndexTests(IndexTestCase):
    def test_build_scans_sources_with_patterns_and_excludes(self):
        data = build_index()
        keys = sorted(e["key"] for e in data["entries"])
        self.assertEqual(keys, ["handbooks/wardrobe", "library/design-backoff-and-timeouts",
                                "workflows/routine-cheap-gate-and-backoff"])
        self.assertEqual(data["problems"][0]["source"], "missing")
        self.assertTrue(index_path().is_file())
        entry = next(e for e in data["entries"] if e["id"] == "routine-cheap-gate-and-backoff")
        self.assertEqual(entry["kind"], "skill")
        self.assertEqual(entry["categories"], ["workflow"])
        self.assertTrue(entry["description"].startswith("use this on any scheduled routine"))
        self.assertEqual(entry["title"], "Routine Cheap Gate & Blockade Backoff")
        guide = next(e for e in data["entries"] if e["id"] == "wardrobe")
        self.assertEqual((guide["kind"], guide["title"]), ("guide", "Wardrobe guide"))
        self.assertEqual(guide["description"], "This guide helps with choosing clothing for travel.")
        library = next(e for e in data["entries"] if e["source"] == "library")
        self.assertEqual((library["version"], library["tags"]), ("1.0.0", ["retries", "timeouts", "resilience"]))
        self.assertEqual(library["example_task"], "Add retries to an HTTP client")

    def test_tolerant_frontmatter_ids_and_categories(self):
        self.write(self.workflows / "fancy" / "SKILL.md", NESTED_SKILL)
        entry = load_index().resolve("fancy-skill-name")
        self.assertEqual(entry["title"], "Fancy skill")
        self.assertEqual(entry["categories"], ["workflow", "ops", "routines"])
        self.assertEqual(entry["tags"], ["alpha", "beta"])
        self.assertEqual(entry["version"], "2")

    def test_duplicate_ids_are_shadowed_but_reachable_by_key(self):
        self.write(self.library / "routine-cheap-gate-and-backoff" / "SKILL.md",
                   "---\nname: routine-cheap-gate-and-backoff\ndescription: copy\n---\nother\n")
        index = load_index()
        with self.assertRaises(Ambiguous) as caught:
            index.resolve("routine-cheap-gate-and-backoff")
        self.assertEqual([c["key"] for c in caught.exception.candidates],
                         ["workflows/routine-cheap-gate-and-backoff", "library/routine-cheap-gate-and-backoff"])
        shadowed = index.resolve("library/routine-cheap-gate-and-backoff")
        self.assertEqual(shadowed["shadowed_by"], "workflows/routine-cheap-gate-and-backoff")

    def test_search_ranks_and_filters(self):
        index = load_index()
        hits = index.search("cheap gate routine")
        self.assertEqual(hits[0]["id"], "routine-cheap-gate-and-backoff")
        self.assertIsInstance(hits[0]["score"], int)
        self.assertTrue(hits[0]["snippet"])
        self.assertEqual([h["id"] for h in index.search("backoff jitter", source="library")],
                         ["design-backoff-and-timeouts"])
        self.assertEqual(index.search("backoff", category="handbook"), [])
        self.assertEqual([h["id"] for h in index.search("resilience", category="resilience")],
                         ["design-backoff-and-timeouts"])
        self.assertEqual([h["id"] for h in index.search("Kleidung", kind="guide")], ["wardrobe"])
        self.assertEqual(index.search("Kleidung", kind="skill"), [])
        with self.assertRaises(QueryError):
            index.search("!!!")

    def test_open_reads_live_file_and_flags_changes(self):
        index = load_index()
        opened = index.open("wardrobe")
        self.assertEqual(opened["content"], (self.guides / "wardrobe.md").read_text(encoding="utf-8"))
        self.assertFalse(opened["changed_since_index"])
        (self.guides / "wardrobe.md").write_text("# changed\n", encoding="utf-8")
        self.assertTrue(index.open("handbooks/wardrobe")["changed_since_index"])
        self.assertEqual(index.open(str(self.guides / "wardrobe.md"))["id"], "wardrobe")
        with self.assertRaises(NotFound) as caught:
            index.open("routine-cheap-gate")
        self.assertIn("routine-cheap-gate-and-backoff", caught.exception.suggestions)

    def test_new_skill_is_picked_up_without_update(self):
        self.assertEqual(len(load_index().entries), 3)
        self.write(self.workflows / "brand-new" / "SKILL.md", "---\nname: brand-new\ndescription: fresh\n---\nnarwhal\n")
        index = load_index()
        self.assertEqual(index.search("narwhal")[0]["id"], "brand-new")
        stored = json.loads(index_path().read_text(encoding="utf-8"))
        self.assertEqual(len(stored["entries"]), 4)

    def test_signature_tracks_edits(self):
        first = load_index().data["signature"]
        path = self.workflows / "routine-cheap-gate-and-backoff" / "SKILL.md"
        stamp = path.stat().st_mtime_ns + 5_000_000_000
        os.utime(path, ns=(stamp, stamp))
        self.assertNotEqual(load_index().data["signature"], first)

    def test_adhoc_sources_are_not_written(self):
        extra = self.tmp / "adhoc"
        self.write(extra / "thing" / "SKILL.md", "---\nname: adhoc-thing\ndescription: d\n---\nplatypus\n")
        build_index()
        before = index_path().read_bytes()
        index = load_index([str(extra)])
        self.assertEqual(index.search("platypus")[0]["source"], "extra-adhoc")
        self.assertEqual(index_path().read_bytes(), before)

    def test_categories_and_diff(self):
        index = load_index()
        categories = {c["category"]: c for c in index.categories()}
        self.assertEqual(categories["workflow"]["entries"], 1)
        self.assertEqual(categories["handbook"]["sources"], ["handbooks"])
        self.assertIn(("retries", 1), index.tags())
        old = index.data
        (self.guides / "wardrobe.md").write_text("# new text\n", encoding="utf-8")
        self.write(self.guides / "added.md", "# Added\n")
        new = build_index()
        self.assertEqual(diff(old, new), {"added": ["handbooks/added"], "removed": [],
                                          "changed": ["handbooks/wardrobe"]})

    def test_links_and_hidden_files_are_skipped(self):
        self.write(self.guides / ".hidden.md", "# hidden")
        try:
            os.symlink(self.guides / "wardrobe.md", self.guides / "link.md")
        except (OSError, NotImplementedError):
            pass
        ids = {e["id"] for e in build_index()["entries"]}
        self.assertNotIn("link", ids)
        self.assertNotIn("hidden", ids)


    def _write_stored_index(self, mutate):
        idx = load_index(refresh=True)
        stored = index_path()
        self.assertTrue(stored.is_file())
        payload = json.loads(stored.read_text(encoding="utf-8"))
        mutate(payload)
        stored.write_text(json.dumps(payload), encoding="utf-8")
        return idx, stored

    def test_fresh_stored_index_passes_read_stored_including_variant(self):
        idx = load_index(refresh=True)
        stored = index_path()
        payload = json.loads(stored.read_text(encoding="utf-8"))
        entry = next(e for e in payload["entries"] if e["id"] == "wardrobe")
        entry["variant"] = {"family": "ui-visual-style", "name": "retro", "default": True}
        stored.write_text(json.dumps(payload), encoding="utf-8")
        reread = read_stored()
        self.assertIsNotNone(reread)
        self.assertEqual(reread, payload)
        self.assertEqual(len(load_index().entries), len(idx.entries))

    def test_corrupt_or_malformed_stored_index_rebuilds_cleanly(self):
        idx = load_index(refresh=True)
        stored = index_path()
        self.assertTrue(stored.is_file())
        stored.write_text('{"schema": 4, "entries": [', encoding="utf-8")
        self.assertIsNone(read_stored())
        self.assertEqual(len(load_index().entries), len(idx.entries))

        cases = [
            lambda p: p.update({"schema": True}),
            lambda p: p["sources"].__setitem__(0, {"name": "x", "path": "/x", "entries": True, "exists": True}),
            lambda p: p["sources"].__setitem__(0, {"name": "x", "exists": True, "entries": 0}),
            lambda p: p["sources"].__setitem__(0, {"name": "x", "path": "/x", "entries": 0}),
            lambda p: p["sources"].__setitem__(0, {"name": "x", "path": "/x", "entries": 0, "exists": "yes"}),
            lambda p: p["entries"][0].__setitem__("categories", ["ok", 1]),
            lambda p: p["entries"][0].__setitem__("tags", [False]),
            lambda p: p["entries"][0].__setitem__("path", 99),
            lambda p: p["entries"][0].__setitem__("sha256", []),
            lambda p: p["entries"][0].__setitem__("modified", {}),
            lambda p: p["entries"][0].__setitem__("version", True),
            lambda p: p["entries"][0].__setitem__("shadowed_by", 123),
            lambda p: p["entries"][0].__setitem__("variant", {"family": "a"}),
            lambda p: p["entries"][0].__setitem__("variant", {"family": "a", "name": "b", "default": "yes"}),
            lambda p: p.__setitem__("body_vocabulary", "words"),
            lambda p: p.__setitem__("body_vocabulary", ["a", None]),
            lambda p: p.__setitem__("problems", [{"source": "x"}, "bad"]),
            lambda p: p["entries"].append(dict(p["entries"][0], key=p["entries"][0]["key"])),
        ]
        for mutate in cases:
            with self.subTest(mutate=mutate.__doc__ or mutate):
                idx2, stored_path = self._write_stored_index(mutate)
                self.assertIsNone(read_stored())
                self.assertEqual(len(load_index().entries), len(idx2.entries))

        with patch("poneglyph.index.json.loads", side_effect=RecursionError):
            self.assertIsNone(read_stored())
        self.assertEqual(len(load_index().entries), len(idx.entries))

    def test_lazy_body_count_matches_full_body_for_y_stems(self):
        from poneglyph.index_search import IndexRanker, stem
        entries = [{
            "key": "lib/sql", "id": "sql", "title": "SQL", "description": "Database notes",
            "tags": [], "categories": ["db"], "kind": "skill",
            "body": "Optimize slow queries and retried jobs carefully.",
        }]
        ranker = IndexRanker(entries)
        doc = ranker.docs["lib/sql"]
        self.assertEqual(ranker._body_count(doc, stem("query")), 1)
        self.assertEqual(ranker._body_count(doc, stem("retry")), 1)
        self.assertEqual(ranker._body_count(doc, stem("nonexistent")), 0)


    def test_sources_check_healthy_and_issues_read_only(self):
        import io
        from contextlib import redirect_stderr, redirect_stdout
        from poneglyph.cli import main as cli_main
        from poneglyph.sources import check_sources, local_sources_path

        def run_cli(*argv: str) -> tuple[int, str, str]:
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = cli_main(list(argv))
            return code, out.getvalue(), err.getvalue()

        # Default IndexTestCase has a missing source -> exit 1 with missing_directory
        code, raw, err = run_cli("sources", "check", "--json")
        self.assertEqual((code, err), (1, ""))
        report = json.loads(raw)
        self.assertFalse(report["ok"])
        self.assertEqual(report["sources_checked"], 4)
        self.assertEqual([i["code"] for i in report["issues"]], ["missing_directory"])
        self.assertEqual(report["issues"][0]["source"], "missing")
        # Strictly read-only: var dir and local sources file were not created
        self.assertFalse(local_sources_path().exists())

        # Healthy configuration -> exit 0 in both text and --json
        self.write_config([
            {"name": "workflows", "path": str(self.workflows), "kind": "skill"},
            {"name": "library", "path": str(self.library), "kind": "skill", "patterns": ["*/SKILL.md"]},
            {"name": "handbooks", "path": str(self.guides), "kind": "guide", "patterns": ["*.md"]},
        ])
        code, out, err = run_cli("sources", "check")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("ok: 3 source(s) healthy, 0 issues", out)

        code, raw, err = run_cli("sources", "--json", "check")
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(json.loads(raw)["ok"])

        # Overlapping roots, non-directory path, duplicate source name, and broken symlinks
        file_as_dir = self.tmp / "not-a-dir.txt"
        file_as_dir.write_text("hello", encoding="utf-8")
        nested_dir = self.guides / "nested"
        nested_dir.mkdir(exist_ok=True)
        broken_root = self.tmp / "broken-root"
        broken_nested = self.guides / "dangling.md"
        can_symlink = True
        try:
            broken_root.symlink_to(self.tmp / "does-not-exist-target")
            broken_nested.symlink_to(self.tmp / "also-missing.md")
        except OSError:
            can_symlink = False

        bad_sources = [
            {"name": "handbooks", "path": str(self.guides), "kind": "guide"},
            {"name": "handbooks", "path": str(nested_dir), "kind": "guide"},
            {"name": "file-src", "path": str(file_as_dir), "kind": "knowledge"},
            {"name": "gone", "path": str(self.tmp / "no-such-dir"), "kind": "knowledge"},
        ]
        if can_symlink:
            bad_sources.append({"name": "bad-link", "path": str(broken_root), "kind": "knowledge"})
        self.write_config(bad_sources)

        report = check_sources()
        self.assertFalse(report["ok"])
        codes = {i["code"] for i in report["issues"]}
        self.assertIn("duplicate_name", codes)
        self.assertIn("overlapping_roots", codes)
        self.assertIn("unreadable_path", codes)
        self.assertIn("missing_directory", codes)
        if can_symlink:
            self.assertIn("broken_symlink", codes)
            broken_paths = {i["path"] for i in report["issues"] if i["code"] == "broken_symlink"}
            self.assertIn(str(broken_root), broken_paths)
            self.assertIn(str(broken_nested), broken_paths)

        # Text output reports each issue and exits 1
        code, text_out, err = run_cli("sources", "check")
        self.assertEqual((code, err), (1, ""))
        self.assertIn("[duplicate_name]", text_out)
        self.assertIn("[overlapping_roots]", text_out)
        self.assertIn("[missing_directory]", text_out)


    def test_category_counts_filters(self):
        index = load_index()
        self.assertEqual(index.category_counts(), index.categories())
        filtered = index.category_counts(source="handbooks")
        self.assertTrue(filtered)
        self.assertTrue(all(item["sources"] == ["handbooks"] for item in filtered))
        self.assertEqual(index.category_counts(source="nonexistent"), [])
        limited = index.category_counts(source="handbooks", limit=1)
        self.assertEqual(len(limited), 1)
        self.assertEqual(index.category_counts(min_entries=999), [])

if __name__ == "__main__":
    unittest.main()
