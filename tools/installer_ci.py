#!/usr/bin/env python3
"""Installer check for CI and local use (standard library only, Windows, macOS, Linux).

In a throwaway HOME with a few agent folders and an existing foreign skill file:

1. record a hash of the tree;
2. install from this checkout with tools/install.py;
3. run find, search and open with the installed program;
4. check each written poneglyph/SKILL.md: frontmatter is valid, and the program
   path named in it runs;
5. install again: nothing outside the program folder changes, the skill files stay
   the same, and the program still runs;
6. uninstall and compare the tree with the start;
7. run the installer unit tests.

    python tools/installer_ci.py [--keep]

No AI agent and no login are involved. The real HOME is never used.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "tools" / "install.py"
WINDOWS = os.name == "nt"

FOREIGN_SKILL = "---\nname: other-skill\ndescription: A skill that was there before.\n---\n\nOther skill.\n"


def log(message: str) -> None:
    # A Windows console may use a code page such as cp1252; never crash on a character it cannot show.
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    print(message.encode(encoding, "backslashreplace").decode(encoding, "replace"), flush=True)


def tree(root: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for base, dirs, files in os.walk(root):
        for name in dirs + files:
            path = Path(base) / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                result[rel] = "link:" + os.readlink(path)
            elif path.is_dir():
                result[rel] = "dir"
            else:
                result[rel] = "file:" + hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def diff(before: dict[str, str], after: dict[str, str], ignore_prefix: str | None = None) -> list[str]:
    lines = []
    for key in sorted(set(before) | set(after)):
        if ignore_prefix and (key == ignore_prefix or key.startswith(ignore_prefix + "/")):
            continue
        if before.get(key) != after.get(key):
            lines.append(f"  {key}: {before.get(key, 'missing')} -> {after.get(key, 'missing')}")
    return lines


class Check:
    def __init__(self) -> None:
        self.failures: list[str] = []

    def ok(self, condition: bool, message: str) -> bool:
        log(("PASS " if condition else "FAIL ") + message)
        if not condition:
            self.failures.append(message)
        return condition


def run(command: list[str], env: dict[str, str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(command, env=env, cwd=None if cwd is None else str(cwd),
                          capture_output=True, timeout=600)


def launcher_command(launcher: Path, args: list[str]) -> list[str] | str:
    if WINDOWS:
        return subprocess.list2cmdline([str(launcher), *args])
    return [str(launcher), *args]


def run_launcher(launcher: Path, args: list[str], env: dict[str, str]) -> subprocess.CompletedProcess:
    command = launcher_command(launcher, args)
    return subprocess.run(command, env=env, capture_output=True, timeout=300, shell=isinstance(command, str))


def frontmatter(text: str) -> tuple[dict[str, str], list[str]]:
    """Minimal frontmatter reader plus a YAML validity check for plain scalars."""
    lines = text.splitlines()
    problems: list[str] = []
    fields: dict[str, str] = {}
    if not lines or lines[0].strip() != "---":
        return fields, ["no frontmatter"]
    closed = False
    for number, line in enumerate(lines[1:], start=2):
        if line.strip() in ("---", "..."):
            closed = True
            break
        key, sep, raw = line.partition(":")
        if not sep:
            problems.append(f"line {number}: not a key/value line")
            continue
        raw = raw.strip()
        if raw.startswith('"'):
            try:
                value = json.loads(raw)
            except ValueError:
                problems.append(f"line {number}: invalid double-quoted scalar")
                continue
            fields[key.strip()] = value
            continue
        if raw.startswith("'"):
            fields[key.strip()] = raw.strip("'")
            continue
        if ": " in raw or raw.endswith(":"):
            problems.append(f"line {number}: unquoted ': ' in plain scalar {key.strip()}")
        if " #" in raw:
            problems.append(f"line {number}: unquoted ' #' in plain scalar {key.strip()}")
        fields[key.strip()] = raw
    if not closed:
        problems.append("frontmatter not closed")
    try:
        import yaml  # optional; the stdlib check above does not need it
    except ImportError:
        pass
    else:
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        try:
            data = yaml.safe_load("\n".join(lines[1:end])) if end else None
            if not isinstance(data, dict):
                problems.append("PyYAML did not read a mapping")
        except Exception as error:  # yaml.YAMLError
            problems.append("PyYAML: " + str(error).splitlines()[0])
    return fields, problems


def command_from_skill(text: str) -> str | None:
    match = re.search(r'^    (.+?) find "', text, re.MULTILINE)
    return match.group(1) if match else None


def split_command(text: str) -> list[str]:
    if WINDOWS:
        text = text.strip()
        if text.startswith('"') and text.endswith('"'):
            return [text[1:-1]]
        return [text]
    return shlex.split(text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--keep", action="store_true", help="keep the throwaway HOME")
    parser.add_argument("--skip-unit-tests", action="store_true")
    args = parser.parse_args(argv)
    check = Check()
    base = Path(tempfile.mkdtemp(prefix="poneglyph-installer-ci-"))
    home = base / "Jürgen Müller & Co"  # umlaut, space and ampersand in the path must work too
    try:
        for folder in (".grok", ".claude/skills/other-skill", ".agents"):
            (home / folder).mkdir(parents=True, exist_ok=True)
        (home / ".grok" / "config.toml").write_text('model = "x"\n', encoding="utf-8")
        (home / ".claude" / "skills" / "other-skill" / "SKILL.md").write_text(FOREIGN_SKILL, encoding="utf-8")
        (home / ".claude" / "CLAUDE.md").write_text("Be nice.\n", encoding="utf-8")
        (home / ".agents" / "AGENTS.md").write_text("Rules.\n", encoding="utf-8")

        env = {
            "HOME": str(home),
            "USERPROFILE": str(home),
            "PATH": os.environ.get("PATH", ""),
        }
        if WINDOWS:
            local = home / "AppData" / "Local"
            local.mkdir(parents=True)
            env["LOCALAPPDATA"] = str(local)
            for name in ("SYSTEMROOT", "SYSTEMDRIVE", "COMSPEC", "TEMP", "TMP", "PATHEXT"):
                if name in os.environ:
                    env[name] = os.environ[name]
            program = local / "Poneglyph"
        elif sys.platform == "darwin":
            program = home / "Library" / "Application Support" / "Poneglyph"
        else:
            env["XDG_DATA_HOME"] = str(home / ".local" / "share")
            env["XDG_CONFIG_HOME"] = str(home / ".config")
            env["XDG_STATE_HOME"] = str(home / ".local" / "state")
            program = home / ".local" / "share" / "poneglyph"
        launcher = program / "bin" / ("poneglyph.cmd" if WINDOWS else "poneglyph")
        program_rel = program.relative_to(home).as_posix()
        log(f"HOME {home}")
        log(f"program folder {program}")

        start = tree(home)

        install = [sys.executable, str(INSTALLER), "--source", str(ROOT)]
        done = run(install, env)
        log(done.stdout.decode("utf-8", "replace").strip())
        check.ok(done.returncode == 0, "install from the checkout" + (
            "" if done.returncode == 0 else ": " + done.stderr.decode("utf-8", "replace").strip()))
        check.ok(launcher.is_file(), f"launcher exists: {launcher}")

        search = run_launcher(launcher, ["search", "password hashing", "--limit", "3"], env)
        check.ok(search.returncode == 0 and b"library/store-and-verify-passwords" in search.stdout,
                 "installed program: search")
        check.ok((program / "state" / "index.json").is_file(), "the skill index was built during the install")
        found = run_launcher(launcher, ["find", "store passwords safely"], env)
        check.ok(found.returncode == 0 and b"library/store-and-verify-passwords" in found.stdout
                 and b"# Store and verify passwords" in found.stdout, "installed program: find prints the skill")
        opened = run_launcher(launcher, ["open", "library/store-and-verify-passwords"], env)
        check.ok(opened.returncode == 0 and b"Store and verify passwords" in opened.stdout,
                 "installed program: open")

        skills = [home / agent / "skills" / "poneglyph" / "SKILL.md" for agent in (".grok", ".claude", ".agents")]
        for skill in skills:
            if not check.ok(skill.is_file(), f"skill file written: {skill.relative_to(home).as_posix()}"):
                continue
            text = skill.read_text(encoding="utf-8")
            fields, problems = frontmatter(text)
            check.ok(not problems and fields.get("name") == "poneglyph" and bool(fields.get("description")),
                     f"frontmatter valid: {skill.relative_to(home).as_posix()}" + (f" ({'; '.join(problems)})" if problems else ""))
            command = command_from_skill(text)
            if not check.ok(command is not None, "skill file names the program"):
                continue
            parts = split_command(command)
            named = Path(parts[0])
            same = named == launcher or (named.exists() and launcher.exists() and os.path.samefile(named, launcher))
            check.ok(same, f"skill file names the installed launcher: {command}")
            if WINDOWS:
                called = subprocess.run(subprocess.list2cmdline([parts[0], "--version"]), shell=True, env=env,
                                        capture_output=True, timeout=120)
            else:
                called = subprocess.run([*parts, "--version"], env=env, capture_output=True, timeout=120)
            check.ok(called.returncode == 0, "program path from the skill file runs --version")

        after_first = tree(home)
        done = run(install, env)
        check.ok(done.returncode == 0, "second install (update)")
        after_second = tree(home)
        changes = diff(after_first, after_second, ignore_prefix=program_rel)
        check.ok(not changes, "second install changes nothing outside the program folder"
                 + ("\n" + "\n".join(changes) if changes else ""))
        for skill in skills:
            rel = skill.relative_to(home).as_posix()
            check.ok(after_first.get(rel) == after_second.get(rel), f"second install keeps {rel}")
        versions = [p for p in (program / "versions").iterdir() if p.is_dir()] if (program / "versions").is_dir() else []
        check.ok(len(versions) == 1, f"one program version kept after the update ({len(versions)})")
        search = run_launcher(launcher, ["search", "password hashing", "--limit", "1"], env)
        check.ok(search.returncode == 0, "program runs after the second install")

        removed = run_launcher(launcher, ["uninstall"], env)
        log(removed.stdout.decode("utf-8", "replace").strip())
        check.ok(removed.returncode == 0, "uninstall" + (
            "" if removed.returncode == 0 else ": " + removed.stderr.decode("utf-8", "replace").strip()))
        end = tree(home)
        changes = diff(start, end)
        check.ok(not changes, "tree after uninstall equals the start" + ("\n" + "\n".join(changes) if changes else ""))

        if not args.skip_unit_tests:
            unit_env = dict(os.environ)
            unit_env["PYTHONPATH"] = str(ROOT / "src")
            unit = subprocess.run([sys.executable, "-m", "unittest", "tests.test_installer", "-v"], cwd=str(ROOT),
                                  env=unit_env, capture_output=True, timeout=1200)
            output = unit.stderr.decode("utf-8", "replace")
            log(output.strip().splitlines()[-1] if output.strip() else "")
            check.ok(unit.returncode == 0, "installer unit tests" + ("" if unit.returncode == 0 else "\n" + output[-4000:]))
    finally:
        if args.keep:
            log(f"kept {base}")
        else:
            shutil.rmtree(base, ignore_errors=True)

    if check.failures:
        log(f"{len(check.failures)} check(s) failed")
        return 1
    log("all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
