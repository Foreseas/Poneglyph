"""Export the MCP skill tool definitions for other tool-calling runtimes.

The only source of the names, descriptions, and input schemas is
:meth:`poneglyph.mcp.skill_tools.SkillToolset.tools`, the same definitions the
MCP server answers ``tools/list`` with. Each format below is a mechanical
re-wrapping of those definitions; nothing here declares a schema of its own.
"""

from __future__ import annotations

import copy
from typing import Any

from poneglyph import __version__
from poneglyph.mcp.skill_tools import SkillToolset
from poneglyph.retrieval_policy import RETRIEVAL_POLICY

__all__ = ["EXPORT_FORMATS", "export_tools"]

EXPORT_FORMATS = ("openai", "anthropic", "mcp", "openapi")

# How each tool maps onto the shell interface, for the OpenAPI document.
_CLI_EQUIVALENTS = {
    "skill_find": "python -m poneglyph skills find QUERY [--limit N]",
    "skill_list": "python -m poneglyph skills list [--tag TAG] [--limit N] [--offset N]",
    "skill_search": "python -m poneglyph skills search QUERY [--tag TAG] [--limit N] [--offset N]",
    "skill_open": "python -m poneglyph skills open ID [--fingerprint FP] [--resource PATH]",
}


def _definitions() -> list[dict[str, Any]]:
    """Name, description, annotations and a private copy of each MCP input schema, in MCP order."""
    return [
        {
            "name": tool.name,
            "description": tool.description,
            "input_schema": copy.deepcopy(tool.input_schema),
            "annotations": dict(tool.annotations or {}),
        }
        for tool in SkillToolset().tools()
    ]


def _mcp(definitions: list[dict[str, Any]]) -> dict[str, Any]:
    # Same shape and key order as McpServer._tools_list.
    return {"tools": [
        {"name": d["name"], "description": d["description"], "inputSchema": d["input_schema"],
         **({"annotations": d["annotations"]} if d["annotations"] else {})}
        for d in definitions
    ]}


def _openai(definitions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    # Chat Completions "tools" entries. strict is false because strict mode
    # needs every property in "required" with nullable optionals, while
    # Poneglyph rejects null; callers omit optional arguments instead.
    return [
        {"type": "function", "function": {
            "name": d["name"], "description": d["description"],
            "parameters": d["input_schema"], "strict": False,
        }}
        for d in definitions
    ]


def _anthropic(definitions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {"name": d["name"], "description": d["description"], "input_schema": d["input_schema"]}
        for d in definitions
    ]


def _openapi(definitions: list[dict[str, Any]]) -> dict[str, Any]:
    paths: dict[str, Any] = {}
    for d in definitions:
        paths[f"/tools/{d['name']}"] = {"post": {
            "operationId": d["name"],
            "summary": d["description"],
            "description": (
                f"{d['description']}\n\nShell equivalent: `{_CLI_EQUIVALENTS[d['name']]}`."
            ),
            "requestBody": {"required": True, "content": {
                "application/json": {"schema": d["input_schema"]},
            }},
            "responses": {
                "200": {
                    "description": "The tool's JSON result object, identical to the MCP text content.",
                    "content": {"application/json": {"schema": {"type": "object"}}},
                },
                "400": {
                    "description": "Caller mistake, unknown skill or resource, or stale fingerprint; "
                                   "the plain-text message equals the MCP tool error text.",
                    "content": {"text/plain": {"schema": {"type": "string"}}},
                },
            },
            "x-poneglyph-mcp-tool": d["name"],
            "x-poneglyph-cli": _CLI_EQUIVALENTS[d["name"]],
        }}
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "Poneglyph skill tools",
            "version": __version__,
            "description": (
                "Documentation-only description of the Poneglyph skill operations. "
                "Poneglyph does not ship an HTTP server: execute these operations as MCP "
                "tools (stdio, `python -m poneglyph.mcp`) or through the CLI. Each path "
                "corresponds to one MCP tool; request bodies are the MCP tool arguments.\n\n"
                f"Agent guidance: {RETRIEVAL_POLICY}"
            ),
        },
        "paths": paths,
    }


_BUILDERS = {"openai": _openai, "anthropic": _anthropic, "mcp": _mcp, "openapi": _openapi}


def export_tools(fmt: str) -> Any:
    """Return the skill tool definitions in ``fmt`` (one of :data:`EXPORT_FORMATS`)."""
    try:
        builder = _BUILDERS[fmt]
    except KeyError:
        raise ValueError(f"unknown export format: {fmt}") from None
    return builder(_definitions())
