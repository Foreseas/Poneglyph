"""Serve the skill catalog over MCP stdio: python -m poneglyph.mcp."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from poneglyph import __version__
from poneglyph.mcp.core.server import McpServer
from poneglyph.mcp.core.stdio import force_utf8_stdio
from poneglyph.mcp.skill_tools import SkillToolset
from poneglyph.retrieval_policy import SERVER_INSTRUCTIONS

SERVER_NAME = "poneglyph"
__all__ = ["SERVER_NAME", "SERVER_INSTRUCTIONS", "build_server", "main"]


def build_server() -> McpServer:
    return McpServer(name=SERVER_NAME, version=__version__, tools=SkillToolset().tools(),
                     instructions=SERVER_INSTRUCTIONS)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poneglyph-mcp",
                                     description="Serve the Poneglyph skill browser over MCP stdio.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.parse_args(argv)
    force_utf8_stdio()
    build_server().run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
