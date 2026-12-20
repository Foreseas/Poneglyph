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
from poneglyph.index import Ambiguous, NotFound, build_index, diff, index_path, load_index  # noqa: E402
from poneglyph.search import QueryError  # noqa: E402
from poneglyph.sources import SourceError, add_local_source, load_sources, remove_local_source  # noqa: E402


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
                             ([{"name": "a"}], "has no path"),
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


    def test_corrupt_or_malformed_stored_index_rebuilds_cleanly(self):
        from poneglyph.index import index_path, load_index, read_stored
        idx = load_index(refresh=True)
        stored = index_path()
        self.assertTrue(stored.is_file())
        # Truncated JSON
        stored.write_text('{"schema": 4, "entries": [', encoding="utf-8")
        self.assertIsNone(read_stored())
        rebuilt = load_index()
        self.assertEqual(len(rebuilt.entries), len(idx.entries))
        # Malformed entry field types (categories not a list)
        bad = json.loads(stored.read_text(encoding="utf-8"))
        bad["entries"][0]["categories"] = "not-a-list"
        stored.write_text(json.dumps(bad), encoding="utf-8")
        self.assertIsNone(read_stored())
        rebuilt2 = load_index()
        self.assertEqual(len(rebuilt2.entries), len(idx.entries))
        # Malformed sources entry
        bad2 = json.loads(stored.read_text(encoding="utf-8"))
        bad2["sources"] = ["not-a-dict"]
        stored.write_text(json.dumps(bad2), encoding="utf-8")
        self.assertIsNone(read_stored())
        rebuilt3 = load_index()
        self.assertEqual(len(rebuilt3.entries), len(idx.entries))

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


if __name__ == "__main__":
    unittest.main()
