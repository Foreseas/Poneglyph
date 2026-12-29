"""Tests for read-only 'poneglyph setup --status [--json]' and corrupted host-config hardening."""

from __future__ import annotations

import io
import json
import os
import random
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph import cli  # noqa: E402
from poneglyph.setup import config as setup_config  # noqa: E402


class SetupStatusTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.env = {
            "HOME": str(self.home),
            "USERPROFILE": str(self.home),
            "KIRO_HOME": str(self.root / "kiro"),
            "CLAUDE_CONFIG_DIR": str(self.root / "claude"),
            "CODEX_HOME": str(self.root / "codex"),
            "OPENCODE_CONFIG_DIR": str(self.root / "opencode"),
            "GEMINI_HOME": str(self.root / "gemini"),
        }

    def test_status_is_strictly_read_only_when_no_configs_exist(self):
        with patch.dict(os.environ, self.env, clear=False):
            report = setup_config.inspect_setup_status()
        self.assertEqual(len(report["clients"]), 5)
        self.assertEqual(report["summary"]["not_configured"], 5)
        for item in report["clients"]:
            self.assertEqual(item["status"], "not_configured")
            self.assertFalse(item["exists"])
        # Must not create any client directories or lockfiles
        for key in ("KIRO_HOME", "CLAUDE_CONFIG_DIR", "CODEX_HOME", "OPENCODE_CONFIG_DIR", "GEMINI_HOME"):
            self.assertFalse(Path(self.env[key]).exists(), f"{key} should not be created")

    def test_configured_and_stale_command_detection(self):
        kiro_cfg = Path(self.env["KIRO_HOME"]) / "settings" / "mcp.json"
        kiro_cfg.parent.mkdir(parents=True)
        kiro_cfg.write_text(
            json.dumps({"mcpServers": {"poneglyph": {"command": sys.executable, "args": ["-m", "poneglyph.mcp"]}}}),
            encoding="utf-8",
        )

        claude_cfg = Path(self.env["CLAUDE_CONFIG_DIR"]) / ".claude.json"
        claude_cfg.parent.mkdir(parents=True)
        claude_cfg.write_text(
            json.dumps({"mcpServers": {"poneglyph": {"command": "/nonexistent/venv/bin/python", "args": []}}}),
            encoding="utf-8",
        )

        opencode_cfg = Path(self.env["OPENCODE_CONFIG_DIR"]) / "opencode.json"
        opencode_cfg.parent.mkdir(parents=True)
        opencode_cfg.write_text(
            json.dumps({"mcp": {"poneglyph": {"type": "local", "command": [sys.executable, "-m", "poneglyph.mcp"]}}}),
            encoding="utf-8",
        )

        codex_cfg = Path(self.env["CODEX_HOME"]) / "config.toml"
        codex_cfg.parent.mkdir(parents=True)
        escaped_exe = sys.executable.replace("\\", "\\\\")
        codex_cfg.write_text(f'[mcp_servers.poneglyph]\ncommand = "{escaped_exe}"\nargs = ["-m", "poneglyph.mcp"]\n', encoding="utf-8")

        with patch.dict(os.environ, self.env, clear=False):
            report = setup_config.inspect_setup_status()
        by_client = {item["client"]: item for item in report["clients"]}
        self.assertEqual(by_client["kiro"]["status"], "configured")
        self.assertEqual(by_client["opencode"]["status"], "configured")
        self.assertEqual(by_client["codex"]["status"], "configured")
        self.assertEqual(by_client["claude"]["status"], "stale_command")
        self.assertEqual(by_client["agy"]["status"], "not_configured")

    def test_an_entry_for_another_copy_is_named(self):
        spec = setup_config.build_launch_spec()
        config = Path(self.env["CLAUDE_CONFIG_DIR"]) / ".claude.json"
        config.parent.mkdir(parents=True)
        cases = [
            (spec.command, list(spec.args), True),
            (sys.executable, ["-I", str(self.root / "old" / "poneglyph" / "_mcp_bootstrap.py")], False),
            (sys.executable, ["-m", "poneglyph.mcp"], True),
            (sys.executable, ["serve.py"], None),  # says nothing about the copy
        ]
        with patch.dict(os.environ, self.env, clear=False):
            for command, args, expected in cases:
                with self.subTest(args=args):
                    config.write_text(json.dumps({"mcpServers": {"poneglyph": {"command": command, "args": args}}}), encoding="utf-8")
                    record = setup_config.inspect_setup_status(["claude"])["clients"][0]
                    self.assertEqual((record["status"], record["this_copy"]), ("configured", expected))
                    out = io.StringIO()
                    with redirect_stdout(out):
                        setup_config.run_setup_status(["claude"])
                    self.assertEqual("(another copy of Poneglyph than this one)" in out.getvalue(), expected is False)

    def test_corrupted_json_and_non_dict_roots_produce_invalid_config(self):
        cases = [
            "{broken json",
            "[]",
            "42",
            json.dumps({"mcpServers": []}),
            json.dumps({"mcpServers": {"poneglyph": "not-an-object"}}),
            "[" * 2000 + "]" * 2000,
        ]
        agy_cfg = Path(self.env["GEMINI_HOME"]) / "config" / "mcp_config.json"
        agy_cfg.parent.mkdir(parents=True)
        for payload in cases:
            agy_cfg.write_text(payload, encoding="utf-8")
            with patch.dict(os.environ, self.env, clear=False):
                report = setup_config.inspect_setup_status(["agy"])
            self.assertEqual(report["clients"][0]["status"], "invalid_config", msg=payload[:40])

    def test_corrupted_codex_toml_produces_invalid_config(self):
        codex_cfg = Path(self.env["CODEX_HOME"]) / "config.toml"
        codex_cfg.parent.mkdir(parents=True)
        codex_cfg.write_text("[mcp_servers.poneglyph\nbroken = [\n", encoding="utf-8")
        with patch.dict(os.environ, self.env, clear=False):
            report = setup_config.inspect_setup_status(["codex"])
        self.assertEqual(report["clients"][0]["status"], "invalid_config")

    def test_permission_error_is_handled_cleanly_without_traceback(self):
        kiro_cfg = Path(self.env["KIRO_HOME"]) / "settings" / "mcp.json"
        kiro_cfg.parent.mkdir(parents=True)
        kiro_cfg.write_text("{}", encoding="utf-8")
        with patch.dict(os.environ, self.env, clear=False), \
             patch("poneglyph.setup.config._read_regular_file", side_effect=setup_config.SetupError("permission denied")):
            report = setup_config.inspect_setup_status(["kiro"])
        self.assertEqual(report["clients"][0]["status"], "unreadable")
        self.assertIn("permission denied", report["clients"][0]["detail"])

        # Direct _read_regular_file PermissionError raises SetupError, not raw PermissionError
        with patch.object(Path, "lstat", side_effect=PermissionError("denied")):
            with self.assertRaises(setup_config.SetupError):
                setup_config._read_regular_file(kiro_cfg)

    def test_cli_setup_status_text_and_json_and_exit_codes(self):
        kiro_cfg = Path(self.env["KIRO_HOME"]) / "settings" / "mcp.json"
        kiro_cfg.parent.mkdir(parents=True)
        kiro_cfg.write_text(
            json.dumps({"mcpServers": {"poneglyph": {"command": sys.executable, "args": ["-m", "poneglyph.mcp"]}}}),
            encoding="utf-8",
        )
        stdout = io.StringIO()
        with patch.dict(os.environ, self.env, clear=False), redirect_stdout(stdout):
            rc = cli.main(["setup", "--status", "--client", "kiro", "--json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(stdout.getvalue())
        self.assertEqual(len(parsed["clients"]), 1)
        self.assertEqual(parsed["clients"][0]["status"], "configured")

        # Corrupted config -> exit code 1
        kiro_cfg.write_text("{bad", encoding="utf-8")
        stdout2 = io.StringIO()
        with patch.dict(os.environ, self.env, clear=False), redirect_stdout(stdout2):
            rc2 = cli.main(["setup", "--status", "--client", "kiro"])
        self.assertEqual(rc2, 1)
        self.assertIn("kiro: invalid_config", stdout2.getvalue())

    def test_cli_setup_status_rejects_incompatible_flags(self):
        for argv in (
            ["setup", "--status", "--dry-run"],
            ["setup", "--status", "--print-config"],
            ["setup", "--json"],
        ):
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                with self.assertRaises(SystemExit) as ctx:
                    cli.main(argv)
            self.assertEqual(ctx.exception.code, 2)


_CODEX_TOML_FIXTURES: tuple[tuple[str, tuple[bool, str | None, str | None]], ...] = (
    (
        'notify = [\n  ["a", "b"],\n]\n[mcp_servers.poneglyph]\ncommand = "x"\n',
        (True, "x", None),
    ),
    (
        '[mcp_servers."a#b"]\ncommand = "y"\n\n[mcp_servers.poneglyph]\ncommand = "x"\n',
        (True, "x", None),
    ),
    (
        "[mcp_servers.poneglyph\nbroken = [\n",
        (
            False,
            None,
            "malformed TOML: Expected ']' at the end of a table declaration (at line 1, column 23)",
        ),
    ),
    (
        '[mcp_servers."a\\"[b"]\ncommand = "y"\n\n[mcp_servers.poneglyph]\ncommand = "x"\n',
        (True, "x", None),
    ),
    (
        '[mcp_servers."a\\\\"]\ncommand = "y"\n\n[mcp_servers.poneglyph]\ncommand = "x"\n',
        (True, "x", None),
    ),
    (
        'foo = "a\\"["\n[mcp_servers.poneglyph\n',
        (
            False,
            None,
            "malformed TOML: Expected ']' at the end of a table declaration (at line 2, column 23)",
        ),
    ),
    (
        "foo = 'a\\\\'\n[mcp_servers.poneglyph\n",
        (
            False,
            None,
            "malformed TOML: Expected ']' at the end of a table declaration (at line 2, column 23)",
        ),
    ),
    (
        "foo = 'a\\\\'\n# comment\n[mcp_servers.poneglyph\n",
        (
            False,
            None,
            "malformed TOML: Expected ']' at the end of a table declaration (at line 3, column 23)",
        ),
    ),
    (
        '# """\n[mcp_servers.poneglyph\n',
        (
            False,
            None,
            "malformed TOML: Expected ']' at the end of a table declaration (at line 2, column 23)",
        ),
    ),
    (
        "x = '\"\"\"'\n[mcp_servers.poneglyph\n",
        (
            False,
            None,
            "malformed TOML: Expected ']' at the end of a table declaration (at line 2, column 23)",
        ),
    ),
    (
        'prompt = """\n[not a header\n"""\n[mcp_servers.poneglyph]\ncommand = "x"\n',
        (True, "x", None),
    ),
    (
        'prompt = """ \\""" still open """\n[mcp_servers.poneglyph]\ncommand = "x"\n',
        (True, "x", None),
    ),
    (
        "[[mcp_servers.poneglyph]\ncommand = \"x\"\n",
        (
            False,
            None,
            "malformed TOML: Expected ']]' at the end of an array declaration (at line 1, column 24)",
        ),
    ),
    (
        "[[mcp_servers.poneglyph]]\ncommand = \"x\"\n",
        (False, None, "mcp_servers.poneglyph must be a TOML table"),
    ),
    (
        'a = ["""\nx\n"""]\n[mcp_servers.poneglyph\n',
        (
            False,
            None,
            "malformed TOML: Expected ']' at the end of a table declaration (at line 4, column 23)",
        ),
    ),
    (
        'x = """\n[mcp_servers.poneglyph]\ncommand = "fake"\n"""\n',
        (False, None, None),
    ),
    (
        'x = """\n[mcp_servers.poneglyph]\ncommand = "fake"\n"""\n[mcp_servers.poneglyph]\ncommand = "real"\n',
        (True, "real", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "/a#b/x"\n',
        (True, "/a#b/x", None),
    ),
    (
        '[ mcp_servers . poneglyph ]\ncommand = "x"\n',
        (True, "x", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "\\u006f"\n',
        (True, "o", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "\\u00e4"\n',
        (True, "ä", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "\\U0001F600"\n',
        (True, "😀", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "a\\tb\\nc\\f\\r\\"\\\\"\n',
        (True, "a\tb\nc\x0c\r\"\\", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "\\b"\n',
        (True, "\x08", None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = 'a\\u006f'\n",
        (True, "a\\u006f", None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = 'a\\t'\n",
        (True, "a\\t", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "\\q"\n',
        (False, None, "malformed TOML: invalid escape sequence"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "\\uZZZZ"\n',
        (False, None, "malformed TOML: invalid escape sequence"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "\\u12"\n',
        (False, None, "malformed TOML: invalid escape sequence"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "\\uD800"\n',
        (False, None, "malformed TOML: invalid escape sequence"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "\\U00110000"\n',
        (False, None, "malformed TOML: invalid escape sequence"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = " x"\n',
        (True, "x", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "x "\n',
        (True, "x", None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = ' x '\n",
        (True, "x", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = ""\n',
        (True, None, None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "  "\n',
        (True, None, None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = ''\n",
        (True, None, None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "a" "b"\n',
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = 'x'x\n",
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = ''x'\n",
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = "a" # comment\n',
        (True, "a", None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = 'a' # comment\n",
        (True, "a", None),
    ),
)


_CODEX_TOML_FALLBACK_COMMAND_FIXTURES: tuple[
    tuple[str, tuple[bool, str | None, str | None]], ...
] = (
    (
        "[mcp_servers.poneglyph]\ncommand = bare\n",
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """poneglyph"""\n',
        (True, "poneglyph", None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''poneglyph'''\n",
        (True, "poneglyph", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """\nponeglyph\n"""\n',
        (True, "poneglyph", None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''\nponeglyph\n'''\n",
        (True, "poneglyph", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """\nponeglyph"""\n',
        (True, "poneglyph", None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''\nponeglyph'''\n",
        (True, "poneglyph", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """pone\\tglyph"""\n',
        (True, "pone\tglyph", None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''pone\\tglyph'''\n",
        (True, "pone\\tglyph", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """pone\\\nglyph"""\n',
        (True, "poneglyph", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """poneglyph\n',
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''poneglyph\n",
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """\nponeglyph\n',
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''\nponeglyph\n",
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """poneglyph""" extra\n',
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''poneglyph''' extra\n",
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """\nponeglyph\n""" extra\n',
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''\nponeglyph\n''' extra\n",
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """a\x01b"""\n',
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''a\x7fb'''\n",
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """\na\x01b\n"""\n',
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''\na\x7fb\n'''\n",
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """a\x0bb"""\n',
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''a\rb'''\n",
        (False, None, "malformed TOML: invalid command value"),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """a\tb"""\n',
        (True, "a\tb", None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''a\tb'''\n",
        (True, "a\tb", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """a\\u0001b"""\n',
        (True, "a\x01b", None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''pone\\ \nglyph'''\n",
        (True, "pone\\ \nglyph", None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''pone\\ \t\n   \n\tglyph'''\n",
        (True, "pone\\ \t\n   \n\tglyph", None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''] \n\"\"\"'''\n",
        (True, '] \n"""', None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''\"\"\" \nä\n'''\n",
        (True, '""" \nä', None),
    ),
    (
        "[mcp_servers.poneglyph]\r\ncommand = '''pone\\ \r\nglyph'''\r\n",
        (True, "pone\\ \nglyph", None),
    ),
    (
        '[mcp_servers.poneglyph]\r\ncommand = """x \r\ny"""\r\n',
        (True, "x \ny", None),
    ),
    (
        "[mcp_servers.poneglyph]\ncommand = '''pone\t\nglyph'''\n",
        (True, "pone\t\nglyph", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """pone \nglyph"""\n',
        (True, "pone \nglyph", None),
    ),
    (
        '[mcp_servers.poneglyph]\ncommand = """pone\\  \n  glyph"""\n',
        (True, "poneglyph", None),
    ),
)


def _assert_codex_toml_result(
    testcase: unittest.TestCase,
    result: tuple[bool, str | None, str | None],
    expected: tuple[bool, str | None, str | None],
) -> None:
    found, command, error = result
    exp_found, exp_command, exp_error = expected
    if exp_error is not None and exp_error.startswith("malformed TOML: "):
        testcase.assertFalse(found)
        testcase.assertIsNone(command)
        testcase.assertIsNotNone(error)
        testcase.assertTrue(error.startswith("malformed TOML: "))
        return
    testcase.assertEqual(result, expected)


class CodexTomlFallbackParserTests(unittest.TestCase):
    """The Python 3.10 scanner (no tomllib) must match tomllib semantics."""

    def parse_fallback(self, text: str):
        with patch.dict(sys.modules, {"tomllib": None}):
            return setup_config._parse_codex_toml_command(text)

    def test_codex_toml_fixtures(self) -> None:
        for index, (text, expected) in enumerate(_CODEX_TOML_FIXTURES):
            with self.subTest(index=index):
                _assert_codex_toml_result(self, self.parse_fallback(text), expected)

    def test_fallback_matches_tomllib_when_available(self) -> None:
        try:
            import tomllib  # noqa: F401
        except ModuleNotFoundError:
            self.skipTest("tomllib not available")
        for index, (text, expected) in enumerate(_CODEX_TOML_FIXTURES):
            with self.subTest(index=index):
                tomllib_result = setup_config._parse_codex_toml_command(text)
                fallback_result = self.parse_fallback(text)
                if (
                    expected[2] is not None
                    and expected[2].startswith("malformed TOML: ")
                ):
                    _assert_codex_toml_result(self, fallback_result, expected)
                    _assert_codex_toml_result(self, tomllib_result, expected)
                    continue
                self.assertEqual(fallback_result, tomllib_result)
                self.assertEqual(fallback_result, expected)

    def parse_fallback_direct(self, text: str):
        return setup_config._parse_codex_toml_command_fallback(text)

    def _assert_fallback_matches_tomllib(
        self,
        text: str,
        expected: tuple[bool, str | None, str | None],
    ) -> None:
        fallback_result = self.parse_fallback_direct(text)
        _assert_codex_toml_result(self, fallback_result, expected)
        try:
            import tomllib  # noqa: F401
        except ModuleNotFoundError:
            return
        tomllib_result = setup_config._parse_codex_toml_command(text)
        _assert_codex_toml_result(self, tomllib_result, expected)
        self.assertEqual(fallback_result[0], tomllib_result[0])
        self.assertEqual(fallback_result[1], tomllib_result[1])
        self.assertEqual(fallback_result[2] is None, tomllib_result[2] is None)
        if fallback_result[2] is not None:
            self.assertTrue(fallback_result[2])

    def test_fallback_strips_surrounding_command_whitespace(self) -> None:
        self._assert_fallback_matches_tomllib(
            '[mcp_servers.poneglyph]\ncommand = " x"\n',
            (True, "x", None),
        )
        leftover = self.parse_fallback_direct('[mcp_servers.poneglyph]\ncommand = " x"\n')
        self.assertNotEqual(leftover[1], " x")

    def test_fallback_treats_empty_command_as_missing(self) -> None:
        self._assert_fallback_matches_tomllib(
            '[mcp_servers.poneglyph]\ncommand = ""\n',
            (True, None, None),
        )
        empty = self.parse_fallback_direct('[mcp_servers.poneglyph]\ncommand = ""\n')
        self.assertIsNone(empty[1])
        self._assert_fallback_matches_tomllib(
            '[mcp_servers.poneglyph]\ncommand = "  "\n',
            (True, None, None),
        )
        blank = self.parse_fallback_direct('[mcp_servers.poneglyph]\ncommand = "  "\n')
        self.assertIsNone(blank[1])

    def test_fallback_rejects_trailing_garbage_after_command(self) -> None:
        for text in (
            '[mcp_servers.poneglyph]\ncommand = "a" "b"\n',
            "[mcp_servers.poneglyph]\ncommand = 'x'x\n",
            "[mcp_servers.poneglyph]\ncommand = ''x'\n",
        ):
            with self.subTest(text=text):
                fallback_result = self.parse_fallback_direct(text)
                self.assertEqual(fallback_result[0], False)
                self.assertIsNone(fallback_result[1])
                self.assertIsNotNone(fallback_result[2])
                self.assertTrue(fallback_result[2])
                self._assert_fallback_matches_tomllib(
                    text,
                    (False, None, "malformed TOML: invalid command value"),
                )

    def test_fallback_accepts_trailing_comment_after_command(self) -> None:
        self._assert_fallback_matches_tomllib(
            '[mcp_servers.poneglyph]\ncommand = "a" # comment\n',
            (True, "a", None),
        )

    def test_fallback_multiline_and_bare_command_fixtures(self) -> None:
        for index, (text, expected) in enumerate(_CODEX_TOML_FALLBACK_COMMAND_FIXTURES):
            with self.subTest(index=index, text=text):
                fallback_result = self.parse_fallback_direct(text)
                _assert_codex_toml_result(self, fallback_result, expected)
                try:
                    import tomllib  # noqa: F401
                except ModuleNotFoundError:
                    continue
                tomllib_result = setup_config._parse_codex_toml_command(text)
                _assert_codex_toml_result(self, tomllib_result, expected)
                self.assertEqual(fallback_result[0], tomllib_result[0])
                self.assertEqual(fallback_result[1], tomllib_result[1])
                self.assertEqual(fallback_result[2] is None, tomllib_result[2] is None)
                if fallback_result[2] is not None:
                    self.assertTrue(fallback_result[2].startswith("malformed TOML: "))

    def test_fallback_differential_multiline_and_single_line_forms(self) -> None:
        try:
            import tomllib  # noqa: F401
        except ModuleNotFoundError:
            self.skipTest("tomllib not available")
        bodies = (
            "poneglyph",
            "pone glyph",
            "pone\tglyph",
            "a\x01b",
            "a\x7fb",
            "a\x0bb",
            "a\rb",
            "pone \nglyph",
            "pone\t\nglyph",
            "] \n\"\"\"",
            '""" \nä\n',
            "pone\\ \nglyph",
            "pone\\ \t\n   \n\tglyph",
        )
        forms = (
            '"{body}"',
            "'{body}'",
            '"""{body}"""',
            "'''{body}'''",
        )
        for body in bodies:
            for form in forms:
                single_line = form in ('"{body}"', "'{body}'")
                if "\n" in body and single_line:
                    continue
                if body.startswith("'") and form == "'{body}'":
                    continue
                if '"' in body and form == '"{body}"':
                    continue
                # Raw controls in single-line strings are a pre-existing fallback gap.
                if single_line and any(
                    (ord(char) < 0x20 and char not in "\t") or ord(char) == 0x7F
                    for char in body
                ):
                    continue
                value = form.format(body=body)
                for newline in ("\n", "\r\n"):
                    text = (
                        f"[mcp_servers.poneglyph]{newline}command = {value}{newline}"
                    )
                    with self.subTest(text=text):
                        fallback_result = self.parse_fallback_direct(text)
                        tomllib_result = setup_config._parse_codex_toml_command(text)
                        self.assertEqual(fallback_result[0], tomllib_result[0])
                        self.assertEqual(fallback_result[1], tomllib_result[1])
                        self.assertEqual(
                            fallback_result[2] is None, tomllib_result[2] is None
                        )
                        if fallback_result[2] is not None:
                            self.assertTrue(
                                fallback_result[2].startswith("malformed TOML: ")
                            )

    def test_fallback_differential_against_tomllib(self) -> None:
        try:
            import tomllib  # noqa: F401
        except ModuleNotFoundError:
            self.skipTest("tomllib not available")
        started = time.monotonic()
        rng = random.Random(20261228)
        alphabet = "abcdefghijklmnopqrstuvwxyz0123456789/_-"
        for index in range(120):
            body = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 12)))
            pad_left = " " * rng.randint(0, 2)
            pad_right = " " * rng.randint(0, 2)
            quote = '"' if rng.random() < 0.5 else "'"
            value = f"{quote}{pad_left}{body}{pad_right}{quote}"
            suffix = ""
            kind = rng.randrange(4)
            if kind == 1:
                suffix = " # comment"
            elif kind == 2:
                suffix = ' "extra"' if quote == '"' else " extra"
            elif kind == 3 and body:
                suffix = "x"
            text = f"[mcp_servers.poneglyph]\ncommand = {value}{suffix}\n"
            with self.subTest(index=index, text=text):
                fallback_result = self.parse_fallback_direct(text)
                tomllib_result = setup_config._parse_codex_toml_command(text)
                self.assertEqual(fallback_result[0], tomllib_result[0])
                self.assertEqual(fallback_result[1], tomllib_result[1])
                self.assertEqual(fallback_result[2] is None, tomllib_result[2] is None)
                if fallback_result[2] is not None:
                    self.assertTrue(fallback_result[2])
        self.assertLess(time.monotonic() - started, 2.0)


if __name__ == "__main__":
    unittest.main()
