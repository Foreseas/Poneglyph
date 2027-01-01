"""The MCP tools: skill_find and skill_open for a task, skill_search and skill_list for the whole catalog.

skill_list, skill_search and skill_open are the contract of Poneglyph 0.2: names, input schemas, payloads
and error texts are pinned by tests/test_mcp_contract.py and tests/test_mcp_compat.py, because MCP hosts
depend on them. Change them only after telling the consumers. skill_find came later. An answer of
skill_search carries every tag of every hit and is easily ten times as long.
"""

from __future__ import annotations

import copy
from typing import Any, Callable

from poneglyph import library
from poneglyph.find import CHOICES, MAX_CHOICES
from poneglyph.library import MAX_OFFSET, SkillCatalog, SkillError
from poneglyph.mcp.catalog import CachedCatalog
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
# Every tool only reads skill files on this computer. A tool that does not say so counts as one that may change
# something (MCP specification, ToolAnnotations), and a host such as Codex CLI then asks before each call.
_READ_ONLY = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
_DEFINITIONS = [
    ("skill_find", "find",
     "Call this first, before you start a task that may have a known good method: code, security, data, "
     "deployment, writing, office work, household, travel, money or health. Give 2 to 6 English key words for the "
     "task, such as \"csv export excel\". Returns up to eight skills (short how-to guides) with one or two "
     "sentences each, best match first. Choose by what the summaries say, load the one that fits with skill_open, "
     "or go on without a skill if none fits.",
     {"type": "object", "properties": {
         "query": {"type": "string", "minLength": 1, "maxLength": 1000},
         "limit": {"type": "integer", "minimum": 1, "maximum": MAX_CHOICES, "default": CHOICES},
     }, "required": ["query"], "additionalProperties": False}),
    ("skill_open", "open",
     "Call this after skill_find showed a skill that fits, before you start the task: "
     "load a skill's SKILL.md containing its method and knowledge, or one supporting resource by its "
     "exact listed path, and use what fits the task. The id is enough; a fingerprint from skill_search or skill_list "
     "is optional and only rejects content that changed since. Never executes files or grants permissions.",
     {"type": "object", "properties": {
         "id": {"type": "string", "minLength": 1, "maxLength": 64},
         "fingerprint": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
         "resource": {"type": "string", "minLength": 1},
     }, "required": ["id"], "additionalProperties": False}),
    ("skill_search", "search",
     "Full search result with all metadata, tags, fingerprints and paging, for programs and for browsing the "
     "catalog; the answer is long. To pick a skill for a task use skill_find. "
     "Each hit has match_quality (\"strong\" or \"weak\") and the result has "
     "confident (true when at least one hit is strong).",
     {"type": "object", "properties": {**_BROWSE, "query": {"type": "string", "minLength": 1, "maxLength": 1000},
                                       "context": _CONTEXT},
      "required": ["query"], "additionalProperties": False}),
    ("skill_list", "list",
     "Browse the catalog page by page or by tag, with all metadata; the answer is long. To pick a skill "
     "for a task use skill_find.",
     {"type": "object", "properties": _BROWSE, "additionalProperties": False}),
]


def tool_definitions() -> list[dict[str, Any]]:
    return [{"name": name, "description": description, "input_schema": copy.deepcopy(schema)}
            for name, _, description, schema in _DEFINITIONS]


def _similar(catalog: SkillCatalog, skill_id: Any) -> list[str]:
    """Skills that an id which does not exist may have meant: a typo, a guess ("csv-export") or "library/<id>"."""
    from poneglyph.index_search import GATE_MIN_ENTRIES
    if not isinstance(skill_id, str) or any(skill.id == skill_id for skill in catalog.skills()):
        return []
    if len(catalog) < GATE_MIN_ENTRIES:  # too few skills to tell a good match from a chance one
        return []
    try:
        found = catalog.find(skill_id.rpartition("/")[2].replace("-", " "), limit=3)
    except SkillError:
        return []
    return [skill["id"] for skill in found["skills"]] if found["good_match"] else []


class SkillToolset:
    """Builds the MCP tools over a catalog loader, which each call asks for the current catalog."""

    def __init__(self, loader: Callable[[], SkillCatalog] | None = None):
        self._loader = loader or CachedCatalog()

    def _handler(self, operation: str) -> Callable[[dict], dict]:
        def handle(arguments: dict) -> dict:
            try:
                return library.call(operation, arguments, self._loader)
            except SkillError as error:
                raise ToolError(str(error) + self._hint(operation, arguments)) from error
        return handle

    def _hint(self, operation: str, arguments: dict) -> str:
        """The next step after a wrong id, so that the agent need not search again. The agent still chooses."""
        if operation != "open" or "id" not in arguments:
            return ""
        try:
            similar = _similar(self._loader(), arguments["id"])
        except SkillError:  # the catalog does not load, and the error says so
            return ""
        return f"; similar skills: {', '.join(similar)}" if similar else ""

    def tools(self) -> list[Tool]:
        return [Tool(name=name, description=description, input_schema=copy.deepcopy(schema),
                     handler=self._handler(operation), annotations=dict(_READ_ONLY))
                for name, operation, description, schema in _DEFINITIONS]
