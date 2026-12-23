"""skills validate checks every package and reports all problems at once (F1)."""

from __future__ import annotations

import contextlib
import errno
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path, PureWindowsPath
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.cli import main
from poneglyph.library import (
    BUNDLED_SKILLS, SkillError, _UnresolvableLink, load_skill_catalog, validate_skill_roots,
)
from poneglyph.terminal import escape_json_text, escape_terminal

SRC = Path(__file__).resolve().parents[1] / "src"


def write_skill(root: Path, name: str) -> Path:
    directory = root / name
    directory.mkdir(parents=True)
    (directory / "SKILL.md").write_text(
        f'---\nname: {name}\ndescription: Check every package in one pass.\n'
        'metadata:\n  version: "1.0.0"\n  tags: "validation"\n---\n\n'
        '# Validate\n\nReport all problems together.\n', encoding="utf-8",
    )
    return directory


def write_broken_root(root: Path) -> None:
    write_skill(root, "good-skill")
    mismatch = write_skill(root, "bad-a")
    text = (mismatch / "SKILL.md").read_text(encoding="utf-8")
    (mismatch / "SKILL.md").write_text(text.replace("name: bad-a", "name: other-name"), encoding="utf-8")
    (root / "bad-b").mkdir()
    (root / "bad-b" / "SKILL.md").write_text("# no frontmatter\n", encoding="utf-8")
    (root / "not-a-skill").mkdir()  # folders without SKILL.md are ignored, not errors


def run_cli(*args: str, command: str = "validate") -> tuple[int, str, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = main(["skills", command, *args])
    return code, stdout.getvalue(), stderr.getvalue()


def failing_for(package: str, original):
    """Wrap an os/pathlib call so it raises PermissionError inside one package."""

    def wrapper(target, *args, **kwargs):
        path = Path(target)
        if package in (path.name, path.parent.name):
            raise PermissionError(13, "Permission denied", str(path))
        return original(target, *args, **kwargs)

    return wrapper


class ValidateAllTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "skills"
        self.root.mkdir()

    def test_reports_every_invalid_package_and_keeps_valid_ones(self):
        write_broken_root(self.root)
        report = validate_skill_roots([self.root])
        self.assertFalse(report["valid"])
        self.assertEqual(report["skills"], 1)
        self.assertNotIn("catalog_fingerprint", report)
        self.assertEqual([problem["skill"] for problem in report["errors"]], ["bad-a", "bad-b"])
        self.assertIn("folder name must match frontmatter name", report["errors"][0]["error"])
        self.assertIn("frontmatter", report["errors"][1]["error"])
        for problem in report["errors"]:
            self.assertEqual(problem["root"], str(self.root.absolute()))

    def test_strict_loading_still_stops_at_first_problem(self):
        write_broken_root(self.root)
        with self.assertRaisesRegex(SkillError, r"^bad-a: folder name must match frontmatter name$"):
            load_skill_catalog([self.root])

    def test_valid_report_matches_previous_payload_and_catalog_fingerprint(self):
        write_skill(self.root, "good-skill")
        write_skill(self.root, "second-skill")
        for roots in ([self.root], [BUNDLED_SKILLS]):
            with self.subTest(roots=roots):
                catalog = load_skill_catalog(roots)
                self.assertEqual(validate_skill_roots(roots), {
                    "valid": True,
                    "skills": catalog.browse()["total"],
                    "catalog_fingerprint": catalog.fingerprint,
                })

    def test_unreadable_root_is_reported_and_other_roots_are_checked(self):
        write_skill(self.root, "good-skill")
        missing = self.root.parent / "missing"
        report = validate_skill_roots([missing, self.root])
        self.assertFalse(report["valid"])
        self.assertEqual(report["skills"], 1)
        self.assertEqual(len(report["errors"]), 1)
        self.assertEqual(report["errors"][0]["root"], str(missing.absolute()))
        self.assertNotIn("skill", report["errors"][0])

    def test_duplicate_ids_are_reported_once_per_extra_copy(self):
        other = self.root.parent / "other"
        write_skill(self.root, "good-skill")
        write_skill(other, "good-skill")
        report = validate_skill_roots([self.root, other])
        self.assertEqual(report["skills"], 1)
        self.assertEqual(report["errors"], [
            {"skill": "good-skill", "error": "duplicate skill id across configured roots"},
        ])

    def test_skill_limit_default_leaves_headroom(self):
        import poneglyph.library as library
        self.assertEqual(library.MAX_SKILLS, 5000)
        self.assertEqual(library.MAX_OFFSET, 5000)

    def test_skill_limit_stays_a_hard_error(self):
        write_skill(self.root, "good-skill")
        write_skill(self.root, "second-skill")
        with patch("poneglyph.library.MAX_SKILLS", 1):
            with self.assertRaisesRegex(SkillError, "too many skills"):
                validate_skill_roots([self.root])
            code, stdout, stderr = run_cli("--root", str(self.root))
        self.assertEqual((code, stdout), (2, ""))
        self.assertIn("error: too many skills", stderr)

    def test_cli_lists_all_problems_on_stderr_without_partial_json(self):
        write_broken_root(self.root)
        code, stdout, stderr = run_cli("--root", str(self.root))
        self.assertEqual(code, 2)
        self.assertEqual(stdout, "")
        lines = stderr.splitlines()
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0].startswith("error: bad-a: folder name must match"))
        self.assertTrue(lines[1].startswith("error: bad-b: "))
        self.assertEqual(lines[2], "error: 2 problems found; 1 valid skill")

    def test_cli_valid_output_is_unchanged(self):
        write_skill(self.root, "good-skill")
        code, stdout, stderr = run_cli("--root", str(self.root))
        self.assertEqual((code, stderr), (0, ""))
        payload = json.loads(stdout)
        self.assertEqual(set(payload), {"valid", "skills", "catalog_fingerprint"})
        self.assertEqual(payload["skills"], 1)
        self.assertEqual(payload["catalog_fingerprint"], load_skill_catalog([self.root]).fingerprint)


