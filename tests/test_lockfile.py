"""poneglyph lock: deterministic lockfile of content hashes and drift checks."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph import cli, lockfile  # noqa: E402
from poneglyph.sources import Source  # noqa: E402

SKILL = "---\nname: {name}\ndescription: Use when a task needs the {name} procedure and its checks.\n---\n\n# {name}\n\nBody.\n"


class LockCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.root = self.base / "skills"
        self.config = self.base / "config"
        self.config.mkdir()
        self.saved = {k: os.environ.get(k) for k in ("PONEGLYPH_CONFIG_DIR", "PONEGLYPH_CONFIG", "PONEGLYPH_VAR")}
        os.environ["PONEGLYPH_CONFIG_DIR"] = str(self.config)
        os.environ["PONEGLYPH_VAR"] = str(self.base / "var")
        empty = self.base / "empty-default.json"
        empty.write_text('{"sources": []}', encoding="utf-8")
        os.environ["PONEGLYPH_CONFIG"] = str(empty)
        self.addCleanup(self.restore)
        self.skill("alpha")
        self.skill("beta")
        (self.config / "sources.json").write_text(json.dumps({"sources": [
            {"name": "mine", "path": str(self.root), "kind": "skill", "patterns": ["*/SKILL.md"]}]}), encoding="utf-8")

    def restore(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def skill(self, name, extra=None):
        folder = self.root / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "SKILL.md").write_bytes(SKILL.format(name=name).encode())
        if extra is not None:
            (folder / "references").mkdir(exist_ok=True)
            (folder / "references" / "table.md").write_bytes(extra)
        return folder

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["lock", *argv])
        return code, out.getvalue(), err.getvalue()


class FormatTests(LockCase):
    def test_format(self):
        lock = lockfile.build_lock()
        self.assertEqual(set(lock), {"lockfile_version", "generator", "sources", "entries"})
        self.assertEqual(lock["lockfile_version"], 1)
        self.assertTrue(lock["generator"].startswith("poneglyph "))
        self.assertEqual([(e["source"], e["key"], e["path"], e["kind"]) for e in lock["entries"]],
                         [("mine", "alpha", "alpha", "skill"), ("mine", "beta", "beta", "skill")])
        text = lockfile.dumps(lock)
        self.assertNotIn("time", text)
        self.assertEqual(json.loads(text), lock)

    def test_deterministic_and_line_ending_independent(self):
        self.skill("alpha", extra=b"line one\nline two\n")
        first = lockfile.dumps(lockfile.build_lock())
        self.assertEqual(first, lockfile.dumps(lockfile.build_lock()))
        (self.root / "alpha" / "SKILL.md").write_bytes(SKILL.format(name="alpha").replace("\n", "\r\n").encode())
        (self.root / "alpha" / "references" / "table.md").write_bytes(b"line one\r\nline two\r\n")
        self.assertEqual(first, lockfile.dumps(lockfile.build_lock()))
        (self.root / "alpha" / "references" / "table.md").write_bytes(b"line one\rline two\r")
        self.assertEqual(first, lockfile.dumps(lockfile.build_lock()))

    def test_cli_writes_default_and_out(self):
        code, out, _ = self.run_cli()
        self.assertEqual(code, 0)
        default = self.config / "poneglyph.lock.json"
        self.assertTrue(default.is_file())
        self.assertIn("2 entries from 1 sources", out)
        other = self.base / "custom" / "my.lock.json"
        self.assertEqual(self.run_cli("--out", str(other))[0], 0)
        self.assertEqual(other.read_bytes(), default.read_bytes())
        self.assertNotIn(b"\r", default.read_bytes())
        code, out, _ = self.run_cli("--json")
        self.assertEqual(json.loads(out)["entries"][0]["key"], "alpha")

    def test_paths_use_forward_slashes(self):
        notes = self.base / "notes"
        (notes / "deep" / "deeper").mkdir(parents=True)
        (notes / "deep" / "deeper" / "note.md").write_text("# Note\n", encoding="utf-8")
        source = Source(name="notes", path=str(notes), kind="knowledge", patterns=("**/*.md",))
        entry = lockfile.build_lock([source])["entries"][0]
        self.assertEqual((entry["path"], entry["kind"]), ("deep/deeper/note.md", "file"))
        self.assertNotIn("\\\\", entry["path"])
        if os.sep != "/":
            self.assertNotIn(os.sep, entry["path"])

    def test_supporting_file_changes_the_skill_hash(self):
        self.skill("alpha", extra=b"one\n")
        before = lockfile.build_lock()["entries"][0]["sha256"]
        self.skill("alpha", extra=b"two\n")
        self.assertNotEqual(before, lockfile.build_lock()["entries"][0]["sha256"])


class DriftTests(LockCase):
    def test_in_sync(self):
        self.run_cli()
        code, out, _ = self.run_cli("--check")
        self.assertEqual(code, 0)
        self.assertIn("in sync", out)

    def test_added_removed_changed(self):
        self.run_cli()
        self.skill("gamma")
        import shutil
        shutil.rmtree(self.root / "beta")
        self.skill("alpha", extra=b"changed\n")
        code, out, _ = self.run_cli("--check")
        self.assertEqual(code, 1)
        self.assertIn("added    mine/gamma", out)
        self.assertIn("removed  mine/beta", out)
        self.assertIn("changed  mine/alpha", out)
        self.assertIn("drift: 1 added, 1 removed, 1 changed", out)
        code, out, _ = self.run_cli("--check", "--json")
        report = json.loads(out)
        self.assertEqual(code, 1)
        self.assertFalse(report["in_sync"])
        self.assertEqual([e["key"] for e in report["added"]], ["gamma"])
        self.assertEqual([e["key"] for e in report["removed"]], ["beta"])
        self.assertEqual([e["key"] for e in report["changed"]], ["alpha"])
        self.assertNotEqual(report["changed"][0]["sha256"], report["changed"][0]["locked_sha256"])

    def test_rewriting_after_drift_restores_sync(self):
        self.run_cli()
        self.skill("gamma")
        self.assertEqual(self.run_cli("--check")[0], 1)
        self.run_cli()
        self.assertEqual(self.run_cli("--check")[0], 0)

    def test_removed_source_is_drift(self):
        self.run_cli()
        (self.config / "sources.json").write_text('{"sources": []}', encoding="utf-8")
        code, out, _ = self.run_cli("--check", "--json")
        report = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(report["sources_removed"], ["mine"])
        self.assertEqual(len(report["removed"]), 2)

    def test_missing_or_bad_lockfile_exits_2(self):
        code, _, err = self.run_cli("--check")
        self.assertEqual(code, 2)
        self.assertIn("lockfile not found", err)
        bad = self.base / "bad.json"
        bad.write_text("[]", encoding="utf-8")
        self.assertEqual(self.run_cli("--check", "--out", str(bad))[0], 2)
        code, out, _ = self.run_cli("--check", "--out", str(bad), "--json")
        self.assertEqual(code, 2)
        self.assertIn("error", json.loads(out))



class IncompleteScanTests(LockCase):
    def test_a_folder_over_the_file_limit_fails_instead_of_hashing_a_prefix(self):
        from unittest.mock import patch
        folder = self.skill("alpha")
        for n in range(4):
            (folder / f"part-{n}.md").write_text(f"part {n}\n", encoding="utf-8")
        with patch.object(lockfile, "MAX_WALK_FILES", 5):  # SKILL.md plus four parts: at the limit
            self.assertEqual(self.run_cli()[0], 0)
            self.assertEqual(self.run_cli("--check")[0], 0)
            (folder / "part-9.md").write_text("one more\n", encoding="utf-8")
            code, _, err = self.run_cli("--check")
            self.assertEqual(code, 2)
            self.assertIn("more than 5 files", err)
            locked = lockfile.default_path().read_bytes()
            self.assertEqual(self.run_cli()[0], 2)  # the last complete lockfile is kept
            self.assertEqual(lockfile.default_path().read_bytes(), locked)

    def test_an_unreadable_file_fails_instead_of_being_skipped(self):
        from unittest.mock import patch
        self.skill("alpha", extra=b"table\n")
        self.run_cli()
        real = Path.read_bytes

        def read_bytes(path):
            if path.name == "table.md":
                raise PermissionError(13, "Permission denied")
            return real(path)
        with patch.object(Path, "read_bytes", read_bytes):
            code, out, _ = self.run_cli("--check", "--json")
        self.assertEqual(code, 2)
        self.assertIn("cannot read", json.loads(out)["error"])

    def test_a_folder_that_cannot_be_listed_fails(self):
        from unittest.mock import patch
        self.run_cli()
        real = os.walk

        def walk(top, *args, onerror=None, **kwargs):
            if onerror is not None and Path(top).name == "beta":
                onerror(PermissionError(13, "Permission denied", str(top)))
            yield from real(top, *args, onerror=onerror, **kwargs)
        with patch.object(lockfile.os, "walk", walk):
            self.assertEqual(self.run_cli("--check")[0], 2)



if __name__ == "__main__":
    unittest.main()
