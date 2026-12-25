"""Fresh install as a new user: clone, virtualenv, pip install, first search and open, MCP handshake.

The test needs git and network access (pip downloads the build backend and the MCP client SDK)
and takes about a minute, so it only runs when the environment variable CI is set (as on
GitHub Actions) or PONEGLYPH_FRESH_INSTALL=1. PONEGLYPH_SKIP_FRESH_INSTALL=1 always skips it.
Outside CI, a failed download skips the test; in CI it fails it. Set
PONEGLYPH_FRESH_INSTALL_REPORT=<file> to write the step timings as JSON.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT = 900


def _truthy(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() not in ("", "0", "false", "no")


IN_CI = _truthy("CI")
ENABLED = (IN_CI or _truthy("PONEGLYPH_FRESH_INSTALL")) and not _truthy("PONEGLYPH_SKIP_FRESH_INSTALL")

MCP_CLIENT = '''
import asyncio, json, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def field(obj, *names):
    return next(getattr(obj, n) for n in names if hasattr(obj, n))


async def main():
    config = json.loads(sys.argv[1])
    params = StdioServerParameters(command=config["command"], args=config["args"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            tools = await session.list_tools()
            result = await session.call_tool("skill_search", {"query": "password hashing", "limit": 3})
            payload = json.loads(result.content[0].text)
            print(json.dumps({
                "protocol": field(init, "protocol_version", "protocolVersion"),
                "server": field(field(init, "server_info", "serverInfo"), "name"),
                "tools": sorted(t.name for t in tools.tools),
                "is_error": field(result, "is_error", "isError"),
                "top": [s["id"] for s in payload["skills"]],
            }))


asyncio.run(main())
'''


@unittest.skipUnless(ENABLED, "fresh-install test runs in CI or with PONEGLYPH_FRESH_INSTALL=1")
class FreshInstallTest(unittest.TestCase):
    def setUp(self) -> None:
        if shutil.which("git") is None:
            self.skipTest("git is not installed")
        if not (ROOT / ".git").exists():
            self.skipTest("not a git checkout")
        self.tmp = Path(tempfile.mkdtemp(prefix="pg-fresh-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        home = self.tmp / "home"
        home.mkdir()
        # A new user: no Poneglyph settings, no PYTHONPATH, an empty home directory.
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith("PONEGLYPH") and k not in ("PYTHONPATH", "XDG_CONFIG_HOME", "XDG_STATE_HOME")}
        self.env.update(HOME=str(home), USERPROFILE=str(home), PYTHONIOENCODING="utf-8")
        self.steps: list = []
        self.start = time.monotonic()

    def run_step(self, name: str, command: list, *, network: bool = False) -> subprocess.CompletedProcess:
        began = time.monotonic()
        result = subprocess.run([str(c) for c in command], capture_output=True, env=self.env,
                                cwd=str(self.tmp), timeout=TIMEOUT)
        self.steps.append({"step": name, "seconds": round(time.monotonic() - began, 2),
                           "elapsed": round(time.monotonic() - self.start, 2), "rc": result.returncode})
        if result.returncode != 0:
            detail = result.stderr.decode("utf-8", "replace")[-2000:]
            if network and not IN_CI:
                self.skipTest(f"{name} failed, probably offline: {detail}")
            self.fail(f"{name} failed with exit code {result.returncode}: {detail}")
        return result

    def test_clone_install_search_open_and_mcp(self):
        repo = self.tmp / "repo"
        self.run_step("git clone", ["git", "clone", "--quiet", "--no-hardlinks", ROOT, repo])
        venv = self.tmp / "venv"
        self.run_step("venv", [sys.executable, "-m", "venv", venv])
        scripts = venv / ("Scripts" if os.name == "nt" else "bin")
        python = scripts / ("python.exe" if os.name == "nt" else "python")
        cli = scripts / ("poneglyph.exe" if os.name == "nt" else "poneglyph")
        self.run_step("pip install", [python, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", repo],
                      network=True)

        found = self.run_step("search", [cli, "search", "password hashing", "--limit", "3", "--json"])
        first_answer = self.steps[-1]["elapsed"]
        hits = json.loads(found.stdout.decode("utf-8"))["results"]
        self.assertEqual(hits[0]["key"], "library/store-and-verify-passwords")
        self.assertNotIn(str(ROOT), hits[0]["path"])  # served from the new install, not this checkout

        opened = self.run_step("open", [cli, "open", hits[0]["key"], "--raw"])
        self.assertEqual(opened.stdout, Path(hits[0]["path"]).read_bytes())

        text = self.run_step("search (text)", [cli, "search", "retry with backoff"])
        self.assertIn(b"library/design-backoff-and-timeouts", text.stdout)

        printed = self.run_step("setup --print-config", [cli, "setup", "--print-config"])
        clients = json.loads(printed.stdout.decode("utf-8"))["clients"]
        generic = next(c for c in clients if c["client"] == "generic")["config"]["mcpServers"]["poneglyph"]

        self.run_step("pip install mcp", [python, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                                          "mcp"], network=True)
        client = self.tmp / "mcp_client.py"
        client.write_text(MCP_CLIENT, encoding="utf-8")
        handshake = self.run_step("mcp handshake", [python, client, json.dumps(generic)])
        report = json.loads(handshake.stdout.decode("utf-8").strip().splitlines()[-1])
        self.assertEqual(report["server"], "poneglyph")
        self.assertEqual(report["tools"], ["skill_find", "skill_list", "skill_open", "skill_search"])
        self.assertFalse(report["is_error"])
        self.assertEqual(report["top"][0], "store-and-verify-passwords")

        summary = {"platform": sys.platform, "python": sys.version.split()[0],
                   "first_answer_seconds": first_answer,
                   "total_seconds": round(time.monotonic() - self.start, 2), "steps": self.steps}
        print("\nfresh install: " + json.dumps(summary), file=sys.stderr)
        target = os.environ.get("PONEGLYPH_FRESH_INSTALL_REPORT", "").strip()
        if target:
            Path(target).write_text(json.dumps(summary, indent=1), encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
