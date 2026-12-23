"""The index and the local source list hold copies of private notes: owner-only files, atomic replace."""

from __future__ import annotations

import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.sources import write_private  # noqa: E402


def mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


@unittest.skipIf(os.name == "nt", "POSIX permission bits")
class PrivateStateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        old = os.umask(0o022)
        self.addCleanup(os.umask, old)

    def test_new_file_and_new_state_directory_are_owner_only(self):
        target = self.root / "var" / "index.json"
        write_private(target, "{}")
        self.assertEqual(target.read_text(encoding="utf-8"), "{}")
        self.assertEqual(mode(target), 0o600)
        self.assertEqual(mode(target.parent), 0o700)

    def test_replacing_a_readable_file_drops_group_and_other_bits(self):
        target = self.root / "index.json"
        target.write_text("old", encoding="utf-8")
        target.chmod(0o644)
        write_private(target, "new")
        self.assertEqual(target.read_text(encoding="utf-8"), "new")
        self.assertEqual(mode(target), 0o600)

    def test_a_failed_write_keeps_the_previous_file(self):
        target = self.root / "index.json"
        write_private(target, "good")
        with patch("poneglyph.sources.os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                write_private(target, "bad")
        self.assertEqual(target.read_text(encoding="utf-8"), "good")
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["index.json"])

    def test_the_index_and_the_source_list_are_written_owner_only(self):
        from poneglyph.index import load_index
        from poneglyph.sources import add_local_source, local_sources_path
        notes = self.root / "notes"
        notes.mkdir()
        (notes / "note.md").write_text("# Private note\n\nSecret plan.\n", encoding="utf-8")
        (notes / "note.md").chmod(0o600)
        env = {"PONEGLYPH_CONFIG_DIR": str(self.root / "config"), "PONEGLYPH_VAR": str(self.root / "state")}
        with patch.dict(os.environ, env):
            add_local_source(str(notes), name="notes", kind="knowledge")
            load_index(refresh=True)
            self.assertEqual(mode(local_sources_path()), 0o600)
            stored = [p for p in (self.root / "state").rglob("*.json") if p != local_sources_path()]
            self.assertTrue(stored)
            for path in stored:
                self.assertEqual(mode(path), 0o600, path)



class AtomicWriteAndConfigHardeningTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_write_private_calls_fsync_before_replace(self):
        target = self.root / "sources.local.json"
        events: list[str] = []
        real_fsync = os.fsync
        real_replace = os.replace

        def tracking_fsync(fd):
            events.append("fsync")
            return real_fsync(fd)

        def tracking_replace(src, dst):
            events.append("replace")
            return real_replace(src, dst)

        with patch("poneglyph.sources.os.fsync", side_effect=tracking_fsync), \
             patch("poneglyph.sources.os.replace", side_effect=tracking_replace):
            write_private(target, '{"sources": []}\n')

        self.assertEqual(events, ["fsync", "replace"])
        self.assertEqual(target.read_text(encoding="utf-8"), '{"sources": []}\n')

    def test_write_private_fsync_failure_cleans_up_temp_and_preserves_target(self):
        target = self.root / "index.json"
        write_private(target, '{"ok": true}')
        with patch("poneglyph.sources.os.fsync", side_effect=OSError("io error")):
            with self.assertRaises(OSError):
                write_private(target, '{"ok": false}')
        self.assertEqual(target.read_text(encoding="utf-8"), '{"ok": true}')
        self.assertEqual([p.name for p in self.root.iterdir()], ["index.json"])

    def test_write_private_encode_failure_leaves_no_temp_file(self):
        target = self.root / "sources.local.json"
        with self.assertRaises(UnicodeEncodeError):
            write_private(target, "bad surrogate: \ud800", errors="strict")
        self.assertFalse(target.exists())
        self.assertEqual(list(self.root.iterdir()), [])

    def test_load_index_handles_publish_oserror_without_rescanning(self):
        from poneglyph import index as idx_mod
        from poneglyph.sources import add_local_source

        notes = self.root / "notes"
        notes.mkdir()
        (notes / "alpha.md").write_text("# Alpha\n\nBody text.\n", encoding="utf-8")
        env = {"PONEGLYPH_CONFIG_DIR": str(self.root / "cfg"), "PONEGLYPH_VAR": str(self.root / "var")}
        scan_calls = 0
        real_scan = idx_mod._scan

        def counting_scan(sources, before):
            nonlocal scan_calls
            scan_calls += 1
            return real_scan(sources, before)

        with patch.dict(os.environ, env):
            add_local_source(str(notes), name="notes", kind="knowledge")
            with patch("poneglyph.index._scan", side_effect=counting_scan), \
                 patch("poneglyph.index._publish", side_effect=OSError("read-only")):
                loaded = idx_mod.load_index(refresh=True, write=True)
        self.assertEqual(scan_calls, 1)
        self.assertTrue(any(e["source"] == "notes" for e in loaded.entries))

    def test_malformed_user_sources_json_raises_source_error(self):
        from poneglyph.sources import SourceError, load_sources

        cases = [
            "{not json",
            "42",
            '{"sources": "not-a-list"}',
            '{"sources": [123]}',
            '{"sources": [{"name": "ok"}]}',
            '{"sources": [{"name": "ok", "path": "/tmp", "kind": "unknown"}]}',
            '{"sources": [{"name": "ok", "path": "/tmp", "drop_revisions": "yes"}]}',
            '{"sources": [{"name": "ok", "path": "/tmp", "patterns": ["../escape.md"]}]}',
        ]
        cfg_dir = self.root / "cfg"
        cfg_dir.mkdir()
        env = {"PONEGLYPH_CONFIG_DIR": str(cfg_dir), "PONEGLYPH_VAR": str(self.root / "var")}
        for raw in cases:
            (cfg_dir / "sources.json").write_text(raw, encoding="utf-8")
            with patch.dict(os.environ, env):
                with self.assertRaises(SourceError, msg=f"case did not fail: {raw}"):
                    load_sources()

    def test_unicode_paths_in_sources_and_index(self):
        from poneglyph.index import load_index
        from poneglyph.sources import add_local_source, load_sources

        uni_dir = self.root / "Übungen_日本語"
        uni_dir.mkdir()
        (uni_dir / "prüfliste.md").write_text("# Prüfliste\n\nHinweise für Änderungen.\n", encoding="utf-8")
        cfg_dir = self.root / "cfg"
        cfg_dir.mkdir()
        env = {"PONEGLYPH_CONFIG_DIR": str(cfg_dir), "PONEGLYPH_VAR": str(self.root / "var")}
        with patch.dict(os.environ, env):
            added = add_local_source(str(uni_dir), kind="knowledge")
            # samefile: on Windows the temp folder can be an 8.3 short name (RUNNER~1)
            # while resolve() returns the long name.
            self.assertTrue(os.path.samefile(added.root, uni_dir.resolve()), added.root)
            names = [s.name for s in load_sources()]
            self.assertIn(added.name, names)
            loaded = load_index(refresh=True)
            entries = [e for e in loaded.entries if e["source"] == added.name]
            self.assertEqual(len(entries), 1)
            opened = loaded.open(entries[0]["key"])
            self.assertIn("Hinweise für Änderungen", opened["content"])


if __name__ == "__main__":
    unittest.main()