class ReviewP12Tests(unittest.TestCase):
    """Per-package I/O errors, escaped diagnostics and unchanged strict text."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.root = self.base / "skills"
        self.root.mkdir()

    def write_three(self) -> None:
        for name in ("alpha-skill", "bad-io", "zeta-skill"):
            write_skill(self.root, name)

    def package_io_patches(self):
        original_open = Path.open
        return {
            "scandir": patch("poneglyph.library.os.scandir", failing_for("bad-io", os.scandir)),
            "open": patch.object(Path, "open", failing_for("bad-io", original_open)),
        }

    def test_package_os_error_names_the_skill_and_keeps_scanning(self):
        self.write_three()
        for label, patcher in self.package_io_patches().items():
            with self.subTest(call=label):
                with patcher:
                    report = validate_skill_roots([self.root])
                    code, stdout, stderr = run_cli("--root", str(self.root))
                self.assertFalse(report["valid"])
                self.assertEqual(report["skills"], 2)  # zeta-skill after bad-io still loads
                self.assertEqual(len(report["errors"]), 1)
                problem = report["errors"][0]
                self.assertEqual(problem["skill"], "bad-io")
                self.assertEqual(problem["root"], str(self.root.absolute()))
                self.assertTrue(problem["error"].startswith("cannot read package: [Errno 13] Permission denied"))
                self.assertNotIn("cannot read skill root", problem["error"])
                self.assertEqual((code, stdout), (2, ""))
                lines = stderr.splitlines()
                self.assertTrue(lines[0].startswith("error: bad-io: cannot read package: "), lines)
                self.assertEqual(lines[1], "error: 1 problem found; 2 valid skills")

    def test_package_lstat_error_names_the_skill(self):
        self.write_three()
        from poneglyph import library as skills
        original = skills._check_path

        def check(path, *, directory=False):
            if path.name == "bad-io":
                raise PermissionError(13, "Permission denied", str(path))
            return original(path, directory=directory)

        with patch("poneglyph.library._check_path", check):
            report = validate_skill_roots([self.root])
        self.assertEqual(report["skills"], 2)
        self.assertEqual([p["skill"] for p in report["errors"]], ["bad-io"])
        self.assertIn("cannot read package: [Errno 13]", report["errors"][0]["error"])

    def test_strict_mode_keeps_cannot_read_skill_root_text(self):
        self.write_three()
        root = re.escape(str(self.root.absolute()))
        for label, patcher in self.package_io_patches().items():
            with self.subTest(call=label):
                with patcher:
                    with self.assertRaisesRegex(
                        SkillError, rf"^cannot read skill root {root}: \[Errno 13\] Permission denied: "
                    ):
                        load_skill_catalog([self.root])
                    code, stdout, stderr = run_cli("--root", str(self.root), command="list")
                self.assertEqual((code, stdout), (2, ""))
                self.assertTrue(stderr.startswith("error: cannot read skill root "), stderr)
        missing = self.base / "missing"
        with self.assertRaisesRegex(SkillError, rf"^cannot read skill root {re.escape(str(missing))}: "):
            load_skill_catalog([missing])

    def test_invalid_root_names_its_path_and_is_reported_once(self):
        write_skill(self.root, "good-skill")
        missing = self.base / "missing"
        not_a_dir = self.base / "file.txt"
        not_a_dir.write_text("x", encoding="utf-8")
        report = validate_skill_roots([missing, not_a_dir, missing, self.root, not_a_dir, self.root])
        self.assertEqual(report["skills"], 1)
        self.assertEqual([p["root"] for p in report["errors"]], [str(missing), str(not_a_dir)])
        self.assertTrue(report["errors"][0]["error"].startswith(f"cannot read skill root {missing}: "))
        self.assertEqual(
            report["errors"][1]["error"],
            f"invalid skill root {not_a_dir}: expected a directory: file.txt",
        )
        # Strict loading keeps its original wording.
        with self.assertRaisesRegex(SkillError, r"^expected a directory: file\.txt$"):
            load_skill_catalog([not_a_dir])

    def test_symlinked_package_is_reported_in_collecting_mode(self):
        write_skill(self.root, "good-skill")
        target = write_skill(self.base / "outside", "linked-skill")
        try:
            (self.root / "linked-skill").symlink_to(target, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("creating symbolic links is unavailable on this host")
        report = validate_skill_roots([self.root])
        self.assertEqual(report["skills"], 1)
        self.assertEqual([p["skill"] for p in report["errors"]], ["linked-skill"])
        self.assertIn("links and reparse points are not supported", report["errors"][0]["error"])

    @unittest.skipUnless(sys.platform == "win32", "junctions exist only on Windows")
    def test_junction_package_is_reported_in_collecting_mode(self):
        import _winapi

        write_skill(self.root, "good-skill")
        target = write_skill(self.base / "outside", "junction-skill")
        _winapi.CreateJunction(str(target), str(self.root / "junction-skill"))
        self.addCleanup(os.rmdir, self.root / "junction-skill")
        report = validate_skill_roots([self.root])
        self.assertEqual(report["skills"], 1)
        self.assertEqual([p["skill"] for p in report["errors"]], ["junction-skill"])
        self.assertIn("links and reparse points are not supported", report["errors"][0]["error"])

    def test_escape_terminal_handles_control_and_bidi_characters(self):
        self.assertEqual(
            escape_terminal("a\x1b[31mb\x00\t\n\x7f\x9b\u202e\u2066\u2028c\\d \u00e9"),
            "a\\x1b[31mb\\x00\\x09\\x0a\\x7f\\x9b\\u202e\\u2066\\u2028c\\d \u00e9",
        )

    def test_cli_escapes_crafted_names_in_every_error_path(self):
        crafted = "evil\x1b]0;pwned\x07\u202eskill"
        expected = "evil\\x1b]0;pwned\\x07\\u202eskill"
        report = {"valid": False, "skills": 0, "errors": [
            {"root": "/r", "skill": crafted, "error": f"bad {crafted}"},
            {"root": f"/r/{crafted}", "error": f"cannot read skill root /r/{crafted}: x"},
        ]}
        cases = {
            "collected": patch("poneglyph.library.validate_skill_roots", return_value=report),
            "validate-fatal": patch(
                "poneglyph.library.validate_skill_roots", side_effect=SkillError(f"too many {crafted}")
            ),
        }
        for label, patcher in cases.items():
            with self.subTest(path=label):
                with patcher:
                    code, stdout, stderr = run_cli()
                self.assertEqual((code, stdout), (2, ""))
                self.assertNotRegex(stderr, "[\x00-\x08\x0b-\x1f\x7f-\x9f\u202e]")
                self.assertIn(expected, stderr)
        with patch("poneglyph.library.load_skill_catalog", side_effect=SkillError(f"{crafted}: bad")):
            code, stdout, stderr = run_cli(command="list")
        self.assertEqual((code, stdout, stderr), (2, "", f"error: {expected}: bad\n"))

    def test_real_folder_with_bidi_or_escape_name_is_escaped(self):
        made = []
        for name in ("bidi\u202ename", "ansi\x1b[31mname"):
            directory = self.root / name
            try:
                directory.mkdir()
            except (OSError, ValueError):
                continue  # Windows rejects ESC in file names
            (directory / "SKILL.md").write_text("# no frontmatter\n", encoding="utf-8")
            made.append(name)
        if not made:
            self.skipTest("the filesystem rejects these names")
        code, stdout, stderr = run_cli("--root", str(self.root))
        self.assertEqual((code, stdout), (2, ""))
        self.assertNotRegex(stderr, "[\x1b\u202e]")
        for name in made:
            self.assertIn(f"error: {escape_terminal(name)}: ", stderr)

    def test_success_output_bytes_match_expected_json(self):
        write_skill(self.root, "good-skill")
        write_skill(self.root, "second-skill")
        fingerprint = load_skill_catalog([self.root]).fingerprint
        code = (
            "import sys; sys.path.insert(0, sys.argv[1]); from poneglyph.cli import main; "
            "raise SystemExit(main(['skills', 'validate', '--root', sys.argv[2]]))"
        )
        env = {key: value for key, value in os.environ.items() if not key.startswith("PONEGLYPH_")}
        result = subprocess.run(
            [sys.executable, "-I", "-c", code, str(SRC), str(self.root)],
            capture_output=True, env=env, timeout=60, check=False,
        )
        expected = (
            '{\n  "valid": true,\n  "skills": 2,\n'
            f'  "catalog_fingerprint": "{fingerprint}"\n}}\n'
        ).encode("utf-8")  # LF on every platform, also on Windows
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        self.assertEqual(result.stdout, expected)


class _Capture(io.TextIOWrapper):
    """A byte-capturing stdout without newline translation; isatty is configurable."""

    def __init__(self, tty: bool):
        super().__init__(io.BytesIO(), encoding="utf-8", newline="")
        self._tty = tty

    def isatty(self) -> bool:
        return self._tty

    def data(self) -> bytes:
        self.flush()
        return self.buffer.getvalue()


def run_main_bytes(argv: list[str], *, tty: bool) -> tuple[int, bytes, str]:
    stdout, stderr = _Capture(tty), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = main(argv)
    return code, stdout.data(), stderr.getvalue()


CRAFTED_BODY = (
    "# Crafted\n\nRed \x1b[31malert\x1b[0m and \u202eflipped\u202c text.\r\n"
    "Tab\there, lone\rCR, bell\x07, zero\u200bwidth, tag\U000e0041.\n"
)


class ReviewP13Tests(unittest.TestCase):
    """Format characters, TTY-only escaping and lstat-based package checks."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.root = self.base / "skills"
        self.root.mkdir()

    def write_crafted_skill(self) -> Path:
        directory = self.root / "crafted-skill"
        directory.mkdir()
        (directory / "SKILL.md").write_bytes((
            '---\nname: crafted-skill\n'
            'description: "Check \\u202e flip \\u007f del \\u0085 nel \\u200f mark"\n'
            'metadata:\n  version: "1.0.0"\n  tags: "validation"\n---\n\n' + CRAFTED_BODY
        ).encode("utf-8"))
        return directory

    def test_escape_terminal_single_characters(self):
        cases = {
            "\r": "\\x0d", "\x1b": "\\x1b", "\x7f": "\\x7f", "\x85": "\\x85",
            "\u2028": "\\u2028", "\u2029": "\\u2029", "\u061c": "\\u061c",
            "\u200e": "\\u200e", "\u200f": "\\u200f", "\u202a": "\\u202a",
            "\u202b": "\\u202b", "\u202c": "\\u202c", "\u202d": "\\u202d",
            "\u202e": "\\u202e", "\u2066": "\\u2066", "\u2067": "\\u2067",
            "\u2068": "\\u2068", "\u2069": "\\u2069", "\u200b": "\\u200b",
            "\u2060": "\\u2060", "\u2064": "\\u2064", "\ufeff": "\\ufeff",
            "\u00ad": "\\xad", "\U000e0041": "\\U000e0041", "\U000e007f": "\\U000e007f",
        }
        for char, expected in cases.items():
            with self.subTest(char=f"U+{ord(char):04X}"):
                self.assertEqual(escape_terminal(f"a{char}b"), f"a{expected}b")
        for kept in ("\u00e9", "\u4e2d", "\\", " ", "\U0001f600"):
            with self.subTest(kept=f"U+{ord(kept):04X}"):
                self.assertEqual(escape_terminal(kept), kept)

    def test_escape_terminal_keep_layout_preserves_lf_crlf_and_tab_only(self):
        self.assertEqual(
            escape_terminal("a\r\nb\n\tc\rd\x1b[0m\u2028e\r", keep_layout=True),
            "a\r\nb\n\tc\\x0dd\\x1b[0m\\u2028e\\x0d",
        )
        self.assertEqual(escape_terminal("a\n\tb"), "a\\x0a\\x09b")

    def test_escape_json_text_keeps_json_valid_and_equal(self):
        payload = {"k\u202e": ["\x7f\x85\u2028\u2029\u200b\ufeff\u00ad\U000e0041", "\x1b\t\n", "\u00e9"]}
        raw = json.dumps(payload, indent=2, ensure_ascii=False)
        escaped = escape_json_text(raw)
        self.assertEqual(json.loads(escaped), payload)
        self.assertNotRegex(escaped, "[\x00-\x09\x0b-\x1f\x7f-\x9f\u00ad\u200b\u2028\u2029\u202e\ufeff\U000e0041]")
        self.assertIn("\\udb40\\udc41", escaped)
        self.assertIn("\u00e9", escaped)

    def test_open_markdown_is_raw_without_tty_and_escaped_on_tty(self):
        directory = self.write_crafted_skill()
        raw = (directory / "SKILL.md").read_bytes()
        argv = ["skills", "open", "crafted-skill", "--format", "markdown", "--root", str(self.root)]
        code, data, err = run_main_bytes(argv, tty=False)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(data, raw + b"\n")
        code, data, err = run_main_bytes(argv, tty=True)
        self.assertEqual((code, err), (0, ""))
        text = data.decode("utf-8")
        self.assertEqual(text, escape_terminal(raw.decode("utf-8"), keep_layout=True) + "\n")
        self.assertNotRegex(text, "[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u200b\u202c\u202e\U000e0041]")
        self.assertIn("\\x1b[31malert", text)
        self.assertIn("text.\r\nTab\there, lone\\x0dCR", text)

    def test_json_output_is_raw_without_tty_and_escaped_on_tty(self):
        self.write_crafted_skill()
        catalog = load_skill_catalog([self.root])
        for argv, payload in (
            (["skills", "list", "--root", str(self.root)], catalog.browse()),
            (["skills", "search", "flip", "--root", str(self.root)], catalog.browse(query="flip")),
        ):
            with self.subTest(command=argv[1]):
                expected = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
                self.assertIn("\u202e", expected)
                code, data, err = run_main_bytes(argv, tty=False)
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(data, expected.encode("utf-8"))
                code, data, err = run_main_bytes(argv, tty=True)
                self.assertEqual((code, err), (0, ""))
                text = data.decode("utf-8")
                self.assertEqual(json.loads(text), payload)
                self.assertNotRegex(text, "[\x7f-\x9f\u200f\u202e]")
                self.assertIn("\\u202e", text)

    def test_setup_conflict_and_error_output_is_escaped(self):
        from poneglyph.setup import config

        crafted = "C:\\evil\x1b[2J\u202ename\x07"
        expected = "C:\\evil\\x1b[2J\\u202ename\\x07"
        for error, prefix, code_expected in (
            (config.SetupConflict(f"existing entry is incompatible: {crafted}"), "setup conflict", 2),
            (config.SetupError(f"cannot write {crafted}"), "setup error", 1),
            (PermissionError(13, "Permission denied", crafted), "setup error", 1),
        ):
            with self.subTest(prefix=prefix, error=type(error).__name__):
                stderr, stdout = io.StringIO(), io.StringIO()
                with patch.object(config, "_validate_home_overrides", side_effect=error), \
                        contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(stdout):
                    code = config.run_setup(["kiro"], dry_run=True)
                self.assertEqual((code, stdout.getvalue()), (code_expected, ""))
                line = stderr.getvalue()
                self.assertTrue(line.startswith(f"{prefix}: "), line)
                self.assertNotRegex(line, "[\x00-\x09\x0b-\x1f\x7f-\x9f\u202e]")
                # OSError formats its filename with repr(), which already
                # shows ESC as a single-backslash escape.
                self.assertIn(expected if "Errno" not in line else "evil\\x1b[2J", line)

    def failing_stat(self, names: set[str], *, child_only: bool):
        original_stat, original_lstat = os.stat, os.lstat

        def should_fail(target) -> bool:
            path = Path(os.fsdecode(target))
            if child_only:
                return path.parent.name in names
            return path.name in names

        def stat(target, *args, **kwargs):
            if should_fail(target):
                raise PermissionError(13, "Permission denied", os.fsdecode(target))
            return original_stat(target, *args, **kwargs)

        def lstat(target, *args, **kwargs):
            if should_fail(target):
                raise PermissionError(13, "Permission denied", os.fsdecode(target))
            return original_lstat(target, *args, **kwargs)

        # Path.exists() uses os.path.exists, which on Windows does not call
        # os.stat; emulate its Python 3.14 behaviour of returning False.
        original_exists = os.path.exists
        exists = lambda target: False if should_fail(target) else original_exists(target)
        return contextlib.ExitStack(), [
            patch.multiple(os, stat=stat, lstat=lstat), patch.object(os.path, "exists", exists),
        ]

    def test_unreadable_skill_md_is_reported_not_skipped(self):
        for name in ("alpha-skill", "bad-io", "zeta-skill"):
            write_skill(self.root, name)
        stack, patchers = self.failing_stat({"bad-io"}, child_only=True)
        with stack:
            for patcher in patchers:
                stack.enter_context(patcher)
            report = validate_skill_roots([self.root])
            with self.assertRaisesRegex(
                SkillError, rf"^cannot read skill root {re.escape(str(self.root.absolute()))}: \[Errno 13\]"
            ):
                load_skill_catalog([self.root])
        self.assertEqual(report["skills"], 2)
        self.assertEqual([p["skill"] for p in report["errors"]], ["bad-io"])
        self.assertTrue(report["errors"][0]["error"].startswith("cannot read package: [Errno 13]"))

    def test_unstatable_package_directory_is_reported_not_skipped(self):
        for name in ("alpha-skill", "bad-dir", "zeta-skill"):
            write_skill(self.root, name)
        original_stat, original_lstat = os.stat, os.lstat

        def failing(original):
            def call(target, *args, **kwargs):
                if Path(os.fsdecode(target)).name == "bad-dir":
                    raise PermissionError(13, "Permission denied", os.fsdecode(target))
                return original(target, *args, **kwargs)
            return call

        # Path.is_dir() uses os.path.isdir, which on Windows does not call
        # os.stat; emulate its Python 3.14 behaviour of returning False.
        original_isdir = os.path.isdir
        isdir = lambda target: False if Path(os.fsdecode(target)).name == "bad-dir" else original_isdir(target)
        with patch.multiple(os, stat=failing(original_stat), lstat=failing(original_lstat)), \
                patch.object(os.path, "isdir", isdir):
            report = validate_skill_roots([self.root])
            with self.assertRaisesRegex(SkillError, r"^cannot read skill root .*: \[Errno 13\]"):
                load_skill_catalog([self.root])
        self.assertEqual(report["skills"], 2)
        self.assertEqual([p["skill"] for p in report["errors"]], ["bad-dir"])

    def test_missing_skill_md_and_plain_files_are_still_ignored(self):
        write_skill(self.root, "good-skill")
        (self.root / "notes").mkdir()
        (self.root / "README.md").write_text("x", encoding="utf-8")
        self.assertEqual(validate_skill_roots([self.root])["skills"], 1)
        self.assertTrue(validate_skill_roots([self.root])["valid"])

    def test_really_unreadable_package_directory_is_reported(self):
        write_skill(self.root, "good-skill")
        locked = write_skill(self.root, "bad-acl")
        if sys.platform == "win32":
            try:
                user = subprocess.run(
                    ["whoami"], capture_output=True, text=True, timeout=30, check=True,
                ).stdout.strip()
                # Deny only list-directory and read-attributes: denying READ_CONTROL
                # or SYNCHRONIZE would stop icacls from removing the entry again.
                subprocess.run(
                    ["icacls", str(locked), "/deny", f"{user}:(OI)(CI)(RD,RA)"],
                    capture_output=True, timeout=30, check=True,
                )
            except (OSError, subprocess.SubprocessError):
                self.skipTest("icacls is unavailable on this host")
            unlock = lambda: subprocess.run(
                ["icacls", str(locked), "/remove:d", user], capture_output=True, timeout=30, check=False,
            )
        else:
            if hasattr(os, "geteuid") and os.geteuid() == 0:
                self.skipTest("permission bits do not restrict root")
            locked.chmod(0)
            unlock = lambda: locked.chmod(0o755)
        try:
            try:
                os.lstat(locked / "SKILL.md")
            except PermissionError:
                pass
            else:
                self.skipTest("the folder stayed readable on this host")
            report = validate_skill_roots([self.root])
            with self.assertRaisesRegex(SkillError, r"^cannot read skill root "):
                load_skill_catalog([self.root])
        finally:
            unlock()
        self.assertEqual(report["skills"], 1)
        self.assertEqual([p["skill"] for p in report["errors"]], ["bad-acl"])
        self.assertIn("cannot read package: ", report["errors"][0]["error"])


