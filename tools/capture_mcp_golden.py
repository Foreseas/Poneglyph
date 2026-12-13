"""Capture the MCP golden file that tests/test_mcp_compat.py compares against.

Run it against the *old* implementation to pin its behaviour, for example:

    PYTHONPATH=<old-checkout>/src python3 tools/capture_mcp_golden.py > tests/fixtures/mcp_compat/golden.json

It drives the in-process MCP server through JSON-RPC exactly like a host
would, over two fixed roots (the compat fixture and tests/fixtures/search-catalog),
and records the complete tool results. The bundled library is left out on
purpose so the golden file does not change when the bundled skills are edited. Only
entry points that exist in both engines are used (McpServer, SkillToolset with
a loader, poneglyph.skills.load_skill_catalog).
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests"))

from mcp_compat_cases import CALLS, write_compat_fixture  # noqa: E402


def capture() -> dict:
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary) / "skills"
        write_compat_fixture(root)
        roots = [root, HERE.parent / "tests" / "fixtures" / "search-catalog"]
        from poneglyph import __version__
        from poneglyph.mcp.core.server import McpServer
        from poneglyph.mcp.skill_tools import SkillToolset
        from poneglyph.skills import load_skill_catalog

        toolset = SkillToolset(lambda: load_skill_catalog(roots))
        server = McpServer(name="poneglyph", version=__version__, tools=toolset.tools())
        tools = server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
        calls = []
        for index, (name, arguments) in enumerate(CALLS, start=2):
            response = server.handle({
                "jsonrpc": "2.0", "id": index, "method": "tools/call",
                "params": {"name": name, "arguments": arguments},
            })
            calls.append({"name": name, "arguments": arguments, "response": response})
        return {"tools_list": tools, "calls": calls}


if __name__ == "__main__":
    json.dump(capture(), sys.stdout, indent=1, ensure_ascii=False, sort_keys=True)
    sys.stdout.write("\n")
