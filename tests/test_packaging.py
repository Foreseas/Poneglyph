"""Packaging: entry points and bundled skills in the wheel and sdist configuration."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "src" / "poneglyph" / "skill_library"
PYPROJECT = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
ENABLED = (bool(os.environ.get("CI")) or os.environ.get("PONEGLYPH_FRESH_INSTALL") == "1") \
    and os.environ.get("PONEGLYPH_SKIP_FRESH_INSTALL") != "1"


def library_files() -> set[str]:
    return {path.relative_to(ROOT / "src").as_posix() for path in LIBRARY.rglob("*")
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"}


class PackagingConfigTests(unittest.TestCase):
    def test_console_scripts_cover_cli_and_mcp(self):
        self.assertRegex(PYPROJECT, r'(?m)^poneglyph = "poneglyph\.cli:main"$')
        self.assertRegex(PYPROJECT, r'(?m)^poneglyph-mcp = "poneglyph\.mcp\.__main__:main"$')

    def test_wheel_and_sdist_take_the_whole_package_directory(self):
        self.assertRegex(PYPROJECT, r'(?m)^packages = \["src/poneglyph"\]$')
        self.assertRegex(PYPROJECT, r'(?m)^include = \[[^\]]*"src/poneglyph"')
        self.assertNotRegex(PYPROJECT, r"(?m)^\s*exclude\s*=")

    def test_bundled_library_is_not_git_ignored(self):
        if shutil.which("git") is None or not (ROOT / ".git").exists():
            self.skipTest("needs a git checkout")
        names = sorted(library_files())
        result = subprocess.run(["git", "check-ignore", "--no-index", "--stdin"], cwd=ROOT / "src",
                                input="\n".join(names), capture_output=True, text=True)
        # Paths are given relative to src/; hatch skips whatever .gitignore matches.
        self.assertEqual(result.stdout.strip(), "", "ignored library files would be missing from the wheel")

    def test_library_has_skills_with_resources(self):
        skills = list(LIBRARY.glob("*/SKILL.md"))
        self.assertGreater(len(skills), 0)
        self.assertTrue(any(p.parent.joinpath("references").is_dir() for p in skills))


@unittest.skipUnless(ENABLED, "wheel build runs in CI or with PONEGLYPH_FRESH_INSTALL=1")
class WheelContentTests(unittest.TestCase):
    def test_wheel_contains_every_library_file_and_both_scripts(self):
        with tempfile.TemporaryDirectory() as out:
            subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-deps", "--quiet", "--disable-pip-version-check",
                            "-w", out, str(ROOT)], check=True, capture_output=True, text=True, timeout=600)
            wheel = next(Path(out).glob("poneglyph-*.whl"))
            with zipfile.ZipFile(wheel) as archive:
                names = set(archive.namelist())
                entry_points = archive.read(next(n for n in names if n.endswith("entry_points.txt"))).decode()
        expected = library_files()
        self.assertEqual(expected - names, set(), "library files missing from the wheel")
        skills = {n for n in names if re.fullmatch(r"poneglyph/skill_library/[^/]+/SKILL\.md", n)}
        self.assertEqual(len(skills), len(list(LIBRARY.glob("*/SKILL.md"))))
        self.assertIn("poneglyph = poneglyph.cli:main", entry_points)
        self.assertIn("poneglyph-mcp = poneglyph.mcp.__main__:main", entry_points)


if __name__ == "__main__":
    unittest.main()
