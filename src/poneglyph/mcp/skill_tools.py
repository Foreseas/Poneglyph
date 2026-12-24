"""The MCP tools skill_list, skill_search and skill_open (contract of Poneglyph 0.2).

Names, input schemas, payloads and error texts are pinned by
tests/test_mcp_contract.py and tests/test_mcp_compat.py; MCP hosts
depend on them. Change them only after telling the consumers.
"""

from __future__ import annotations

import copy
from typing import Any, Callable

from poneglyph import library
from poneglyph.library import MAX_OFFSET, SkillCatalog, SkillError, load_skill_catalog
from poneglyph.mcp.core.server import Tool, ToolError

__all__ = ["SkillToolset", "tool_definitions"]

_BROWSE = {
    "tags": {"type": "array", "items": {"type": "string", "minLength": 1, "maxLength": 100}, "maxItems": 20},
    "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
    "offset": {"type": "integer", "minimum": 0, "maximum": MAX_OFFSET, "default": 0},
}
_CONTEXT = {"type": "string", "maxLength": 4000,
            "description": "Optional project context, such as framework names or the target channel or style; "
                           "it helps pick the skill for the right variant of a task."}
_DEFINITIONS = [
    ("skill_list", "list",
     "Browse available skills by description, tags, version, and required capabilities. "
     "Call this when you need to see which skills exist or to browse by tag, for example when "
     "skill_search finds nothing. Instructions are loaded separately with skill_open.",
     {"type": "object", "properties": _BROWSE, "additionalProperties": False}),
    ("skill_search", "search",
     "Find self-contained skills for a task using concise English terms. Call this before answering "
     "a task that could have a matching skill, such as security, API, data, testing or deployment work. "
     "Returns metadata only. Read answer first: it names the one skill to open, up to three to choose from "
     "by their descriptions, or none; skills is the ranked list behind it (limit 3 keeps it short). "
     "Each hit has match_quality (\"strong\" or \"weak\") and the result has "
     "confident (true when at least one hit is strong); if confident is false, answer without a skill "
     "unless a weak hit clearly fits. Open a match using its id and fingerprint.",
     {"type": "object", "properties": {**_BROWSE, "query": {"type": "string", "minLength": 1, "maxLength": 1000},
                                       "context": _CONTEXT},
      "required": ["query"], "additionalProperties": False}),
    ("skill_open", "open",
     "Call this after skill_search or skill_list returned a matching skill, before you start the task: "
     "load a skill's SKILL.md containing its method and knowledge, or one supporting resource by its "
     "exact listed path, and follow it. Pass the discovery fingerprint to reject changed content. Never executes "
     "files or grants permissions.",
     {"type": "object", "properties": {
         "id": {"type": "string", "minLength": 1, "maxLength": 64},
         "fingerprint": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
         "resource": {"type": "string", "minLength": 1},
     }, "required": ["id"], "additionalProperties": False}),
]


def tool_definitions() -> list[dict[str, Any]]:
    return [{"name": name, "description": description, "input_schema": copy.deepcopy(schema)}
            for name, _, description, schema in _DEFINITIONS]


class SkillToolset:
    """Builds the three MCP tools over a catalog loader (fresh snapshot per call)."""

    def __init__(self, loader: Callable[[], SkillCatalog] = load_skill_catalog):
        self._loader = loader

    def _handler(self, operation: str) -> Callable[[dict], dict]:
        def handle(arguments: dict) -> dict:
            try:
                return library.call(operation, arguments, self._loader)
            except SkillError as error:
                raise ToolError(str(error)) from error
        return handle

    def tools(self) -> list[Tool]:
        return [Tool(name=name, description=description, input_schema=copy.deepcopy(schema),
                     handler=self._handler(operation))
                for name, operation, description, schema in _DEFINITIONS]
