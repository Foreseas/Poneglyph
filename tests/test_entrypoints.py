"""Entry points an agent or MCP host actually runs: bin/poneglyph and the MCP stdio server.

The MCP check mirrors the compatibility probe of an MCP host: a
newline-delimited JSON-RPC handshake, serverInfo name and a 0.2.x version,
the three required tools with input schemas, skill_list total >= 1 with a
catalog fingerprint, and the anchor skills opened by their exact id.
"""

from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from unittest.mock import patch  # noqa: E402

from index_helpers import IndexTestCase, cli_command, cli_env  # noqa: E402
from poneglyph.mcp.core.stdio import force_utf8_stdio  # noqa: E402

ANCHORS = ("design-websites", "build-responsive-layouts", "polish-web-interfaces")


def _rpc(command: list, messages: list, env: dict | None = None) -> list:
    payload = "".join(json.dumps(m) + "\n" for m in messages)
    done = subprocess.run(command, input=payload, capture_output=True, text=True, encoding="utf-8",
                          timeout=60, env=env, cwd=str(ROOT.parent))
    return [json.loads(line) for line in done.stdout.splitlines() if line.strip()]


class McpStdioTests(unittest.TestCase):
    def probe(self, command: list) -> None:
        env = {k: v for k, v in os.environ.items() if k != "PONEGLYPH_SKILL_ROOT"}
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "probe", "version": "1"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "skill_list", "arguments": {"limit": 1}}},
            *[{"jsonrpc": "2.0", "id": 10 + i, "method": "tools/call",
               "params": {"name": "skill_open", "arguments": {"id": anchor}}} for i, anchor in enumerate(ANCHORS)],
        ]
        responses = {r["id"]: r for r in _rpc(command, messages, env)}
        info = responses[1]["result"]["serverInfo"]
        self.assertEqual(info["name"], "poneglyph")
        self.assertRegex(info["version"], r"\A0\.2\.\d+\Z")
        tools = [t for t in responses[2]["result"]["tools"]]
        self.assertEqual(sorted(t["name"] for t in tools), ["skill_find", "skill_list", "skill_open", "skill_search"])
        self.assertTrue(all(isinstance(t["inputSchema"], dict) for t in tools))
        listing = json.loads(responses[3]["result"]["content"][0]["text"])
        self.assertGreaterEqual(listing["total"], 1)
        self.assertRegex(listing["catalog_fingerprint"], r"\A[0-9a-f]{64}\Z")
        for i, anchor in enumerate(ANCHORS):
            result = responses[10 + i]["result"]
            self.assertFalse(result["isError"], result)
            self.assertEqual(json.loads(result["content"][0]["text"])["id"], anchor)

    def test_python_dash_m_poneglyph_mcp(self):
        env_python = [sys.executable, "-c",
                      "import sys; sys.path.insert(0, sys.argv.pop(1)); import runpy; "
                      "runpy.run_module('poneglyph.mcp', run_name='__main__')", str(ROOT / "src")]
        self.probe(env_python)

    def test_isolated_bootstrap_launch(self):
        self.probe([sys.executable, "-I", str(ROOT / "src" / "poneglyph" / "_mcp_bootstrap.py")])

    @unittest.skipIf(os.name == "nt", "POSIX shell wrapper")
    def test_bin_poneglyph_mcp_wrapper(self):
        self.probe([str(ROOT / "bin" / "poneglyph-mcp")])


class WireBytesTests(unittest.TestCase):
    """The bytes on stdout are the same on every platform: UTF-8 and a plain LF, never CRLF."""

    def test_force_utf8_stdio_switches_off_newline_translation(self):
        # a stream configured the way Windows opens a console: cp1252 and "\\n" -> "\\r\\n"
        raw = io.BytesIO()
        fake_out = io.TextIOWrapper(raw, encoding="cp1252", newline="\r\n")
        fake_in = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
        with patch.object(sys, "stdout", fake_out), patch.object(sys, "stdin", fake_in):
            force_utf8_stdio()
            sys.stdout.write("caf\u00e9 \u65e5\u672c\n")
            sys.stdout.flush()
        self.assertEqual(raw.getvalue(), "caf\u00e9 \u65e5\u672c\n".encode("utf-8"))

    def test_mcp_server_writes_lf_only(self):
        payload = b'{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}\n'
        done = subprocess.run([sys.executable, "-I", str(ROOT / "src" / "poneglyph" / "_mcp_bootstrap.py")],
                              input=payload, capture_output=True, timeout=60, cwd=str(ROOT.parent))
        self.assertTrue(done.stdout.endswith(b"\n"), done.stdout[-80:])
        self.assertNotIn(b"\r", done.stdout)
        self.assertEqual(json.loads(done.stdout)["id"], 1)

    def test_cli_writes_lf_only(self):
        done = subprocess.run([*cli_command(), "--version"], capture_output=True, timeout=60, env=cli_env())
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertRegex(done.stdout, rb"\Aponeglyph 0\.2\.\d+\n\Z")


@unittest.skipIf(os.name == "nt", "POSIX shell wrapper")
class BinWrapperTests(IndexTestCase):
    def run_bin(self, *args: str) -> subprocess.CompletedProcess:
        env = dict(os.environ, PONEGLYPH_PYTHON=sys.executable, PYTHONPATH="/nonexistent-shadow")
        return subprocess.run([str(ROOT / "bin" / "poneglyph"), *args], capture_output=True, text=True,
                              encoding="utf-8", timeout=60, env=env, cwd="/")

    def test_version_search_and_open_from_any_directory(self):
        version = self.run_bin("--version")
        self.assertEqual(version.returncode, 0)
        self.assertRegex(version.stdout.strip(), r"\Aponeglyph 0\.2\.\d+\Z")
        found = self.run_bin("search", "routine-cheap-gate-and-backoff")
        self.assertEqual(found.returncode, 0, found.stderr)
        self.assertIn("1. workflows/routine-cheap-gate-and-backoff", found.stdout)
        opened = self.run_bin("open", "routine-cheap-gate-and-backoff", "--raw")
        self.assertTrue(opened.stdout.startswith("---\nname: routine-cheap-gate-and-backoff\n"))

    def test_symlinked_wrapper_resolves_the_checkout(self):
        link = self.tmp / "poneglyph-link"
        link.symlink_to(ROOT / "bin" / "poneglyph")
        done = subprocess.run([str(link), "--version"], capture_output=True, text=True, timeout=60,
                              env=dict(os.environ, PONEGLYPH_PYTHON=sys.executable))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(re.match(r"poneglyph 0\.2\.", done.stdout))


if __name__ == "__main__":
    unittest.main()
