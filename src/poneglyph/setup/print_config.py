"""Print the MCP registration ``poneglyph setup`` would create, without writing.

``setup --print-config`` is the zero-touch path for any host: it shows the
exact launch (this interpreter, isolated mode, absolute bootstrap path) in the
shape each supported client expects, plus a generic stdio entry for every
other MCP host. It never reads or writes host configuration files, never runs
a host CLI, and never starts the server.
"""

from __future__ import annotations

from typing import Any

from poneglyph.setup.config import LaunchSpec, _opencode_registration, build_launch_spec

__all__ = ["PRINT_CONFIG_CLIENTS", "print_config_payload"]

PRINT_CONFIG_CLIENTS = ("generic", "kiro", "claude", "codex", "opencode", "agy")

_NOTE = (
    "Registration for a fresh configuration only; nothing was written or verified. "
    "`poneglyph setup` also verifies the server, migrates existing entries, and installs "
    "agent instructions and the poneglyph skill file, which this output does not include."
)


def _entry(client: str, spec: LaunchSpec) -> dict[str, Any]:
    launch = [spec.command, *spec.args]
    if client == "generic":
        return {
            "client": "generic",
            "transport": "stdio",
            "target": "any MCP host that starts a local stdio server by command",
            "command": launch,
            "config": {"mcpServers": {"poneglyph": spec.registration()}},
        }
    if client == "kiro":
        return {
            "client": "kiro",
            "transport": "stdio",
            "target": "~/.kiro/settings/mcp.json (KIRO_HOME replaces ~/.kiro)",
            "config": {"mcpServers": {"poneglyph": spec.registration()}},
        }
    if client == "agy":
        return {
            "client": "agy",
            "transport": "stdio",
            "target": "~/.gemini/config/mcp_config.json (GEMINI_HOME replaces ~/.gemini)",
            "config": {"mcpServers": {"poneglyph": spec.registration()}},
        }
    if client == "opencode":
        return {
            "client": "opencode",
            "transport": "stdio",
            "target": (
                "~/.config/opencode/opencode.json, or an existing opencode.jsonc "
                "(OPENCODE_CONFIG_DIR or XDG_CONFIG_HOME/opencode "
                "replaces ~/.config/opencode)"
            ),
            "config": {
                "$schema": "https://opencode.ai/config.json",
                "mcp": {"poneglyph": _opencode_registration(spec)},
            },
        }
    if client == "claude":
        return {
            "client": "claude",
            "transport": "stdio",
            "target": "Claude Code user scope, registered through the claude CLI",
            "command": ["claude", "mcp", "add", "--scope", "user", "poneglyph", "--", *launch],
        }
    if client == "codex":
        return {
            "client": "codex",
            "transport": "stdio",
            "target": "Codex global MCP servers, registered through the codex CLI",
            "command": ["codex", "mcp", "add", "poneglyph", "--", *launch],
        }
    raise ValueError(f"unsupported client: {client}")


def print_config_payload(client: str = "all", spec: LaunchSpec | None = None) -> dict[str, Any]:
    """Return the registration snippet(s) for ``client`` or for every client (``all``)."""
    if client != "all" and client not in PRINT_CONFIG_CLIENTS:
        raise ValueError(f"unsupported client: {client}")
    spec = spec or build_launch_spec()
    clients = PRINT_CONFIG_CLIENTS if client == "all" else (client,)
    return {
        "server": "poneglyph",
        "launch": {"command": spec.command, "args": list(spec.args)},
        "note": _NOTE,
        "clients": [_entry(name, spec) for name in clients],
    }
