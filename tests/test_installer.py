"""Tests for tools/install.py and "poneglyph uninstall".

Every test uses its own temporary HOME and XDG folders; nothing touches the real home.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path, PurePosixPath
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "tools" / "install.py"

_spec = importlib.util.spec_from_file_location("poneglyph_installer_under_test", INSTALLER)
installer = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(installer)

POSIX = os.name != "nt"


def snapshot(root: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        rel = str(path.relative_to(root))
        if path.is_symlink():
            result[rel] = "link:" + os.readlink(path)
        elif path.is_dir():
            result[rel] = "dir"
        else:
            result[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def frontmatter_problems(text: str) -> list[str]:
    """Stdlib check of simple frontmatter: a plain (unquoted) scalar must not contain ': ' or ' #'.

    Such a scalar makes a YAML parser fail with "mapping values are not allowed here"
    or silently cut the value at the comment.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ["no frontmatter"]
    problems: list[str] = []
    for number, line in enumerate(lines[1:], start=2):
        if line.strip() in ("---", "..."):
            break
        key, sep, raw = line.partition(":")
        if not sep or not key.strip() or key.startswith((" ", "-")):
            continue
        raw = raw.strip()
        if not raw or raw[0] in "'\"|>[":
            if raw.startswith('"'):
                try:
                    json.loads(raw)
                except ValueError:
                    problems.append(f"line {number}: invalid double-quoted scalar")
            continue
        if ": " in raw or raw.endswith(":"):
            problems.append(f"line {number}: unquoted ': ' in plain scalar {key.strip()}")
        if " #" in raw:
            problems.append(f"line {number}: unquoted ' #' in plain scalar {key.strip()}")
    else:
        problems.append("frontmatter not closed")
    return problems


class InstallerTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="poneglyph-installer-test-"))
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(self.home),
            "USERPROFILE": str(self.home),
            "XDG_DATA_HOME": str(self.home / ".local" / "share"),
            "XDG_CONFIG_HOME": str(self.home / ".config"),
            "XDG_STATE_HOME": str(self.home / ".local" / "state"),
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        }
        if os.name == "nt":
            self.env["LOCALAPPDATA"] = str(self.home / "AppData" / "Local")
            self.program = self.home / "AppData" / "Local" / "Poneglyph"
        elif sys.platform == "darwin":
            self.program = self.home / "Library" / "Application Support" / "Poneglyph"
        else:
            self.program = self.home / ".local" / "share" / "poneglyph"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_installer(self, *args: str, script: Path = INSTALLER, extra_env: dict | None = None,
                      stdin: bool = False) -> subprocess.CompletedProcess:
        env = dict(self.env)
        env.update(extra_env or {})
        if stdin:
            return subprocess.run([sys.executable, "-"], input=script.read_bytes(), capture_output=True,
                                  env=env, cwd=str(self.tmp), timeout=300)
        return subprocess.run([sys.executable, str(script), *args], capture_output=True, env=env,
                              cwd=str(self.tmp), timeout=300)

    def install(self, *args: str, **kwargs) -> subprocess.CompletedProcess:
        done = self.run_installer("--source", str(ROOT), *args, **kwargs)
        self.assertEqual(done.returncode, 0, done.stderr.decode(errors="replace"))
        return done

    def launcher(self) -> Path:
        return self.program / "bin" / ("poneglyph.cmd" if os.name == "nt" else "poneglyph")

    def launcher_spellings(self) -> list[Path]:
        """The launcher path, plus its resolved form (Windows: long name instead of RUNNER~1)."""
        launcher = self.launcher()
        resolved = launcher.resolve()
        return [launcher] if resolved == launcher else [launcher, resolved]

    def run_program(self, *args: str) -> subprocess.CompletedProcess:
        command = [str(self.launcher()), *args]
        if os.name == "nt":
            # /s keeps the quotes around a launcher path with spaces.
            command = 'cmd.exe /d /s /c "' + subprocess.list2cmdline(command) + '"'
        return subprocess.run(command, capture_output=True, env=dict(self.env), timeout=120)

    def manifest(self) -> dict:
        return json.loads((self.program / "manifest.json").read_text(encoding="utf-8"))

    def agent(self, name: str) -> Path:
        path = self.home / name
        path.mkdir(parents=True, exist_ok=True)
        return path


