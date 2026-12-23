"""Tests for `poneglyph doctor` read-only health diagnostics."""

from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from index_helpers import IndexTestCase  # noqa: E402
from poneglyph.cli import main  # noqa: E402
from poneglyph.index import index_path, load_index  # noqa: E402
from poneglyph import lockfile  # noqa: E402


class DoctorTests(IndexTestCase):
    def setUp(self) -> None:
        super().setUp()
        # Override fixture config to only existing directories so healthy cases start clean.
        self.write_config([
            {"name": "workflows", "path": str(self.workflows), "kind": "skill", "category": "workflow"},
            {"name": "library", "path": str(self.library), "kind": "skill", "category": "library",
             "patterns": ["*/SKILL.md"]},
            {"name": "handbooks", "path": str(self.guides), "kind": "guide", "category": "handbook",
             "patterns": ["*.md"], "exclude": ["*.bak*", "_*"]},
        ])

    def _cli(self, *argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(list(argv))
        return code, out.getvalue()

    def test_doctor_is_read_only_when_index_not_built(self):
        self.var.mkdir(exist_ok=True)
        before = sorted(p.name for p in self.var.iterdir())
        code, raw = self._cli("doctor", "--json")
        self.assertEqual(code, 0)
        report = json.loads(raw)
        self.assertTrue(report["healthy"])
        checks = {c["name"]: c for c in report["checks"]}
        self.assertEqual(checks["runtime"]["status"], "ok")
        self.assertEqual(checks["sources"]["status"], "ok")
        self.assertEqual(checks["index"]["status"], "info")
        self.assertEqual(checks["lockfile"]["status"], "info")
        # Must not write index.json or any other file
        self.assertEqual(sorted(p.name for p in self.var.iterdir()), before)

    def test_doctor_healthy_after_index_build_and_text_output(self):
        load_index(write=True)
        code, text = self._cli("doctor")
        self.assertEqual(code, 0)
        self.assertIn("[OK   ] runtime", text)
        self.assertIn("[OK   ] sources", text)
        self.assertIn("[OK   ] index", text)
        self.assertIn("doctor: healthy", text)

    def test_doctor_detects_stale_index(self):
        load_index(write=True)
        # Add a new file so source signature changes
        self.write(self.guides / "new-note.md", "# New note\n\nExtra guide.\n")
        code, raw = self._cli("doctor", "--json")
        self.assertEqual(code, 1)
        report = json.loads(raw)
        self.assertFalse(report["healthy"])
        checks = {c["name"]: c for c in report["checks"]}
        self.assertEqual(checks["index"]["status"], "warn")
        self.assertIn("stale", checks["index"]["summary"])

    def test_doctor_detects_corrupt_index(self):
        self.var.mkdir(exist_ok=True)
        index_path().write_text("{not valid json", encoding="utf-8")
        code, raw = self._cli("doctor", "--json")
        self.assertEqual(code, 1)
        report = json.loads(raw)
        self.assertFalse(report["healthy"])
        checks = {c["name"]: c for c in report["checks"]}
        self.assertEqual(checks["index"]["status"], "error")
        self.assertIn("corrupt", checks["index"]["summary"])

    def test_doctor_detects_missing_source_directory(self):
        load_index(write=True)
        # Point a local source at a non-existent directory
        missing_dir = self.tmp / "does-not-exist"
        missing_dir.mkdir()
        code, _ = self._cli("sources", "add", str(missing_dir), "--name", "gone")
        self.assertEqual(code, 0)
        missing_dir.rmdir()
        code, raw = self._cli("doctor", "--json")
        self.assertEqual(code, 1)
        checks = {c["name"]: c for c in json.loads(raw)["checks"]}
        self.assertEqual(checks["sources"]["status"], "warn")
        self.assertIn("gone", checks["sources"]["details"]["missing"])

    def test_doctor_checks_lockfile_sync_and_drift(self):
        load_index(write=True)
        lockfile.write_lock(lockfile.default_path(), lockfile.build_lock())
        code, raw = self._cli("doctor", "--json")
        self.assertEqual(code, 0)
        checks = {c["name"]: c for c in json.loads(raw)["checks"]}
        self.assertEqual(checks["lockfile"]["status"], "ok")

        # Modify a file to trigger lockfile drift
        self.write(self.guides / "drifted.md", "# Drifted\n\nChanged content.\n")
        code, raw = self._cli("doctor", "--json")
        self.assertEqual(code, 1)
        checks = {c["name"]: c for c in json.loads(raw)["checks"]}
        self.assertEqual(checks["lockfile"]["status"], "warn")
        self.assertIn("drift", checks["lockfile"]["summary"])


    def test_doctor_detects_broken_symlink_and_duplicate_keys(self):
        import os
        load_index(write=True)
        # Add a duplicate bare id across two sources (workflows + library)
        self.write(
            self.library / "routine-cheap-gate-and-backoff" / "SKILL.md",
            "---\nname: routine-cheap-gate-and-backoff\ndescription: Duplicate in library.\n---\n# Dup\n",
        )
        # Add a broken symlink inside a configured source
        broken = self.guides / "broken-link.md"
        try:
            os.symlink(self.tmp / "nonexistent-target.md", broken)
        except (OSError, NotImplementedError):
            broken = None

        code, raw = self._cli("doctor", "--json")
        self.assertEqual(code, 1)
        report = json.loads(raw)
        checks = {c["name"]: c for c in report["checks"]}
        self.assertEqual(checks["integrity"]["status"], "warn")
        dup_keys = checks["integrity"]["details"]["duplicate_keys"]
        self.assertTrue(any(d["key"] == "routine-cheap-gate-and-backoff" and d["scope"] == "cross-source" for d in dup_keys))
        if broken is not None:
            symlinks = checks["integrity"]["details"]["broken_symlinks"]
            self.assertTrue(any(s["path"] == str(broken) for s in symlinks))
            self.assertIn("broken symlink", checks["integrity"]["summary"])

        # Text rendering also surfaces the integrity check
        code, text = self._cli("doctor")
        self.assertEqual(code, 1)
        self.assertIn("[WARN ] integrity", text)

    def test_doctor_detects_unreadable_skill_md(self):
        import os
        from unittest.mock import patch
        load_index(write=True)
        skill_file = self.library / "design-backoff-and-timeouts" / "SKILL.md"
        real_open = open

        def fake_open(file, *args, **kwargs):
            if str(file) == str(skill_file):
                raise PermissionError("permission denied")
            return real_open(file, *args, **kwargs)

        with patch("builtins.open", side_effect=fake_open):
            code, raw = self._cli("doctor", "--json")
        self.assertEqual(code, 1)
        checks = {c["name"]: c for c in json.loads(raw)["checks"]}
        self.assertEqual(checks["integrity"]["status"], "warn")
        unreadable = checks["integrity"]["details"]["unreadable_skills"]
        self.assertEqual(len(unreadable), 1)
        self.assertEqual(unreadable[0]["path"], str(skill_file))
        self.assertIn("unreadable SKILL.md", checks["integrity"]["summary"])


    def test_doctor_check_filter_and_unknown_rejection(self):
        # Single check filter
        code, raw = self._cli("doctor", "--check", "runtime", "--json")
        self.assertEqual(code, 0)
        report = json.loads(raw)
        self.assertEqual([c["name"] for c in report["checks"]], ["runtime"])
        self.assertTrue(report["healthy"])

        # Repeatable --check keeps canonical order and deduplicates
        code, raw = self._cli("doctor", "--check", "mcp", "--check", "runtime", "--check", "mcp", "--json")
        self.assertEqual(code, 0)
        report = json.loads(raw)
        self.assertEqual([c["name"] for c in report["checks"]], ["runtime", "mcp"])

        # Text output only includes selected check(s)
        code, text = self._cli("doctor", "--check", "runtime")
        self.assertEqual(code, 0)
        self.assertIn("runtime", text)
        self.assertNotIn("lockfile", text)

        # Unknown check name exits 2 in both text and JSON
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["doctor", "--check", "bogus"])
        self.assertEqual(code, 2)
        self.assertIn("unknown doctor check(s): bogus", err.getvalue())

        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["doctor", "--check", "bogus", "--json"])
        self.assertEqual((code, err.getvalue()), (2, ""))
        self.assertIn("unknown doctor check(s): bogus", json.loads(out.getvalue())["error"])


if __name__ == "__main__":
    unittest.main()
