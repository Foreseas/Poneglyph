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


if __name__ == "__main__":
    unittest.main()