class ReviewP14Tests(unittest.TestCase):
    """Root links (P14, adjusted by P15-1: unresolvable links are skipped in
    strict loading and reported only by validate); lone surrogates."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.root = self.base / "skills"
        self.root.mkdir()
        write_skill(self.root, "alpha-skill")
        write_skill(self.root, "zeta-skill")

    def symlink(self, link: Path, target, *, directory: bool) -> None:
        try:
            os.symlink(target, link, target_is_directory=directory)
        except (OSError, NotImplementedError):
            self.skipTest("creating symbolic links is unavailable on this host")

    def assert_strict_skips_and_validate_reports(self, name: str, reason: str) -> None:
        """Review P15-1: unresolvable root links never fail strict loading."""
        catalog = load_skill_catalog([self.root])
        self.assertEqual([item["id"] for item in catalog.browse()["skills"]], ["alpha-skill", "zeta-skill"])
        report = validate_skill_roots([self.root])
        self.assertEqual(report["skills"], 2)
        self.assertEqual(len(report["errors"]), 1, report["errors"])
        self.assertEqual(report["errors"][0]["skill"], name)
        self.assertTrue(
            report["errors"][0]["error"].startswith(
                f"links and reparse points are not supported: {name} ({reason}"
            ),
            report["errors"][0]["error"],
        )
        self.assertEqual(run_cli("--root", str(self.root))[0], 2)
        self.assertEqual(run_cli("--root", str(self.root), command="list")[0], 0)

    def assert_resolvable_link_error(self, name: str) -> None:
        message = f"links and reparse points are not supported: {name}"
        report = validate_skill_roots([self.root])
        self.assertEqual(report["skills"], 2)
        self.assertEqual([(p["skill"], p["error"]) for p in report["errors"]], [(name, message)])
        with self.assertRaisesRegex(SkillError, rf"^{re.escape(message)}$"):
            load_skill_catalog([self.root])

    def test_dead_skill_md_symlink_is_reported(self):
        package = self.root / "dead-link"
        package.mkdir()
        self.symlink(package / "SKILL.md", self.base / "missing.md", directory=False)
        report = validate_skill_roots([self.root])
        self.assertEqual(report["skills"], 2)
        self.assertEqual([p["skill"] for p in report["errors"]], ["dead-link"])
        self.assertIn("links and reparse points are not supported: SKILL.md", report["errors"][0]["error"])
        with self.assertRaisesRegex(SkillError, r"^dead-link: links and reparse points are not supported"):
            load_skill_catalog([self.root])

    def test_symlink_loop_root_entry_never_fails_strict_loading(self):
        self.symlink(self.root / "loop-skill", "loop-skill", directory=True)
        self.assert_strict_skips_and_validate_reports("loop-skill", "cannot resolve target: ")

    def test_dangling_directory_symlink_root_entry_is_skipped_in_strict_mode(self):
        self.symlink(self.root / "gone-skill", self.base / "gone", directory=True)
        self.assert_strict_skips_and_validate_reports("gone-skill", "target does not exist)")

    def test_dangling_file_symlink_root_entry_is_skipped_in_strict_mode(self):
        # For example a stale README.md link in a user skill root.
        self.symlink(self.root / "README.md", self.base / "moved-readme.md", directory=False)
        self.assert_strict_skips_and_validate_reports("README.md", "target does not exist)")

    def test_resolvable_directory_symlink_root_entry_is_still_an_error(self):
        target = write_skill(self.base / "outside", "linked-skill")
        self.symlink(self.root / "linked-skill", target, directory=True)
        self.assert_resolvable_link_error("linked-skill")

    def test_symlink_to_a_file_in_the_root_is_still_ignored(self):
        target = self.base / "notes.txt"
        target.write_text("x", encoding="utf-8")
        self.symlink(self.root / "notes-link", target, directory=False)
        self.assertEqual(validate_skill_roots([self.root]), {
            "valid": True, "skills": 2,
            "catalog_fingerprint": load_skill_catalog([self.root]).fingerprint,
        })

    @unittest.skipUnless(sys.platform == "win32", "junctions exist only on Windows")
    def test_junction_without_target_is_skipped_in_strict_mode(self):
        import _winapi

        target = self.base / "junction-target"
        target.mkdir()
        junction = self.root / "orphan-skill"
        _winapi.CreateJunction(str(target), str(junction))
        self.addCleanup(lambda: os.path.lexists(junction) and os.rmdir(junction))
        target.rmdir()
        with self.assertRaises(OSError):
            os.stat(junction)
        self.assert_strict_skips_and_validate_reports("orphan-skill", "")

    def test_unresolvable_link_reason_shows_the_code_and_plain_windows_path(self):
        # Review P17: the code is back in front of the OS text (lost in 6a0a0bb).
        path = PureWindowsPath(r"C:\Skills\loop-skill")
        error = OSError(errno.ELOOP, "The name of the file cannot be resolved by the system", str(path))
        message = str(_UnresolvableLink(path, error))
        self.assertEqual(
            message,
            f"links and reparse points are not supported: loop-skill (cannot resolve target: [Errno {errno.ELOOP}] "
            "The name of the file cannot be resolved by the system: C:\\Skills\\loop-skill)",
        )
        self.assertNotIn("\\\\", message)
        error.winerror = 1921
        self.assertIn("(cannot resolve target: [WinError 1921] The name of the file", str(_UnresolvableLink(path, error)))

    def test_symlink_loop_reason_shows_the_plain_path(self):
        link = self.root / "loop-skill"
        self.symlink(link, "loop-skill", directory=True)
        report = validate_skill_roots([self.root])
        self.assertEqual(len(report["errors"]), 1, report["errors"])
        self.assertTrue(report["errors"][0]["error"].endswith(f": {link})"), report["errors"][0]["error"])
        reason = "[WinError 1921]" if sys.platform == "win32" else f"[Errno {errno.ELOOP}]"
        self.assertIn(f"(cannot resolve target: {reason} ", report["errors"][0]["error"])

    @unittest.skipUnless(sys.platform == "win32", "junctions exist only on Windows")
    def test_junction_loop_reason_shows_the_plain_windows_path(self):
        import _winapi

        first, second = self.root / "loop-skill", self.base / "loop-back"
        second.mkdir()
        _winapi.CreateJunction(str(second), str(first))
        self.addCleanup(lambda: os.path.lexists(first) and os.rmdir(first))
        second.rmdir()
        _winapi.CreateJunction(str(first), str(second))
        self.addCleanup(lambda: os.path.lexists(second) and os.rmdir(second))
        try:
            os.stat(first)
        except FileNotFoundError:
            self.skipTest("this Windows build reports the junction loop as a missing target")
        except OSError:
            pass
        else:
            self.skipTest("this Windows build resolves the junction loop")
        error = validate_skill_roots([self.root])["errors"][0]["error"]
        self.assertRegex(error, r"\(cannot resolve target: \[WinError \d+\] ")
        self.assertIn(str(first), error)
        self.assertNotIn("\\\\", error)
        self.assertEqual(len(load_skill_catalog([self.root]).browse()["skills"]), 2)

    @unittest.skipUnless(sys.platform == "win32", "junctions exist only on Windows")
    def test_resolvable_junction_root_entry_is_still_an_error(self):
        import _winapi

        target = write_skill(self.base / "outside", "junction-skill")
        junction = self.root / "junction-skill"
        _winapi.CreateJunction(str(target), str(junction))
        self.addCleanup(lambda: os.path.lexists(junction) and os.rmdir(junction))
        self.assert_resolvable_link_error("junction-skill")

    def test_escape_terminal_handles_lone_surrogates(self):
        self.assertEqual(escape_terminal("a\ud800b\udfffc\udc80"), "a\\ud800b\\udfffc\\udc80")
        self.assertEqual(escape_terminal("\ud83d\n", keep_layout=True), "\\ud83d\n")
        self.assertEqual(escape_terminal("\U0001f600"), "\U0001f600")
        raw = json.dumps({"name\udc80": ["\ud83d", "ok"]}, indent=2, ensure_ascii=False)
        escaped = escape_json_text(raw)
        self.assertEqual(json.loads(escaped), {"name\udc80": ["\ud83d", "ok"]})
        escaped.encode("utf-8")  # no lone surrogate left to break the output encoding

    def test_cli_escapes_lone_surrogates_from_undecodable_names(self):
        report = {"valid": False, "skills": 0, "errors": [
            {"root": "/r", "skill": "bad\udcff", "error": "folder name must match frontmatter name"},
        ]}
        with patch("poneglyph.library.validate_skill_roots", return_value=report):
            code, stdout, stderr = run_cli()
        self.assertEqual((code, stdout), (2, ""))
        self.assertIn("error: bad\\udcff: folder name must match", stderr)
        stderr.encode("utf-8")


class ZeroWidthJoinerTests(unittest.TestCase):
    """U+200D is kept so emoji sequences render; other format characters stay escaped."""

    def test_zwj_emoji_and_variation_selectors_pass_through(self):
        for text in (
            "\U0001f468\u200d\U0001f4bb",  # man technologist
            "\U0001f3f3\ufe0f\u200d\U0001f308",  # rainbow flag (VS16 + ZWJ)
            "\u2764\ufe0f",  # heavy heart with VS16
            "\u845b\U000e0100",  # ideographic variation selector (Mn)
            "\u2601\ufe0e",  # VS15 text presentation
        ):
            with self.subTest(text=ascii(text)):
                self.assertEqual(escape_terminal(text), text)
                self.assertEqual(escape_terminal(text, keep_layout=True), text)

    def test_other_format_characters_stay_escaped(self):
        cases = {
            "\u200b": "\\u200b", "\u200c": "\\u200c", "\u202e": "\\u202e",
            "\u2060": "\\u2060", "\ufeff": "\\ufeff", "\u00ad": "\\xad",
            "\U000e0067": "\\U000e0067",
        }
        for char, expected in cases.items():
            with self.subTest(char=f"U+{ord(char):04X}"):
                self.assertEqual(escape_terminal(f"a{char}\u200db"), f"a{expected}\u200db")

    def test_subdivision_flag_tags_stay_escaped_as_documented(self):
        england = "\U0001f3f4\U000e0067\U000e0062\U000e0065\U000e006e\U000e0067\U000e007f"
        self.assertEqual(
            escape_terminal(england),
            "\U0001f3f4\\U000e0067\\U000e0062\\U000e0065\\U000e006e\\U000e0067\\U000e007f",
        )

    def test_tty_json_and_markdown_keep_zwj(self):
        payload = {"emoji": "\U0001f468\u200d\U0001f4bb", "rtl": "\u202e"}
        escaped = escape_json_text(json.dumps(payload, indent=2, ensure_ascii=False))
        self.assertIn("\U0001f468\u200d\U0001f4bb", escaped)
        self.assertIn("\\u202e", escaped)
        self.assertEqual(json.loads(escaped), payload)

        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / "skills"
        directory = write_skill(root, "emoji-skill")
        skill_md = directory / "SKILL.md"
        skill_md.write_bytes(
            skill_md.read_bytes() + "\nCoder \U0001f468\u200d\U0001f4bb, hidden\u200bspace\n".encode("utf-8")
        )
        argv = ["skills", "open", "emoji-skill", "--format", "markdown", "--root", str(root)]
        code, data, err = run_main_bytes(argv, tty=True)
        self.assertEqual((code, err), (0, ""))
        text = data.decode("utf-8")
        self.assertIn("Coder \U0001f468\u200d\U0001f4bb, hidden\\u200bspace", text)


class ReviewP17Tests(unittest.TestCase):
    """OSError diagnostics keep the error code and the OS text, with plain paths (B8)."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "skills"
        for name in ("alpha-skill", "bad-io", "zeta-skill"):
            write_skill(self.root, name)

    def test_os_reason_formats(self):
        from poneglyph.library import _os_reason

        windows = r"C:\Skills\bad-io"
        cases = [
            (PermissionError(errno.EACCES, "Permission denied", windows),
             f"[Errno {errno.EACCES}] Permission denied: C:\\Skills\\bad-io"),
            (OSError(errno.ENOENT, "No such file or directory", "a b", None, "c"),
             f"[Errno {errno.ENOENT}] No such file or directory: a b -> c"),
            (OSError(errno.ENOENT, "No such file or directory", b"raw"),
             f"[Errno {errno.ENOENT}] No such file or directory: raw"),
            (OSError(errno.EIO, "Input/output error"), f"[Errno {errno.EIO}] Input/output error"),
            (OSError("custom text"), "custom text"),
        ]
        for error, expected in cases:
            with self.subTest(error=repr(error)):
                self.assertEqual(_os_reason(error), expected)
        self.assertEqual(_os_reason(OSError(errno.EIO, "Input/output error"), windows),
                         f"[Errno {errno.EIO}] Input/output error: C:\\Skills\\bad-io")
        winerror = OSError(errno.ELOOP, "Cannot resolve", windows)
        winerror.winerror = 1921
        self.assertEqual(_os_reason(winerror), "[WinError 1921] Cannot resolve: C:\\Skills\\bad-io")

    def test_cannot_read_package_and_root_show_the_plain_path(self):
        from poneglyph import library as skills

        original = skills._check_path
        windows = r"C:\Skills\bad-io"

        def check(path, *, directory=False):
            if path.name == "bad-io":
                raise PermissionError(errno.EACCES, "Permission denied", windows)
            return original(path, directory=directory)

        with patch("poneglyph.library._check_path", check):
            report = validate_skill_roots([self.root])
            with self.assertRaises(SkillError) as raised:
                load_skill_catalog([self.root])
        reason = f"[Errno {errno.EACCES}] Permission denied: C:\\Skills\\bad-io"
        self.assertEqual([p["error"] for p in report["errors"]], [f"cannot read package: {reason}"])
        self.assertEqual(str(raised.exception), f"cannot read skill root {self.root.absolute()}: {reason}")
        self.assertNotIn("\\\\", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
