"""Scaffold a new skill package with ``poneglyph new``."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.cli import main
from poneglyph.library import load_package, validate_skill_roots
from poneglyph.lint import lint_skill
from poneglyph.scaffold import DEFAULT_DESCRIPTION, ScaffoldError, create_skill


def run_cli(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as exit_:
            code = exit_.code if isinstance(exit_.code, int) else 1
    return code, out.getvalue(), err.getvalue()


class ScaffoldTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_creates_valid_package(self):
        code, out, err = run_cli("new", "demo-skill", "--dir", str(self.root))
        self.assertEqual(code, 0, err)
        skill_md = self.root / "demo-skill" / "SKILL.md"
        self.assertEqual(out.strip(), str(skill_md))
        self.assertTrue(skill_md.is_file())
        skill = load_package(skill_md.parent)
        self.assertEqual(skill.id, "demo-skill")
        self.assertEqual(skill.fields["description"], DEFAULT_DESCRIPTION)
        self.assertEqual(skill.metadata["version"], "1.0.0")
        self.assertIn("placeholder-tag", skill.metadata.get("tags", ""))
        self.assertTrue(skill.metadata.get("example-task", "").startswith("PLACEHOLDER:"))
        report = validate_skill_roots([self.root])
        self.assertTrue(report["valid"], report)
        linted = lint_skill(skill_md.parent)
        self.assertEqual([f["rule"] for f in linted["findings"]], ["placeholder-left"], linted)
        code, lint_out, lint_err = run_cli("lint", "--strict", str(skill_md.parent))
        self.assertEqual(code, 1, lint_out + lint_err)  # until the author replaces the placeholders
        text = skill_md.read_text(encoding="utf-8")
        skill_md.write_text(text.replace("PLACEHOLDER: ", "").replace("placeholder-tag", "demo"), encoding="utf-8")
        code, lint_out, lint_err = run_cli("lint", "--strict", str(skill_md.parent))
        self.assertEqual(code, 0, lint_out + lint_err)
        code, val_out, val_err = run_cli("validate", "--root", str(self.root))
        self.assertEqual(code, 0, val_out + val_err)

    def test_invalid_id_rejected(self):
        for skill_id in ("Bad_Id", "UPPER", "trailing-", "has_underscore", "has space", "a" * 65):
            with self.subTest(skill_id=skill_id):
                code, out, err = run_cli("new", skill_id, "--dir", str(self.root))
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("error:", err)
                self.assertIn("lowercase hyphenated slug", err)
                self.assertFalse((self.root / skill_id).exists())
        with self.assertRaises(ScaffoldError):
            create_skill("Not-Valid", directory=self.root)
        with self.assertRaises(ScaffoldError):
            create_skill("-leading", directory=self.root)

    def test_refuses_overwrite_without_force(self):
        package = self.root / "keep-skill"
        package.mkdir()
        marker = package / "notes.txt"
        marker.write_text("keep me\n", encoding="utf-8")
        skill_md = package / "SKILL.md"
        skill_md.write_text("original\n", encoding="utf-8")
        code, out, err = run_cli("new", "keep-skill", "--dir", str(self.root))
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("refusing to overwrite", err)
        self.assertEqual(skill_md.read_text(encoding="utf-8"), "original\n")
        self.assertEqual(marker.read_text(encoding="utf-8"), "keep me\n")

    def test_force_replaces_skill_md_only(self):
        package = self.root / "force-skill"
        package.mkdir()
        marker = package / "notes.txt"
        marker.write_text("keep me\n", encoding="utf-8")
        (package / "SKILL.md").write_text("original\n", encoding="utf-8")
        code, out, err = run_cli("new", "force-skill", "--dir", str(self.root), "--force")
        self.assertEqual(code, 0, err)
        self.assertEqual(out.strip(), str(package / "SKILL.md"))
        text = (package / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: force-skill", text)
        self.assertEqual(marker.read_text(encoding="utf-8"), "keep me\n")
        load_package(package)

    def test_description_is_used(self):
        description = "Use when a demo task needs a custom description for scaffolding."
        code, out, err = run_cli(
            "new", "custom-desc", "--dir", str(self.root), "--description", description
        )
        self.assertEqual(code, 0, err)
        skill = load_package(self.root / "custom-desc")
        self.assertEqual(skill.fields["description"], description)
        quoted = 'Use when the value has a colon: keep quoting valid.'
        code, _, err = run_cli(
            "new", "quoted-desc", "--dir", str(self.root), "--description", quoted
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(load_package(self.root / "quoted-desc").fields["description"], quoted)

    def test_output_has_no_bom_and_lf_endings(self):
        path = create_skill("bytes-skill", directory=self.root)
        raw = path.read_bytes()
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r", raw)
        self.assertTrue(raw.endswith(b"\n"))
        raw.decode("utf-8")