class TestInstall(InstallerTestCase):
    def test_install_writes_one_skill_file_per_detected_agent_and_uninstall_restores(self) -> None:
        grok = self.agent(".grok")
        (grok / "config.toml").write_text("model = 'x'\n", encoding="utf-8")
        claude = self.agent(".claude")
        (claude / "skills" / "other").mkdir(parents=True)
        (claude / "skills" / "other" / "SKILL.md").write_text("other\n", encoding="utf-8")
        (claude / "CLAUDE.md").write_text("rules\n", encoding="utf-8")
        before = snapshot(self.home)

        self.install()
        for folder in (grok / "skills", claude / "skills"):
            skill = folder / "poneglyph" / "SKILL.md"
            self.assertTrue(skill.is_file(), skill)
            text = skill.read_text(encoding="utf-8")
            self.assertTrue(any(installer.shell_command(item) in text for item in self.launcher_spellings()), text)
            self.assertIn("find", text)
            self.assertIn("never permission", text)
        self.assertEqual((grok / "config.toml").read_text(encoding="utf-8"), "model = 'x'\n")
        self.assertEqual((claude / "CLAUDE.md").read_text(encoding="utf-8"), "rules\n")
        manifest = self.manifest()
        self.assertEqual(len(manifest["files"]), 2)
        self.assertTrue(all(len(entry["sha256"]) == 64 for entry in manifest["files"]))

        search = self.run_program("search", "password hashing", "--limit", "1")
        self.assertEqual(search.returncode, 0, search.stderr.decode(errors="replace"))
        self.assertTrue((self.program / "state" / "index.json").is_file())
        self.assertFalse((self.home / ".local" / "state").exists())

        removed = self.run_program("uninstall")
        self.assertEqual(removed.returncode, 0, removed.stderr.decode(errors="replace"))
        self.assertEqual(snapshot(self.home), before)

    def test_uninstall_works_when_home_is_reached_through_a_symlink(self) -> None:
        if not POSIX:
            self.skipTest("symlinks")
        real = self.tmp / "real"
        real.mkdir()
        link = self.tmp / "link"
        os.symlink(real, link)
        home = link / "home"
        (home / ".grok").mkdir(parents=True)
        self.home = home
        self.env["HOME"] = str(home)
        self.env["USERPROFILE"] = str(home)
        self.env["XDG_DATA_HOME"] = str(home / ".local" / "share")
        self.env["XDG_CONFIG_HOME"] = str(home / ".config")
        self.env["XDG_STATE_HOME"] = str(home / ".local" / "state")
        if sys.platform == "darwin":
            self.program = home / "Library" / "Application Support" / "Poneglyph"
        else:
            self.program = home / ".local" / "share" / "poneglyph"
        before = snapshot(home)
        self.install()
        self.assertTrue(self.launcher().exists())
        removed = self.run_program("uninstall")
        self.assertEqual(removed.returncode, 0, removed.stderr.decode(errors="replace"))
        self.assertEqual(snapshot(home), before)

    def test_home_with_umlaut_space_and_ampersand(self) -> None:
        special = self.tmp / "Jürgen Müller & Co"
        self.home.rename(special)
        self.home = special
        for key in list(self.env):
            self.env[key] = self.env[key].replace(str(self.tmp / "home"), str(special))
        if os.name == "nt":
            self.program = special / "AppData" / "Local" / "Poneglyph"
        elif sys.platform == "darwin":
            self.program = special / "Library" / "Application Support" / "Poneglyph"
        else:
            self.program = special / ".local" / "share" / "poneglyph"
        self.agent(".grok")
        before = snapshot(special)
        self.install()
        version = self.run_program("--version")
        self.assertEqual(version.returncode, 0, version.stderr.decode(errors="replace"))
        search = self.run_program("search", "password hashing", "--limit", "1")
        self.assertEqual(search.returncode, 0, search.stderr.decode(errors="replace"))
        skill = special / ".grok" / "skills" / "poneglyph" / "SKILL.md"
        text = skill.read_text(encoding="utf-8")
        self.assertTrue(any(installer.shell_command(item) in text for item in self.launcher_spellings()), text)
        if os.name == "nt":
            stored = (self.program / "bin" / "runtime.txt").read_text(encoding="utf-8").strip()
            self.assertFalse(os.path.isabs(stored), stored)
            self.assertTrue(stored.isascii(), stored)
        self.install()
        again = self.run_program("--version")
        self.assertEqual(again.returncode, 0, again.stderr.decode(errors="replace"))
        removed = self.run_program("uninstall")
        self.assertEqual(removed.returncode, 0, removed.stderr.decode(errors="replace"))
        self.assertEqual(snapshot(special), before)

    def test_codex_folder_gets_the_shared_agents_skill_folder(self) -> None:
        self.agent(".codex")
        self.install()
        self.assertTrue((self.home / ".agents" / "skills" / "poneglyph" / "SKILL.md").is_file())
        self.assertFalse((self.home / ".codex" / "skills").exists())
        self.assertEqual(self.run_program("uninstall").returncode, 0)
        self.assertFalse((self.home / ".agents").exists())

    def test_no_agents_detected_installs_program_only_and_explains_agent_option(self) -> None:
        done = self.install()
        out = done.stdout.decode()
        self.assertIn("--agent", out)
        self.assertTrue(self.launcher().exists())
        self.assertEqual(self.manifest()["files"], [])
        for name in (".agents", ".claude", ".grok", ".cursor", ".gemini"):
            self.assertFalse((self.home / name).exists(), name)
        again = self.run_installer("--source", str(ROOT), "--agent", "gemini")
        self.assertEqual(again.returncode, 0, again.stderr.decode())
        self.assertTrue((self.home / ".gemini" / "skills" / "poneglyph" / "SKILL.md").is_file())

    def test_standalone_via_stdin_downloads_the_source(self) -> None:
        self.agent(".grok")
        archive = self.tmp / "source.zip"
        shutil.make_archive(str(archive.with_suffix("")), "zip", root_dir=ROOT.parent,
                            base_dir=ROOT.name)
        # Use the local ZIP through --source, but run the script itself from stdin like "curl | python3".
        env = dict(self.env)
        done = subprocess.run([sys.executable, "-", "--source", str(archive)], input=INSTALLER.read_bytes(),
                              capture_output=True, env=env, cwd=str(self.tmp), timeout=300)
        self.assertEqual(done.returncode, 0, done.stderr.decode(errors="replace"))
        self.assertTrue((self.home / ".grok" / "skills" / "poneglyph" / "SKILL.md").is_file())
        self.assertEqual(self.run_program("--version").returncode, 0)

    def test_install_builds_the_index_and_find_lists_skills(self) -> None:
        self.agent(".claude")
        done = self.install()
        self.assertTrue((self.program / "state" / "index.json").is_file())
        report = done.stdout.decode("utf-8", "replace")
        self.assertIn("with /permissions: Bash(", report)  # said, never done: no agent file but the skill changes
        self.assertIn(" find *) and Bash(", report)
        self.assertIn(" open *)", report)
        self.assertEqual([p.name for p in (self.home / ".claude").iterdir()], ["skills"])
        found = self.run_program("find", "export a csv for excel")
        self.assertEqual(found.returncode, 0, found.stderr)
        listed = found.stdout.decode("utf-8")
        self.assertIn("\n- export-csv-safely  (", listed.replace("\r\n", "\n"))
        # The hint names the installed program, not a name that may not be on the PATH.
        self.assertTrue(any(f"Read the one that fits: {installer.shell_command(path)} open NAME" in listed
                            for path in self.launcher_spellings()), listed)
        opened = self.run_program("open", "export-csv-safely")
        self.assertEqual(opened.returncode, 0, opened.stderr)
        self.assertIn("# Export CSV safely", opened.stdout.decode("utf-8"))

    def test_a_failed_index_build_is_only_a_note(self) -> None:
        with mock.patch.object(installer, "run_program", side_effect=OSError("no index today")):
            self.assertIn("no index today", installer.build_index(self.program))

    def test_codex_needs_a_line_in_its_rules(self) -> None:
        """Codex shows its model no descriptions of skills. Said, never done."""
        codex = self.agent(".codex")
        env = dict(self.env)
        hint = installer.codex_hint(env)
        rules = codex / "AGENTS.md"
        self.assertTrue(str(rules) in hint or str(rules.resolve()) in hint, hint)  # Windows: RUNNER~1 or the long name
        self.assertIn("the skill `poneglyph`", hint)
        (codex / "AGENTS.md").write_text("Use tabs.\n", encoding="utf-8")
        self.assertIn(installer.CODEX_LINE, self.install().stdout.decode("utf-8", "replace"))
        self.assertEqual((codex / "AGENTS.md").read_text(encoding="utf-8"), "Use tabs.\n")
        (codex / "AGENTS.md").write_text(f"Use tabs.\n{installer.CODEX_LINE}\n", encoding="utf-8")
        self.assertEqual(installer.codex_hint(env), "")
        self.assertEqual(installer.codex_hint({**env, "CODEX_HOME": str(self.home / "none")}), "")

    def test_no_permission_hint_without_claude(self) -> None:
        self.agent(".grok")
        self.assertNotIn(b"/permissions", self.install().stdout)

    def test_rerun_updates_and_keeps_the_replaced_version_for_running_agents(self) -> None:
        self.agent(".grok")
        self.install()
        first = self.manifest()
        replaced = (self.program / "versions" / "current").read_text(encoding="utf-8").strip()
        done = self.install()
        self.assertIn("Updated", done.stdout.decode())
        current = (self.program / "versions" / "current").read_text(encoding="utf-8").strip()
        self.assertNotEqual(current, replaced)
        self.assertEqual({p.name for p in (self.program / "versions").iterdir() if p.is_dir()}, {current, replaced})
        self.assertEqual(len(self.manifest()["files"]), len(first["files"]))
        self.assertIn("(unchanged)", done.stdout.decode())
        self.assertEqual(self.run_program("--version").returncode, 0)

    def test_replaced_versions_stay_for_a_week_and_leftovers_go(self) -> None:
        versions = installer.versions_dir(self.program)
        for name, replaced_days_ago in (("1", 8), ("2", 6), ("3", 5), ("4", 1), ("5", 0), ("6-leftover", None), ("7-new", None)):
            mark = versions / name / ".complete"
            mark.parent.mkdir(parents=True)
            mark.write_text("", encoding="utf-8")
            if replaced_days_ago is not None:
                installer.retire_version(self.program, name)
                then = time.time() - replaced_days_ago * 86400
                os.utime(mark, (then, then))
        (versions / "0-incomplete").mkdir()
        installer.clean_versions(self.program, "7-new")
        self.assertEqual(sorted(p.name for p in versions.iterdir()), ["3", "4", "5", "7-new"])

    def test_a_registered_mcp_server_survives_an_update(self) -> None:
        self.agent(".grok")
        config = self.home / ".claude.json"
        old = {"mcpServers": {"poneglyph": {"command": sys.executable, "args": ["-I", str(self.tmp / "old" / "poneglyph" / "_mcp_bootstrap.py")]}}}
        config.write_text(json.dumps(old), encoding="utf-8")
        report = self.install().stdout.decode("utf-8", "replace")
        self.assertIn("the MCP configuration of claude starts another copy of Poneglyph", report)  # said, never done
        self.assertEqual(json.loads(config.read_text(encoding="utf-8")), old)

        printed = json.loads(self.run_program("setup", "--print-config", "generic").stdout)
        command = [printed["launch"]["command"], *printed["launch"]["args"]]
        config.write_text(json.dumps(printed["clients"][0]["config"]), encoding="utf-8")
        messages = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                        "protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}},
                    {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                     "params": {"name": "skill_find", "arguments": {"query": "csv export excel"}}}]

        def start() -> subprocess.Popen:
            server = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      env=dict(self.env), cwd=str(self.tmp))
            server.stdin.write((json.dumps(messages[0]) + "\n").encode())
            server.stdin.flush()
            self.assertEqual(json.loads(server.stdout.readline())["id"], 1)
            return server

        running = start()  # an agent session that is open while the program is updated
        try:
            self.assertNotIn("starts another copy", self.install().stdout.decode("utf-8", "replace"))
        except BaseException:
            running.kill()
            running.communicate()
            raise
        for label, server in (("started before the update", running), ("started after the update", start())):
            with self.subTest(label):
                out, err = server.communicate((json.dumps(messages[1]) + "\n").encode(), timeout=120)
                self.assertEqual(server.returncode, 0, err.decode(errors="replace"))
                answer = json.loads(out)["result"]
                self.assertFalse(answer["isError"], answer)
                found = json.loads(answer["content"][0]["text"])
                self.assertIn("export-csv-safely", [skill["id"] for skill in found["skills"]])
        self.assertEqual(json.loads(self.run_program("setup", "--status", "--client", "claude", "--json").stdout)["clients"][0]["this_copy"], True)

    def test_interrupted_update_keeps_old_version_working(self) -> None:
        self.agent(".grok")
        self.install()
        current = (self.program / "versions" / "current").read_text(encoding="utf-8")
        for stage in ("after-stage", "after-switch"):
            done = self.run_installer("--source", str(ROOT),
                                      extra_env={"PONEGLYPH_INSTALL_TEST_INTERRUPT": stage})
            self.assertNotEqual(done.returncode, 0, stage)
            search = self.run_program("search", "password hashing", "--limit", "1")
            self.assertEqual(search.returncode, 0, stage + ": " + search.stderr.decode(errors="replace"))
        self.assertEqual((self.program / "versions" / "current").read_text(encoding="utf-8"), current)
        self.install()  # a later run cleans up leftovers and keeps the version that was active until now
        latest = (self.program / "versions" / "current").read_text(encoding="utf-8").strip()
        self.assertEqual({p.name for p in (self.program / "versions").iterdir() if p.is_dir()}, {current.strip(), latest})

    def test_foreign_skill_file_aborts_with_nothing_changed(self) -> None:
        grok = self.agent(".grok")
        self.agent(".claude")
        foreign = grok / "skills" / "poneglyph" / "SKILL.md"
        foreign.parent.mkdir(parents=True)
        foreign.write_text("---\nname: poneglyph\n---\nmine\n", encoding="utf-8")
        before = snapshot(self.home)
        done = self.run_installer("--source", str(ROOT))
        self.assertNotEqual(done.returncode, 0)
        message = done.stderr.decode()
        self.assertTrue(
            str(foreign) in message or str(foreign.resolve()) in message,
            message,
        )
        self.assertEqual(snapshot(self.home), before)
        self.assertFalse(self.program.exists())

    def test_unchanged_skill_file_written_by_setup_is_replaced(self) -> None:
        sys.path.insert(0, str(ROOT / "src"))
        from poneglyph.setup import config
        claude = self.agent(".claude")
        target = claude / "skills" / "poneglyph" / "SKILL.md"
        target.parent.mkdir(parents=True)
        # Bytes, so Windows does not turn the line ends into CRLF.
        old = config._COMMAND_SKILL.encode("utf-8")
        target.write_bytes(old + b"\nMy note.\n")
        before = snapshot(self.home)
        done = self.run_installer("--source", str(ROOT))
        self.assertNotEqual(done.returncode, 0)  # changed by the user: nothing is touched
        self.assertEqual(snapshot(self.home), before)
        target.write_bytes(old)
        done = self.install()
        self.assertIn("written by an earlier 'poneglyph setup'", done.stdout.decode())
        self.assertIn(target.read_bytes(), [installer.render_skill(item) for item in self.launcher_spellings()])
        self.assertEqual(self.run_program("uninstall").returncode, 0)
        self.assertFalse(target.exists())

    def test_symlinked_skill_folder_is_followed_and_restored(self) -> None:
        if not POSIX:
            self.skipTest("symlinks")
        grok = self.agent(".grok")
        shared = self.tmp / "shared-skills"
        shared.mkdir()
        (shared / "keep.md").write_text("k\n", encoding="utf-8")
        os.symlink(shared, grok / "skills")
        before = snapshot(self.home)
        self.install()
        self.assertTrue((shared / "poneglyph" / "SKILL.md").is_file())
        self.assertTrue((grok / "skills").is_symlink())
        self.assertEqual(self.run_program("uninstall").returncode, 0)
        self.assertEqual(snapshot(self.home), before)
        self.assertTrue((grok / "skills").is_symlink())

    def test_user_changed_skill_file_is_kept_on_update_and_uninstall(self) -> None:
        grok = self.agent(".grok")
        self.install()
        skill = grok / "skills" / "poneglyph" / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\nMy note.\n", encoding="utf-8")
        done = self.install()
        self.assertIn("changed after installation", done.stdout.decode())
        self.assertTrue(skill.read_text(encoding="utf-8").endswith("My note.\n"))
        removed = self.run_program("uninstall")
        self.assertEqual(removed.returncode, 0, removed.stderr.decode())
        self.assertIn("kept", removed.stdout.decode())
        self.assertTrue(skill.is_file())
        self.assertFalse(self.program.exists())

    def test_paths_with_spaces_are_quoted(self) -> None:
        spaced = self.tmp / "home with spaces"
        self.home.rename(spaced)
        self.home = spaced
        for key in list(self.env):
            self.env[key] = self.env[key].replace(str(self.tmp / "home"), str(spaced))
        if os.name == "nt":
            self.program = spaced / "AppData" / "Local" / "Poneglyph"
        elif sys.platform == "darwin":
            self.program = spaced / "Library" / "Application Support" / "Poneglyph"
        else:
            self.program = spaced / ".local" / "share" / "poneglyph"
        self.agent(".grok")
        self.install()
        text = (spaced / ".grok" / "skills" / "poneglyph" / "SKILL.md").read_text(encoding="utf-8")
        candidates = [installer.shell_command(item) for item in self.launcher_spellings()]
        self.assertTrue(all(item.startswith(("'", '"')) for item in candidates), candidates)
        self.assertTrue(any(item + " find" in text for item in candidates), text)
        search = self.run_program("search", "password hashing", "--limit", "1")
        self.assertEqual(search.returncode, 0, search.stderr.decode(errors="replace"))
        self.assertEqual(self.run_program("uninstall").returncode, 0)

    def test_missing_venv_module_falls_back_to_this_python(self) -> None:
        self.agent(".grok")
        blocker = self.tmp / "blocker"
        blocker.mkdir()
        (blocker / "venv.py").write_text("raise ImportError('no venv')\n", encoding="utf-8")
        done = self.run_installer("--source", str(ROOT), extra_env={"PYTHONPATH": str(blocker)})
        self.assertEqual(done.returncode, 0, done.stderr.decode(errors="replace"))
        self.assertIn("virtual environment could not be created", done.stdout.decode())
        versions = [p for p in (self.program / "versions").iterdir() if p.is_dir()]
        self.assertFalse((versions[0] / "venv").exists())
        self.assertEqual(self.run_program("search", "password hashing", "--limit", "1").returncode, 0)

    def test_tampered_manifest_is_rejected(self) -> None:
        grok = self.agent(".grok")
        self.install()
        victim = self.home / ".bashrc"
        victim.write_text("keep me\n", encoding="utf-8")
        manifest = self.manifest()
        manifest["files"].append({"path": str(victim), "sha256": hashlib.sha256(b"keep me\n").hexdigest()})
        (self.program / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        removed = self.run_program("uninstall")
        self.assertNotEqual(removed.returncode, 0)
        self.assertIn("outside the agent skill folders", removed.stderr.decode())
        self.assertTrue(victim.is_file())
        self.assertTrue((grok / "skills" / "poneglyph" / "SKILL.md").is_file())
        self.assertTrue(self.program.is_dir())
        done = self.run_installer("--source", str(ROOT), "--uninstall")
        self.assertNotEqual(done.returncode, 0)
        self.assertTrue(victim.is_file())

    def test_unmanaged_program_folder_is_not_removed(self) -> None:
        self.program.mkdir(parents=True)
        (self.program / "something.txt").write_text("pipx\n", encoding="utf-8")
        done = self.run_installer("--uninstall")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("pipx", done.stderr.decode())
        self.assertTrue((self.program / "something.txt").is_file())

    def test_other_files_in_the_program_folder_stay(self) -> None:
        """An older tool kept its data in the same folder: install, update and removal leave it alone."""
        self.agent(".grok")
        run = self.program / "expansion-runs" / "20260801"
        run.mkdir(parents=True)
        (run / "draft.json").write_text("{}\n", encoding="utf-8")
        (self.program / "knowledge-ai").mkdir()
        (self.program / "\u0141\u00f3d\u017a").mkdir()  # cp1252 does not have the first letter
        self.env["PYTHONIOENCODING"] = "cp1252"
        before = snapshot(self.home)
        note = "already held other files (expansion-runs, knowledge-ai, "
        self.assertIn(note, self.install().stdout.decode("cp1252"))
        self.assertNotIn(note, self.install().stdout.decode("cp1252"))
        self.assertEqual(self.run_program("--version").returncode, 0)
        removed = self.run_program("uninstall")
        self.assertEqual(removed.returncode, 0, removed.stderr.decode("utf-8", "replace"))
        # The launcher starts Python with -I, so here the system decides the encoding: the letter comes as it is or escaped.
        self.assertRegex(removed.stdout.decode("utf-8", "replace"),
                         r"not from this installer: expansion-runs, knowledge-ai, (\\u0141|\u0141)")
        self.assertEqual(snapshot(self.home), before)

    def test_a_name_the_installer_needs_is_never_taken_over(self) -> None:
        (self.program / "bin").mkdir(parents=True)
        (self.program / "bin" / "own-tool").write_text("mine\n", encoding="utf-8")
        before = snapshot(self.home)
        done = self.run_installer("--source", str(ROOT))
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("already contains bin", done.stderr.decode())
        self.assertEqual(snapshot(self.home), before)

    def test_an_installation_in_its_own_folder_only_works_on_itself(self) -> None:
        """PONEGLYPH_HOME is set for the installation only; later shells start the program without it."""
        self.agent(".claude")
        self.agent(".agents")
        self.install("--agent", "claude")
        usual_program, usual = self.program, snapshot(self.program)
        usual_skill = self.home / ".claude" / "skills" / "poneglyph" / "SKILL.md"
        own = self.tmp / "own folder"
        self.install("--agent", "agents", extra_env={"PONEGLYPH_HOME": str(own)})
        self.program = own
        skill = self.home / ".agents" / "skills" / "poneglyph" / "SKILL.md"

        # setup knows the skill file of its own installation
        package = next((own / "versions").glob("*/poneglyph"))
        code = ("import sys; sys.path.insert(0, sys.argv[1]); from poneglyph.setup.config import _written_by_installer; "
                "from pathlib import Path; print(_written_by_installer(Path(sys.argv[2])))")
        known = subprocess.run([sys.executable, "-B", "-c", code, str(package.parent), str(skill)], capture_output=True,
                               env=self.env, timeout=60)
        self.assertEqual(known.stdout.decode().strip(), "True", known.stderr.decode(errors="replace"))

        removed = self.run_program("uninstall")
        self.assertEqual(removed.returncode, 0, removed.stderr.decode(errors="replace"))
        self.assertFalse(own.exists())
        self.assertFalse(skill.exists())
        self.assertTrue(usual_skill.is_file())
        self.assertEqual(snapshot(usual_program), usual)

    def test_a_folder_that_cannot_be_written_gets_a_message_instead_of_a_traceback(self) -> None:
        (self.tmp / "file.txt").write_text("mine\n", encoding="utf-8")
        done = self.run_installer("--source", str(ROOT), extra_env={"PONEGLYPH_HOME": str(self.tmp / "file.txt" / "x")})
        error = done.stderr.decode(errors="replace")
        self.assertEqual(done.returncode, 1, error)
        self.assertNotIn("Traceback", error)
        self.assertIn("file.txt", error)
        self.assertIn("run the same command again", error)

    @unittest.skipUnless(os.name == "nt", "only Windows refuses to replace or remove a read-only file")
    def test_read_only_skill_file_stops_with_a_message_and_a_repeated_run_finishes(self) -> None:
        skill = self.agent(".grok") / "skills" / "poneglyph" / "SKILL.md"
        self.install()
        manifest = self.manifest()
        skill.write_bytes(skill.read_bytes() + b"text of an older version\n")
        manifest["files"][0]["sha256"] = installer.sha256_file(skill)
        (self.program / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        skill.chmod(0o444)
        try:
            update = self.run_installer("--source", str(ROOT))
            self.assertEqual(sorted(item.name for item in skill.parent.iterdir()), ["SKILL.md"])
            removal = self.run_program("uninstall")
            self.assertTrue(self.program.is_dir())
        finally:
            skill.chmod(0o644)
        for done in (update, removal):
            error = done.stderr.decode(errors="replace")
            self.assertEqual(done.returncode, 1, error)
            self.assertNotIn("Traceback", error)
            self.assertIn("run the same command again", error)
        self.assertEqual(self.run_program("uninstall").returncode, 0)
        self.assertFalse(skill.exists())
        self.assertFalse(self.program.exists())

    def test_checkout_uninstall_explains_other_installers(self) -> None:
        env = dict(self.env, PYTHONPATH=str(ROOT / "src"))
        done = subprocess.run([sys.executable, "-m", "poneglyph", "uninstall"], capture_output=True, env=env,
                              cwd=str(ROOT), timeout=60)
        self.assertEqual(done.returncode, 1)
        self.assertIn("pipx", done.stderr.decode())

    def test_user_source_list_is_kept_on_uninstall(self) -> None:
        self.install()
        state = self.program / "state"
        state.mkdir(exist_ok=True)
        (state / "sources.local.json").write_text("[]\n", encoding="utf-8")
        removed = self.run_program("uninstall")
        self.assertEqual(removed.returncode, 0, removed.stderr.decode())
        self.assertEqual((self.home / ".config" / "poneglyph" / "sources.local.json").read_text(encoding="utf-8"), "[]\n")


class TestPlatformPaths(unittest.TestCase):
    def test_program_dir_per_platform(self) -> None:
        home = os.path.abspath(os.sep + "users" + os.sep + "someone")
        env = {"HOME": home, "USERPROFILE": home}
        self.assertEqual(installer.program_dir(env, "linux"), Path(home) / ".local" / "share" / "poneglyph")
        self.assertEqual(installer.program_dir(dict(env, XDG_DATA_HOME=os.path.join(home, "data")), "linux"),
                         Path(home) / "data" / "poneglyph")
        self.assertEqual(installer.program_dir(env, "macos"),
                         Path(home) / "Library" / "Application Support" / "Poneglyph")
        self.assertEqual(installer.program_dir(env, "windows"),
                         Path(home) / "AppData" / "Local" / "Poneglyph")

    def test_launcher_and_quoting(self) -> None:
        root = Path("prog")
        self.assertEqual(installer.launcher_path(root, "windows").name, "poneglyph.cmd")
        self.assertEqual(installer.launcher_path(root, "linux").name, "poneglyph")
        self.assertEqual(installer.quote_command("/home/a b/poneglyph", "linux"), "'/home/a b/poneglyph'")
        self.assertEqual(installer.quote_command("/home/ab/poneglyph", "linux"), "/home/ab/poneglyph")
        self.assertEqual(installer.quote_command("/home/a'b/poneglyph", "linux"), "'/home/a'\\''b/poneglyph'")
        self.assertEqual(installer.quote_command("C:\\Users\\a b\\poneglyph.cmd", "windows"),
                         '"C:\\Users\\a b\\poneglyph.cmd"')
        windows_command = Path("C:/Users/a b/Poneglyph/bin/poneglyph.cmd")
        windows_skill = installer.render_skill(windows_command, "windows").decode()
        self.assertIn('    "C:/Users/a b/Poneglyph/bin/poneglyph.cmd" find "', windows_skill)
        self.assertIn("cmd.exe needs it in double quotes", windows_skill)
        self.assertNotIn("cmd.exe", installer.render_skill(PurePosixPath("/p/bin/poneglyph"), "linux").decode())

    def test_windows_paths_survive_git_bash(self) -> None:
        # An unquoted backslash path loses its backslashes in Git Bash, which Claude Code uses on Windows.
        command = installer.shell_command("C:\\Users\\ab\\Poneglyph\\bin\\poneglyph.cmd", "windows")
        self.assertEqual(command, "C:/Users/ab/Poneglyph/bin/poneglyph.cmd")
        self.assertEqual(installer.shell_command("/home/a b/poneglyph", "linux"), "'/home/a b/poneglyph'")

    def test_ref_urls_are_https(self) -> None:
        self.assertEqual(installer.ref_url("main"), "https://github.com/Foreseas/Poneglyph/archive/refs/heads/main.zip")
        self.assertEqual(installer.ref_url("dev"), "https://github.com/Foreseas/Poneglyph/archive/refs/heads/dev.zip")
        self.assertIn("/refs/tags/v1.2.3.zip", installer.ref_url("v1.2.3"))
        self.assertIn("/archive/" + "a" * 40 + ".zip", installer.ref_url("a" * 40))
        for bad in ("../x", "-x", "a b", ""):
            with self.assertRaises(installer.InstallError):
                installer.ref_url(bad)
        with self.assertRaises(installer.InstallError):
            installer.download("http://example.com/x.zip")

    def test_skill_frontmatter(self) -> None:
        text = installer.render_skill(PurePosixPath("/p/bin/poneglyph"), "linux").decode()
        self.assertTrue(text.startswith('---\nname: poneglyph\ndescription: "'))
        self.assertLessEqual(len(installer.SKILL_DESCRIPTION), 1024)
        self.assertIn('/p/bin/poneglyph find "', text)
        self.assertIn("/p/bin/poneglyph open NAME", text)
        self.assertIn("never permission", text)


if __name__ == "__main__":
    unittest.main()


class TestGeneratedFrontmatter(unittest.TestCase):
    def check(self, text: str) -> None:
        self.assertEqual(frontmatter_problems(text), [])
        try:
            import yaml
        except ImportError:
            return
        lines = text.splitlines()
        end = lines.index("---", 1)
        data = yaml.safe_load("\n".join(lines[1:end]))
        self.assertEqual(data["name"], "poneglyph")
        self.assertEqual(data["description"], installer.SKILL_DESCRIPTION)

    def test_installer_skill_frontmatter_is_valid_yaml(self) -> None:
        for platform in ("linux", "macos", "windows"):
            with self.subTest(platform=platform):
                command = Path("C:/Users/a b/Poneglyph/bin/poneglyph.cmd" if platform == "windows"
                               else "/home/a b/.local/share/poneglyph/bin/poneglyph")
                self.check(installer.render_skill(command, platform).decode("utf-8"))

    def test_setup_skill_frontmatter_is_valid_yaml(self) -> None:
        sys.path.insert(0, str(ROOT / "src"))
        from poneglyph.setup import config
        text = config._COMMAND_SKILL
        self.assertEqual(frontmatter_problems(text), [])
        try:
            import yaml
        except ImportError:
            return
        lines = text.splitlines()
        data = yaml.safe_load("\n".join(lines[1:lines.index("---", 1)]))
        self.assertEqual(data["name"], "poneglyph")

    def test_stdlib_check_flags_the_unquoted_colon(self) -> None:
        bad = "---\nname: poneglyph\ndescription: known good method: writing\n---\nbody\n"
        self.assertTrue(frontmatter_problems(bad))


class TestUpdateFromUnquotedSkill(InstallerTestCase):
    """An install made by the earlier installer wrote the description unquoted."""

    def old_content(self, new: bytes | None = None) -> bytes:
        if new is None:
            new = installer.render_skill(self.launcher())
        quoted = json.dumps(installer.SKILL_DESCRIPTION, ensure_ascii=False).encode("utf-8")
        old = new.replace(b"description: " + quoted, b"description: " + installer.SKILL_DESCRIPTION.encode("utf-8"))
        self.assertNotEqual(old, new)
        return old

    def make_old_install(self) -> tuple[Path, bytes]:
        grok = self.agent(".grok")
        self.install()
        skill = grok / "skills" / "poneglyph" / "SKILL.md"
        # Start from the file as installed, so the command path keeps its spelling.
        old = self.old_content(skill.read_bytes())
        skill.write_bytes(old)
        manifest = self.manifest()
        for entry in manifest["files"]:
            entry["sha256"] = hashlib.sha256(old).hexdigest()
            entry["sha256_history"] = []
        (self.program / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return skill, old

    def test_update_replaces_the_installers_old_file_and_uninstall_restores(self) -> None:
        before_install = None
        grok = self.agent(".grok")
        (grok / "config.toml").write_text("model = 'x'\n", encoding="utf-8")
        before_install = snapshot(self.home)
        skill, old = self.make_old_install()
        self.assertTrue(frontmatter_problems(old.decode("utf-8")))
        done = self.install()
        self.assertIn("(updated)", done.stdout.decode())
        new = skill.read_bytes()
        launcher = self.launcher()
        expected = {installer.render_skill(launcher), installer.render_skill(launcher.resolve())}
        self.assertIn(new, expected)
        self.assertEqual(frontmatter_problems(new.decode("utf-8")), [])
        entry = next(e for e in self.manifest()["files"]
                     if os.path.normcase(str(Path(e["path"]).resolve())) == os.path.normcase(str(skill.resolve())))
        self.assertEqual(entry["sha256"], hashlib.sha256(new).hexdigest())
        removed = self.run_program("uninstall")
        self.assertEqual(removed.returncode, 0, removed.stderr.decode())
        self.assertEqual(snapshot(self.home), before_install)

    def test_update_keeps_a_user_edited_old_file(self) -> None:
        skill, old = self.make_old_install()
        edited = old + b"\nMy note.\n"
        skill.write_bytes(edited)
        done = self.install()
        self.assertIn("changed after installation", done.stdout.decode())
        self.assertEqual(skill.read_bytes(), edited)


class TestInstallerCopy(unittest.TestCase):
    def test_packaged_copy_is_identical(self) -> None:
        self.assertEqual(INSTALLER.read_bytes(), (ROOT / "src" / "poneglyph" / "installer.py").read_bytes())
