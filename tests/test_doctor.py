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
        import os
        from unittest.mock import patch
        super().setUp()
        self.home = self.tmp / "home"
        self.home.mkdir()
        env_patch = patch.dict(
            os.environ,
            {
                "HOME": str(self.home),
                "USERPROFILE": str(self.home),
                "KIRO_HOME": str(self.home / ".kiro"),
                "CODEX_HOME": str(self.home / ".codex"),
                "XDG_CONFIG_HOME": str(self.home / ".config"),
            },
        )
        env_patch.start()
        self.addCleanup(env_patch.stop)
        # HOMEDRIVE/HOMEPATH of the host would name a different home than this one.
        host_home_patch = patch.dict(os.environ)
        host_home_patch.start()
        self.addCleanup(host_home_patch.stop)
        os.environ.pop("HOMEDRIVE", None)
        os.environ.pop("HOMEPATH", None)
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


    def test_doctor_clients_check_not_configured_and_configured(self):
        # All clients not_configured -> ok without false alarms
        code, raw = self._cli("doctor", "--check", "clients", "--json")
        self.assertEqual(code, 0)
        report = json.loads(raw)
        self.assertTrue(report["healthy"])
        check = report["checks"][0]
        self.assertEqual(check["name"], "clients")
        self.assertEqual(check["status"], "ok")
        self.assertEqual(check["details"]["summary"]["not_configured"], 5)
        self.assertIn("no MCP clients configured", check["summary"])

        # Configure one valid client (kiro) with an existing command path
        kiro_cfg = self.home / ".kiro" / "settings" / "mcp.json"
        kiro_cfg.parent.mkdir(parents=True, exist_ok=True)
        kiro_cfg.write_text(
            json.dumps({"mcpServers": {"poneglyph": {"command": sys.executable, "args": ["-m", "poneglyph", "mcp"]}}}),
            encoding="utf-8",
        )
        code, raw = self._cli("doctor", "--check", "clients", "--json")
        self.assertEqual(code, 0)
        check = json.loads(raw)["checks"][0]
        self.assertEqual(check["status"], "ok")
        self.assertEqual(check["details"]["summary"]["configured"], 1)
        self.assertIn("1 configured", check["summary"])

    def test_doctor_clients_check_stale_and_invalid_configs(self):
        # Stale command -> warn, exit 1
        kiro_cfg = self.home / ".kiro" / "settings" / "mcp.json"
        kiro_cfg.parent.mkdir(parents=True, exist_ok=True)
        kiro_cfg.write_text(
            json.dumps({"mcpServers": {"poneglyph": {"command": str(self.tmp / "missing-bin")}}}),
            encoding="utf-8",
        )
        code, raw = self._cli("doctor", "--check", "clients", "--json")
        self.assertEqual(code, 1)
        check = json.loads(raw)["checks"][0]
        self.assertEqual(check["status"], "warn")
        self.assertIn("stale command", check["summary"])
        self.assertIn("kiro", check["summary"])

        # Invalid JSON in claude config -> error, exit 1
        claude_cfg = self.home / ".claude.json"
        claude_cfg.write_text("{broken json", encoding="utf-8")
        code, raw = self._cli("doctor", "--check", "clients", "--json")
        self.assertEqual(code, 1)
        check = json.loads(raw)["checks"][0]
        self.assertEqual(check["status"], "error")
        self.assertIn("invalid config", check["summary"])
        self.assertIn("claude", check["summary"])

    def test_doctor_strict_mode_exits_one_on_warn_and_error_and_zero_on_ok_info(self):
        # Fresh state (ok + info only) -> 0 in both default and --strict
        code_default, _ = self._cli("doctor", "--json")
        code_strict, _ = self._cli("doctor", "--strict", "--json")
        self.assertEqual(code_default, 0)
        self.assertEqual(code_strict, 0)

        # Warn state (stale index) -> 1 in both default and --strict
        load_index(write=True)
        self.write(self.guides / "strict-warn.md", "# Strict Warn\n\nExtra guide.\n")
        code_default, _ = self._cli("doctor", "--check", "index", "--json")
        code_strict, _ = self._cli("doctor", "--check", "index", "--strict", "--json")
        self.assertEqual(code_default, 1)
        self.assertEqual(code_strict, 1)

        # Error state (corrupt index) -> 1 in both default and --strict
        index_path().write_text("{corrupt", encoding="utf-8")
        code_default, _ = self._cli("doctor", "--check", "index", "--json")
        code_strict, _ = self._cli("doctor", "--check", "index", "--strict", "--json")
        self.assertEqual(code_default, 1)
        self.assertEqual(code_strict, 1)


    def test_doctor_integrity_unifies_check_sources_issues(self):
        # Overlapping roots + missing path + unreadable (non-directory file) path
        nested = self.guides / "nested"
        nested.mkdir()
        not_a_dir = self.tmp / "plain-file.txt"
        not_a_dir.write_text("not a dir", encoding="utf-8")
        missing_dir = self.tmp / "missing-root"
        self.write_config([
            {"name": "handbooks", "path": str(self.guides), "kind": "guide", "category": "handbook", "patterns": ["*.md"]},
            {"name": "nested-handbooks", "path": str(nested), "kind": "guide", "category": "handbook", "patterns": ["*.md"]},
            {"name": "not-dir", "path": str(not_a_dir), "kind": "guide", "category": "handbook"},
            {"name": "missing-src", "path": str(missing_dir), "kind": "guide", "category": "handbook"},
        ])

        code, raw = self._cli("doctor", "--check", "integrity", "--json")
        self.assertEqual(code, 1)
        report = json.loads(raw)
        self.assertFalse(report["healthy"])
        integrity = report["checks"][0]
        self.assertEqual(integrity["name"], "integrity")
        self.assertEqual(integrity["status"], "warn")
        details = integrity["details"]
        self.assertEqual(len(details["overlapping_roots"]), 1)
        self.assertEqual(details["overlapping_roots"][0]["source"], "handbooks")
        self.assertEqual(details["overlapping_roots"][0]["other_source"], "nested-handbooks")
        self.assertEqual(len(details["missing_paths"]), 1)
        self.assertEqual(details["missing_paths"][0]["source"], "missing-src")
        self.assertEqual(len(details["unreadable_paths"]), 1)
        self.assertEqual(details["unreadable_paths"][0]["source"], "not-dir")
        codes = {item["code"] for item in details["source_issues"]}
        self.assertTrue({"overlapping_roots", "missing_directory", "unreadable_path"} <= codes)
        self.assertIn("overlapping source root", integrity["summary"])
        self.assertIn("missing source path", integrity["summary"])
        self.assertIn("unreadable source path", integrity["summary"])

        # --strict returns exit 1 as well
        code_strict, _ = self._cli("doctor", "--check", "integrity", "--strict")
        self.assertEqual(code_strict, 1)

    def test_doctor_integrity_reports_duplicate_source_name(self):
        extra_dir = self.tmp / "dup-dir"
        extra_dir.mkdir()
        self.write_config([
            {"name": "dup-name", "path": str(self.guides), "kind": "guide", "category": "handbook"},
            {"name": "dup-name", "path": str(extra_dir), "kind": "guide", "category": "handbook"},
        ])
        code, raw = self._cli("doctor", "--check", "integrity", "--json")
        self.assertEqual(code, 1)
        integrity = json.loads(raw)["checks"][0]
        self.assertEqual(integrity["status"], "warn")
        self.assertEqual(len(integrity["details"]["duplicate_names"]), 1)
        self.assertEqual(integrity["details"]["duplicate_names"][0]["source"], "dup-name")
        self.assertIn("duplicate source name", integrity["summary"])

        # Default doctor run also surfaces both sources error and integrity warn
        code_all, raw_all = self._cli("doctor", "--json")
        self.assertEqual(code_all, 1)
        checks = {c["name"]: c for c in json.loads(raw_all)["checks"]}
        self.assertEqual(checks["sources"]["status"], "error")
        self.assertEqual(checks["integrity"]["status"], "warn")
        self.assertEqual(len(checks["integrity"]["details"]["duplicate_names"]), 1)


    def test_doctor_index_check_reports_exact_diff_counts_and_metadata_drift_read_only(self):
        # Build clean index with two guides and verify fresh details have zero drift counts
        self.write(self.guides / "doctor-removable.md", "# Removable\n\nTemp guide.\n")
        load_index(write=True)
        stored_before = index_path().read_bytes()
        code, raw = self._cli("doctor", "--check", "index", "--json")
        self.assertEqual(code, 0)
        idx_ok = json.loads(raw)["checks"][0]
        self.assertEqual(idx_ok["status"], "ok")
        self.assertTrue(idx_ok["details"]["fresh"])
        self.assertEqual(idx_ok["details"]["added"], 0)
        self.assertEqual(idx_ok["details"]["modified"], 0)
        self.assertEqual(idx_ok["details"]["removed"], 0)
        self.assertEqual(idx_ok["details"]["metadata_drift"], [])

        # Mutate sources: +1 added, ~1 modified, -1 removed
        existing_guides = sorted(self.guides.glob("*.md"))
        self.assertGreaterEqual(len(existing_guides), 2)
        self.write(self.guides / "doctor-added.md", "# Doctor Added\n\nNew entry.\n")
        existing_guides[0].write_text(
            existing_guides[0].read_text(encoding="utf-8") + "\nExtra updated line.\n",
            encoding="utf-8",
        )
        existing_guides[1].unlink()

        code_stale, raw_stale = self._cli("doctor", "--check", "index", "--json")
        self.assertEqual(code_stale, 1)
        idx_stale = json.loads(raw_stale)["checks"][0]
        self.assertEqual(idx_stale["status"], "warn")
        self.assertFalse(idx_stale["details"]["fresh"])
        self.assertEqual(idx_stale["details"]["added"], 1)
        self.assertEqual(idx_stale["details"]["modified"], 1)
        self.assertEqual(idx_stale["details"]["removed"], 1)
        self.assertIn("signature", idx_stale["details"]["metadata_drift"])
        self.assertIn("+1 ~1 -1", idx_stale["summary"])
        # Read-only guarantee: index file on disk untouched
        self.assertEqual(index_path().read_bytes(), stored_before)

        # --strict returns exit 1 as well
        code_strict, _ = self._cli("doctor", "--check", "index", "--strict")
        self.assertEqual(code_strict, 1)

        # Metadata-only drift (lexicon fingerprint mismatch) with 0/0/0 entry changes
        load_index(refresh=True, write=True)
        stored_data = json.loads(index_path().read_text(encoding="utf-8"))
        stored_data["lexicon"] = "stale-lexicon-fingerprint"
        index_path().write_text(json.dumps(stored_data), encoding="utf-8")
        lex_before = index_path().read_bytes()

        code_lex, raw_lex = self._cli("doctor", "--check", "index", "--json")
        self.assertEqual(code_lex, 1)
        idx_lex = json.loads(raw_lex)["checks"][0]
        self.assertEqual(idx_lex["status"], "warn")
        self.assertFalse(idx_lex["details"]["fresh"])
        self.assertEqual(idx_lex["details"]["added"], 0)
        self.assertEqual(idx_lex["details"]["modified"], 0)
        self.assertEqual(idx_lex["details"]["removed"], 0)
        self.assertEqual(idx_lex["details"]["metadata_drift"], ["lexicon"])
        self.assertIn("lexicon changed", idx_lex["summary"])
        self.assertEqual(index_path().read_bytes(), lex_before)


    def test_doctor_render_github_annotations_unit_and_escaping(self):
        from poneglyph.doctor import render_github_annotations

        # Healthy / info-only report produces empty annotation string
        clean_report = {
            "healthy": True,
            "summary": {"ok": 1, "info": 1, "warn": 0, "error": 0},
            "checks": [
                {"name": "runtime", "status": "ok", "summary": "Python 3.12"},
                {"name": "mcp", "status": "info", "summary": "not on PATH"},
            ],
        }
        self.assertEqual(render_github_annotations(clean_report), "")

        # Warn & error checks emit ::warning / ::error with percent-escaping
        mixed_report = {
            "healthy": False,
            "summary": {"ok": 1, "info": 0, "warn": 1, "error": 1},
            "checks": [
                {"name": "runtime", "status": "ok", "summary": "ok"},
                {"name": "index", "status": "warn", "summary": "stale 100%\nnext line\rcr"},
                {"name": "sources:a,b", "status": "error", "summary": "missing: 50%"},
            ],
        }
        rendered = render_github_annotations(mixed_report)
        self.assertEqual(
            rendered.splitlines(),
            [
                "::warning title=index::stale 100%25%0Anext line%0Dcr",
                "::error title=sources%3Aa%2Cb::missing: 50%25",
            ],
        )

    def test_doctor_cli_format_github_flags_and_strict(self):
        # Clean check -> empty stdout and exit 0
        code_ok, out_ok = self._cli("doctor", "--check", "runtime", "--format", "github")
        self.assertEqual(code_ok, 0)
        self.assertEqual(out_ok.strip(), "")

        # Warning check (stale index) -> ::warning title=index::... and exit 1
        load_index(write=True)
        self.write(self.guides / "gh-drift.md", "# GH Drift\n\nTriggers stale index.\n")
        code_warn, out_warn = self._cli("doctor", "--check", "index", "--format", "github")
        self.assertEqual(code_warn, 1)
        self.assertTrue(out_warn.strip().startswith("::warning title=index::"))

        # --strict with --format github also exits 1
        code_strict, out_strict = self._cli("doctor", "--check", "index", "--strict", "--format", "github")
        self.assertEqual(code_strict, 1)
        self.assertTrue(out_strict.strip().startswith("::warning title=index::"))

        # Error check (broken sources config) -> ::error title=sources::... and exit 1
        self.write_config([
            {"name": "dup-gh", "path": str(self.guides), "kind": "guide", "category": "handbook"},
            {"name": "dup-gh", "path": str(self.guides), "kind": "guide", "category": "handbook"},
        ])
        code_err, out_err = self._cli("doctor", "--check", "sources", "--format", "github")
        self.assertEqual(code_err, 1)
        self.assertTrue(out_err.strip().startswith("::error title=sources::"))

        # Incompatible --json --format github -> exit 2
        code_bad, _ = self._cli("doctor", "--json", "--format", "github")
        self.assertEqual(code_bad, 2)

if __name__ == "__main__":
    unittest.main()
