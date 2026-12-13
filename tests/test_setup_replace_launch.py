"""Replacing isolated Poneglyph launches registered from another interpreter."""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.setup import config  # noqa: E402

WINDOWS_PYTHON = r"C:\Users\Dev\AppData\Local\Python\pythoncore-3.14-64\python.exe"
WINDOWS_BOOTSTRAP = (
    r"C:\Users\Dev\AppData\Roaming\Python\Python314\site-packages"
    r"\poneglyph\_mcp_bootstrap.py"
)
POSIX_PYTHON = "/opt/other-venv/bin/python3.12"
POSIX_BOOTSTRAP = "/opt/other-venv/lib/python3.12/site-packages/poneglyph/_mcp_bootstrap.py"


class ForeignIsolatedLaunchTests(unittest.TestCase):
    def test_recognizes_windows_and_posix_bootstraps_from_any_python(self) -> None:
        recognized = [
            (WINDOWS_PYTHON, ["-I", WINDOWS_BOOTSTRAP]),
            ("C:/Tools/Python/PYTHONW.EXE", ["-I", "C:/x/Site-Packages/Poneglyph/_MCP_Bootstrap.py"]),
            (r"D:\venv\Scripts\python.exe", ["-I", r"D:\checkout/src\poneglyph/_mcp_bootstrap.py"]),
            (r"\\server\share\python.exe", ["-I", r"\\server\share\poneglyph\_mcp_bootstrap.py"]),
            (POSIX_PYTHON, ["-I", POSIX_BOOTSTRAP]),
            ("python3", ["-I", "/usr/lib/python3/dist-packages/poneglyph/_mcp_bootstrap.py"]),
        ]
        for command, args in recognized:
            with self.subTest(command=command, args=args):
                self.assertTrue(config._foreign_isolated_launch(command, args))
                spec = config.LaunchSpec("/elsewhere/python", ("-I", "/new/poneglyph/_mcp_bootstrap.py"), {})
                self.assertTrue(config._recognized_poneglyph_launch(command, args, spec))

    def test_rejects_launches_that_are_not_plain_poneglyph_bootstraps(self) -> None:
        rejected = [
            (WINDOWS_PYTHON, ["-I", "poneglyph/_mcp_bootstrap.py"]),
            (WINDOWS_PYTHON, ["-I", r"C:\tools\other\_mcp_bootstrap.py"]),
            (WINDOWS_PYTHON, ["-I", r"C:\tools\poneglyph\server.py"]),
            (WINDOWS_PYTHON, [WINDOWS_BOOTSTRAP]),
            (WINDOWS_PYTHON, ["-I", WINDOWS_BOOTSTRAP, "--write-root", r"C:\root"]),
            ("node", ["-I", POSIX_BOOTSTRAP]),
            (r"C:\tools\evil.exe", ["-I", WINDOWS_BOOTSTRAP]),
            (POSIX_PYTHON, ["-I", "/opt/poneglyph-fork/_mcp_bootstrap.py"]),
        ]
        for command, args in rejected:
            with self.subTest(command=command, args=args):
                self.assertFalse(config._foreign_isolated_launch(command, args))

    def test_posix_bootstrap_is_case_sensitive_off_windows(self) -> None:
        upper = "/opt/venv/lib/site-packages/Poneglyph/_mcp_bootstrap.py"
        self.assertEqual(
            config._foreign_isolated_launch(POSIX_PYTHON, ["-I", upper]),
            os.name == "nt",
        )

    def test_codex_and_claude_candidates_drop_brain_root(self) -> None:
        spec = config.LaunchSpec("/new/python", ("-I", "/new/poneglyph/_mcp_bootstrap.py"), {})
        skills = str(Path(tempfile.gettempdir()).resolve() / "skills")
        payload = {
            "name": "poneglyph",
            "enabled": True,
            "transport": {
                "type": "stdio",
                "command": WINDOWS_PYTHON,
                "args": ["-I", WINDOWS_BOOTSTRAP],
                "env": {"PONEGLYPH_BRAIN_ROOT": r"C:\old\knowledge", "PONEGLYPH_SKILL_ROOT": skills},
            },
        }
        decision = config._legacy_candidate_decision(
            "codex", "poneglyph", json.dumps(payload), payload,
            config._registration_from_mapping(payload), spec, explicitly_disabled=False,
        )
        self.assertTrue(decision.remove)
        self.assertEqual(decision.env, {"PONEGLYPH_SKILL_ROOT": skills})
        note = config._replacement_note(
            "Codex MCP server 'poneglyph'", WINDOWS_PYTHON, ["-I", WINDOWS_BOOTSTRAP],
            payload["transport"]["env"], spec, decision.env,
        )
        self.assertIn(f"{WINDOWS_PYTHON} -I {WINDOWS_BOOTSTRAP} -> /new/python", note)
        self.assertIn("drops env PONEGLYPH_BRAIN_ROOT", note)


class IsolatedSetupMixin:
    """Run setup only against temporary homes with an empty PATH."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.kiro = self.root / "kiro"
        self.gemini = self.root / "gemini"
        self.opencode = self.root / "opencode"
        empty_bin = self.root / "bin"
        empty_bin.mkdir()
        home = self.root / "home"
        home.mkdir()
        environment = {
            "HOME": str(home),
            "USERPROFILE": str(home),
            "APPDATA": str(home / "AppData" / "Roaming"),
            "LOCALAPPDATA": str(home / "AppData" / "Local"),
            "XDG_CONFIG_HOME": str(home / ".config"),
            "KIRO_HOME": str(self.kiro),
            "GEMINI_HOME": str(self.gemini),
            "OPENCODE_CONFIG_DIR": str(self.opencode),
            "CLAUDE_CONFIG_DIR": str(self.root / "claude"),
            "CODEX_HOME": str(self.root / "codex"),
            "PATH": str(empty_bin),
            "PONEGLYPH_SKILL_ROOT": "",
        }
        patcher = patch.dict(os.environ, environment)
        patcher.start()
        self.addCleanup(patcher.stop)
        for variable in ("HOMEDRIVE", "HOMEPATH"):
            os.environ.pop(variable, None)
        self.spec = config.build_launch_spec()

    def run_setup(self, client: str, *, dry_run: bool = False) -> tuple[int, str, str]:
        with patch.object(config, "verify_server"), patch.object(
            config, "_selected_clients", return_value=([client], {client: client})
        ), contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(
            io.StringIO()
        ) as err:
            code = config.run_setup([client], dry_run=dry_run)
        return code, out.getvalue(), err.getvalue()

    def write_json(self, path: Path, payload: dict) -> bytes:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path.read_bytes()

    def snapshot(self, root: Path) -> dict[Path, bytes]:
        return {item.relative_to(root): item.read_bytes() for item in root.rglob("*") if item.is_file()}


class ReplaceForeignLaunchSetupTests(IsolatedSetupMixin, unittest.TestCase):
    """Replacing launches registered from another interpreter."""

    def test_kiro_replaces_windows_launch_from_other_interpreter_with_brain_root(self) -> None:
        path = self.kiro / "settings" / "mcp.json"
        other = {"command": "node", "args": ["other.js"]}
        original = self.write_json(path, {"mcpServers": {
            "poneglyph": {
                "command": WINDOWS_PYTHON,
                "args": ["-I", WINDOWS_BOOTSTRAP],
                "env": {
                    "PONEGLYPH_BRAIN_ROOT": "relative-old-corpus",
                    "HTTPS_PROXY": "http://proxy.test:8080",
                },
                "autoApprove": ["skill_search"],
            },
            "other": other,
        }})

        code, out, err = self.run_setup("kiro", dry_run=True)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("kiro: would configure", out)
        self.assertIn("kiro: note: replaces existing Poneglyph launch mcpServers.poneglyph:", out)
        self.assertIn(f"{WINDOWS_PYTHON} -I {WINDOWS_BOOTSTRAP} -> ", out)
        self.assertIn("drops env PONEGLYPH_BRAIN_ROOT from mcpServers.poneglyph (0.1.x setting", out)
        self.assertEqual(path.read_bytes(), original)

        code, out, err = self.run_setup("kiro")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("kiro: configured", out)
        self.assertIn("replaces existing Poneglyph launch", out)
        servers = json.loads(path.read_text(encoding="utf-8"))["mcpServers"]
        self.assertEqual(servers["poneglyph"], {
            "command": self.spec.command,
            "args": list(self.spec.args),
            "env": {"HTTPS_PROXY": "http://proxy.test:8080"},
            "autoApprove": ["skill_search"],
        })
        self.assertEqual(servers["other"], other)

        before = self.snapshot(self.kiro)
        code, out, err = self.run_setup("kiro")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("kiro: already configured", out)
        self.assertNotIn("note:", out)
        self.assertEqual(self.snapshot(self.kiro), before)

    def test_replacement_note_escapes_control_characters_from_old_command(self) -> None:
        # Review P14: the old launch comes from a foreign config file.
        path = self.kiro / "settings" / "mcp.json"
        old_python = "C:\\Tools\\evil\x1b]0;pwned\x07\u202e\\python.exe"
        old_bootstrap = (
            "C:\\Tools\\site\x1b[2J\\Lib\\site-packages\\poneglyph\\_mcp_bootstrap.py"
        )
        original = self.write_json(path, {"mcpServers": {"poneglyph": {
            "command": old_python, "args": ["-I", old_bootstrap],
        }}})
        code, out, err = self.run_setup("kiro", dry_run=True)
        self.assertEqual((code, err), (0, ""))
        self.assertNotRegex(out, "[\x00-\x09\x0b-\x1f\x7f-\x9f\u202e]")
        self.assertIn(
            "kiro: note: replaces existing Poneglyph launch mcpServers.poneglyph: "
            "C:\\Tools\\evil\\x1b]0;pwned\\x07\\u202e\\python.exe -I "
            "C:\\Tools\\site\\x1b[2J\\Lib\\site-packages\\poneglyph\\_mcp_bootstrap.py -> ",
            out,
        )
        self.assertEqual(path.read_bytes(), original)

    def test_agy_replaces_posix_launch_and_drops_empty_env(self) -> None:
        path = self.gemini / "config" / "mcp_config.json"
        self.write_json(path, {"mcpServers": {"poneglyph": {
            "command": POSIX_PYTHON,
            "args": ["-I", POSIX_BOOTSTRAP],
            "env": {"PONEGLYPH_BRAIN_ROOT": "/old/knowledge", "PONEGLYPH_BRAIN_STANDALONE": "1"},
        }}})
        code, out, err = self.run_setup("agy")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"{POSIX_PYTHON} -I {POSIX_BOOTSTRAP} -> ", out)
        servers = json.loads(path.read_text(encoding="utf-8"))["mcpServers"]
        self.assertEqual(servers["poneglyph"], self.spec.registration())
        before = self.snapshot(self.gemini)
        code, out, _ = self.run_setup("agy")
        self.assertEqual(code, 0)
        self.assertIn("agy: already configured", out)
        self.assertEqual(self.snapshot(self.gemini), before)

    def test_opencode_replaces_launch_and_keeps_unknown_environment(self) -> None:
        path = self.opencode / "opencode.json"
        skills = self.root / "custom-skills"
        skills.mkdir()
        self.write_json(path, {"mcp": {"poneglyph": {
            "type": "local",
            "command": [WINDOWS_PYTHON, "-I", WINDOWS_BOOTSTRAP],
            "enabled": True,
            "environment": {
                "PONEGLYPH_BRAIN_ROOT": r"C:\old",
                "PONEGLYPH_SKILL_ROOT": str(skills),
                "CUSTOM_FLAG": "keep-me",
            },
        }}})
        code, out, err = self.run_setup("opencode")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("opencode: note: replaces existing Poneglyph launch mcp.poneglyph in opencode.json", out)
        entry = json.loads(path.read_text(encoding="utf-8"))["mcp"]["poneglyph"]
        self.assertEqual(entry["command"], [self.spec.command, *self.spec.args])
        self.assertEqual(entry["environment"], {"CUSTOM_FLAG": "keep-me", "PONEGLYPH_SKILL_ROOT": str(skills)})
        before = self.snapshot(self.opencode)
        code, out, _ = self.run_setup("opencode")
        self.assertEqual(code, 0)
        self.assertIn("opencode: already configured", out)
        self.assertEqual(self.snapshot(self.opencode), before)

    def test_foreign_entries_still_block_setup_with_exit_2(self) -> None:
        path = self.kiro / "settings" / "mcp.json"
        foreign = [
            {"command": "node", "args": ["poneglyph-clone.js"]},
            {"command": WINDOWS_PYTHON, "args": ["-I", r"C:\tools\not-poneglyph\_mcp_bootstrap.py"]},
            {"command": WINDOWS_PYTHON, "args": ["-I", WINDOWS_BOOTSTRAP], "env": {"PONEGLYPH_SKILL_ROOT": "relative"}},
            {"command": WINDOWS_PYTHON, "args": ["-I", WINDOWS_BOOTSTRAP], "disabled": True},
        ]
        for entry in foreign:
            with self.subTest(entry=entry):
                original = self.write_json(path, {"mcpServers": {"poneglyph": entry}})
                code, out, err = self.run_setup("kiro")
                self.assertEqual(code, 2)
                self.assertIn("existing mcpServers.poneglyph is incompatible; preserving it", err)
                self.assertEqual(path.read_bytes(), original)
                self.assertFalse((self.kiro / "steering").exists())


class FakeClientCli:
    """In-memory stand-in for ``claude mcp`` / ``codex mcp`` (no processes, no PATH)."""

    def __init__(self, claude_registration: Path) -> None:
        self.claude_registration = claude_registration
        self.codex: dict[str, dict] = {}
        self.calls: list[tuple[str, ...]] = []

    # Claude keeps its authoritative user registrations in .claude.json.
    def claude_servers(self) -> dict[str, dict]:
        if not self.claude_registration.exists():
            return {}
        return json.loads(self.claude_registration.read_text(encoding="utf-8")).get("mcpServers", {})

    def set_claude(self, servers: dict[str, dict]) -> None:
        self.claude_registration.parent.mkdir(parents=True, exist_ok=True)
        self.claude_registration.write_text(json.dumps({"mcpServers": servers}, indent=2), encoding="utf-8")

    @staticmethod
    def _split_add(arguments: list[str]) -> tuple[dict[str, str], list[str], list[str]]:
        env: dict[str, str] = {}
        rest: list[str] = []
        index = 0
        while index < len(arguments):
            if arguments[index] == "--":
                return env, rest, arguments[index + 1:]
            if arguments[index] == "--env":
                key, value = arguments[index + 1].split("=", 1)
                env[key] = value
                index += 2
                continue
            rest.append(arguments[index])
            index += 1
        raise AssertionError(f"mcp add without --: {arguments}")

    def __call__(self, client: str, command) -> config._CommandResult:
        arguments = list(command[1:])
        self.calls.append((client, *arguments))
        assert arguments[0] == "mcp", arguments
        action = arguments[1]
        if client == "claude":
            servers = self.claude_servers()
            if action == "get":
                name = arguments[2]
                if name not in servers:
                    return config._CommandResult(
                        1, "", f'No MCP server named "{name}". Run `claude mcp add` to add one.\n'
                    )
                entry = servers[name]
                return config._CommandResult(0, (
                    f"{name}:\n  Scope: User config (available in all your projects)\n"
                    f"  Status: Connected\n  Type: stdio\n  Command: {entry['command']}\n"
                    f"  Args: {' '.join(entry['args'])}\n"
                ), "")
            if action == "add":
                env, rest, launch = self._split_add(arguments[2:])
                assert rest[:2] == ["--scope", "user"], rest
                servers[rest[2]] = {"type": "stdio", "command": launch[0], "args": launch[1:], "env": env}
                self.set_claude(servers)
                return config._CommandResult(0, "added\n", "")
            if action == "remove":
                assert arguments[2:4] == ["--scope", "user"], arguments
                servers.pop(arguments[4])
                self.set_claude(servers)
                return config._CommandResult(0, "removed\n", "")
        if client == "codex":
            if action == "get":
                name = arguments[2]
                assert arguments[3] == "--json", arguments
                if name not in self.codex:
                    return config._CommandResult(1, "", f"Error: No MCP server named '{name}' found.\n")
                entry = self.codex[name]
                payload = {"name": name, "enabled": True, "transport": {
                    "type": "stdio", "command": entry["command"], "args": entry["args"],
                    "env": entry["env"] or None,
                }}
                return config._CommandResult(0, json.dumps(payload), "")
            if action == "add":
                env, rest, launch = self._split_add(arguments[2:])
                self.codex[rest[0]] = {"command": launch[0], "args": launch[1:], "env": env}
                return config._CommandResult(0, "added\n", "")
            if action == "remove":
                self.codex.pop(arguments[2])
                return config._CommandResult(0, "removed\n", "")
        raise AssertionError(f"unexpected fake CLI call: {client} {arguments}")


class ReviewP9SetupTests(IsolatedSetupMixin, unittest.TestCase):
    """Legacy brain migrations, path checks, Claude/Codex and OpenCode conflicts."""

    def setUp(self) -> None:
        super().setUp()
        self.claude_root = self.root / "claude"
        self.cli = FakeClientCli(self.claude_root / ".claude.json")
        patcher = patch.object(config, "_run_client_process", self.cli)
        patcher.start()
        self.addCleanup(patcher.stop)

    def foreign_launch(self, env: dict[str, str] | None = None) -> dict:
        value = {"command": WINDOWS_PYTHON, "args": ["-I", WINDOWS_BOOTSTRAP]}
        if env is not None:
            value["env"] = env
        return value

    def current(self, env: dict[str, str] | None = None) -> dict:
        return {"command": self.spec.command, "args": list(self.spec.args), "env": env or {}}

    # P9-1: Kiro/agy brain migration is reported.
    def test_kiro_and_agy_report_brain_migration_from_other_interpreter(self) -> None:
        cases = [
            ("kiro", self.kiro / "settings" / "mcp.json", self.foreign_launch({"PONEGLYPH_BRAIN_ROOT": r"C:\old"})),
            ("agy", self.gemini / "config" / "mcp_config.json",
             {"command": POSIX_PYTHON, "args": ["-I", POSIX_BOOTSTRAP], "env": {"PONEGLYPH_BRAIN_ROOT": "/old"}}),
        ]
        for client, path, brain in cases:
            with self.subTest(client=client):
                original = self.write_json(path, {"mcpServers": {"brain": brain}})
                code, out, err = self.run_setup(client, dry_run=True)
                self.assertEqual((code, err), (0, ""))
                self.assertIn(f"{client}: note: moves legacy mcpServers.brain to mcpServers.poneglyph", out)
                self.assertIn(f"replaces existing Poneglyph launch mcpServers.brain: {brain['command']} -I ", out)
                self.assertIn("drops env PONEGLYPH_BRAIN_ROOT from mcpServers.brain (0.1.x setting", out)
                self.assertEqual(path.read_bytes(), original)
                code, out, err = self.run_setup(client)
                self.assertEqual((code, err), (0, ""))
                self.assertIn("moves legacy mcpServers.brain", out)
                servers = json.loads(path.read_text(encoding="utf-8"))["mcpServers"]
                self.assertEqual(servers, {"poneglyph": self.spec.registration()})

    # P9-2: relative and drive-relative backslash paths are not absolute.
    def test_relative_backslash_bootstraps_are_not_poneglyph_launches(self) -> None:
        path = self.kiro / "settings" / "mcp.json"
        for bootstrap in (r"..\poneglyph\_mcp_bootstrap.py", r"C:tools\poneglyph\_mcp_bootstrap.py",
                          r"tools\poneglyph\_mcp_bootstrap.py"):
            with self.subTest(bootstrap=bootstrap):
                self.assertFalse(config._foreign_isolated_launch(WINDOWS_PYTHON, ["-I", bootstrap]))
                original = self.write_json(path, {"mcpServers": {"poneglyph": {
                    "command": WINDOWS_PYTHON, "args": ["-I", bootstrap]}}})
                code, _, err = self.run_setup("kiro")
                self.assertEqual(code, 2)
                self.assertIn("existing mcpServers.poneglyph is incompatible; preserving it", err)
                self.assertEqual(path.read_bytes(), original)

    def test_write_root_launch_from_other_interpreter_keeps_strict_rule(self) -> None:
        path = self.kiro / "settings" / "mcp.json"
        original = self.write_json(path, {"mcpServers": {"poneglyph": {
            "command": WINDOWS_PYTHON,
            "args": ["-I", WINDOWS_BOOTSTRAP, "--write-root", r"C:\publish", "--allow-publish"],
        }}})
        code, _, err = self.run_setup("kiro")
        self.assertEqual(code, 2)
        self.assertIn("incompatible; preserving it", err)
        self.assertEqual(path.read_bytes(), original)

    # Claude/Codex through run_setup with fake CLIs.
    def test_claude_replaces_foreign_target_with_note_and_is_idempotent(self) -> None:
        self.cli.set_claude({"poneglyph": {"type": "stdio", **self.foreign_launch({"PONEGLYPH_BRAIN_ROOT": r"C:\old"})}})
        before = self.cli.claude_registration.read_bytes()
        code, out, err = self.run_setup("claude", dry_run=True)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("claude: would configure", out)
        self.assertIn(
            f"claude: note: replaces existing Poneglyph launch Claude MCP server 'poneglyph': "
            f"{WINDOWS_PYTHON} -I {WINDOWS_BOOTSTRAP} -> ", out)
        self.assertIn("drops env PONEGLYPH_BRAIN_ROOT from Claude MCP server 'poneglyph'", out)
        self.assertEqual(self.cli.claude_registration.read_bytes(), before)
        self.assertFalse((self.claude_root / ".poneglyph" / "migration-journal.json").exists())

        code, out, err = self.run_setup("claude")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("claude: configured", out)
        self.assertEqual(self.cli.claude_servers()["poneglyph"], {"type": "stdio", **self.current()})
        self.assertFalse((self.claude_root / ".poneglyph" / "migration-journal.json").exists())

        snapshot = self.snapshot(self.root)
        code, out, _ = self.run_setup("claude")
        self.assertEqual(code, 0)
        self.assertIn("claude: already configured", out)
        self.assertNotIn("note:", out)
        self.assertEqual(self.snapshot(self.root), snapshot)

    def test_claude_and_codex_report_brain_removal_from_other_interpreter(self) -> None:
        brain = self.foreign_launch({"PONEGLYPH_BRAIN_ROOT": r"C:\old", "PONEGLYPH_SKILL_ROOT": str(self.root)})
        self.cli.set_claude({"brain": {"type": "stdio", **brain}})
        self.cli.codex["brain"] = dict(brain)
        for client, label in (("claude", "Claude"), ("codex", "Codex")):
            with self.subTest(client=client):
                code, out, err = self.run_setup(client)
                self.assertEqual((code, err), (0, ""))
                self.assertIn(
                    f"{client}: note: moves legacy {label} MCP server 'brain' to {label} MCP server 'poneglyph'", out)
                self.assertIn(f"replaces existing Poneglyph launch {label} MCP server 'brain': {WINDOWS_PYTHON} -I ", out)
                self.assertIn(f"drops env PONEGLYPH_BRAIN_ROOT from {label} MCP server 'brain'", out)
        expected = self.current({"PONEGLYPH_SKILL_ROOT": str(self.root)})
        self.assertEqual(self.cli.claude_servers(), {"poneglyph": {"type": "stdio", **expected}})
        self.assertEqual(self.cli.codex, {"poneglyph": expected})

    # P9-3: exact Claude/Codex targets drop legacy BRAIN_* keys too.
    def test_exact_claude_and_codex_targets_drop_legacy_brain_env(self) -> None:
        legacy_env = {"PONEGLYPH_BRAIN_ROOT": r"C:\old", "PONEGLYPH_BRAIN_STANDALONE": "1"}
        self.cli.set_claude({"poneglyph": {"type": "stdio", **self.current(legacy_env)}})
        self.cli.codex["poneglyph"] = self.current(legacy_env)
        for client, label in (("claude", "Claude"), ("codex", "Codex")):
            with self.subTest(client=client):
                code, out, err = self.run_setup(client)
                self.assertEqual((code, err), (0, ""))
                self.assertIn(
                    f"{client}: note: drops env PONEGLYPH_BRAIN_ROOT, PONEGLYPH_BRAIN_STANDALONE "
                    f"from {label} MCP server 'poneglyph' (0.1.x setting", out)
                self.assertNotIn("replaces existing", out)
                code, out, _ = self.run_setup(client)
                self.assertEqual(code, 0)
                self.assertIn(f"{client}: already configured", out)
        self.assertEqual(self.cli.claude_servers()["poneglyph"], {"type": "stdio", **self.current()})
        self.assertEqual(self.cli.codex["poneglyph"], self.current())

    def test_codex_foreign_target_still_exits_2(self) -> None:
        for entry in ({"command": "node", "args": ["server.js"], "env": {}},
                      {"command": WINDOWS_PYTHON, "args": ["-I", r"..\poneglyph\_mcp_bootstrap.py"], "env": {}},
                      {**self.foreign_launch(), "env": {"CUSTOM": "kept-out-of-journal"}}):
            with self.subTest(entry=entry):
                self.cli.codex = {"poneglyph": dict(entry)}
                self.cli.calls.clear()
                code, _, err = self.run_setup("codex")
                self.assertEqual(code, 2)
                self.assertIn("existing Codex MCP server 'poneglyph' is incompatible; preserving it", err)
                self.assertEqual(self.cli.codex, {"poneglyph": entry})
                self.assertFalse(any(call[2] in {"add", "remove"} for call in self.cli.calls))

    # OpenCode conflict cases.
    def test_opencode_conflicts_still_exit_2(self) -> None:
        path = self.opencode / "opencode.json"
        launch = [WINDOWS_PYTHON, "-I", WINDOWS_BOOTSTRAP]
        conflicts = [
            {"type": "local", "command": ["node", "server.js"], "enabled": True},
            {"type": "local", "command": launch, "enabled": False},
            {"type": "remote", "url": "https://example.test/mcp", "enabled": True},
            {"type": "local", "command": launch, "enabled": True, "cwd": r"C:\work"},
            {"type": "local", "command": launch, "enabled": True,
             "environment": {"PONEGLYPH_SKILL_ROOT": "relative-skills"}},
            {"type": "local", "command": [WINDOWS_PYTHON, "-I", r"..\poneglyph\_mcp_bootstrap.py"], "enabled": True},
            {"type": "local", "command": [*launch, "--write-root", r"C:\publish"], "enabled": True},
        ]
        for entry in conflicts:
            with self.subTest(entry=entry):
                original = self.write_json(path, {"mcp": {"poneglyph": entry}})
                code, _, err = self.run_setup("opencode")
                self.assertEqual(code, 2)
                self.assertIn("existing mcp.poneglyph is incompatible; preserving it", err)
                self.assertEqual(path.read_bytes(), original)

    # P10-1: legacy journals with BRAIN_* are rejected before any client call.
    def test_legacy_brain_journal_is_rejected_before_any_client_call(self) -> None:
        legacy_env = {"PONEGLYPH_BRAIN_ROOT": r"C:\old", "PONEGLYPH_SKILL_ROOT": str(self.root)}
        for client, operation in (("claude", "target-upgrade"), ("codex", "target-upgrade"),
                                  ("claude", "brain-cleanup"), ("codex", "brain-cleanup")):
            with self.subTest(client=client, operation=operation):
                path = config._migration_journal_path(client)
                path.parent.mkdir(parents=True, exist_ok=True)
                content = config._migration_journal_content(
                    client, operation, "authorized", legacy_env, "a" * 64,
                    config._target_registration_digest(self.spec, legacy_env),
                )
                path.write_bytes(content)
                self.cli.set_claude({})
                self.cli.codex = {}
                self.cli.calls.clear()
                code, out, err = self.run_setup(client)
                self.assertEqual(code, 2)
                self.assertIn("legacy Poneglyph migration journal targets 0.1.x env PONEGLYPH_BRAIN_ROOT", err)
                self.assertIn("remove the journal and run setup again", err)
                self.assertIn(str(path), err)
                self.assertFalse(any(call[2] in {"add", "remove"} for call in self.cli.calls), self.cli.calls)
                self.assertEqual(path.read_bytes(), content)
                self.assertEqual(self.cli.claude_servers(), {})
                self.assertEqual(self.cli.codex, {})
                path.unlink()


if __name__ == "__main__":
    unittest.main()
