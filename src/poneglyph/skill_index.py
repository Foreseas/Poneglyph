"""Read-only index of the skill catalog for consumers that do not speak MCP.

The index is built from one catalog snapshot through the public
``browse``/``open`` payloads, so every value matches what ``skill_list`` and
``skill_open`` return for the same catalog. Nothing is written to disk.
"""

from __future__ import annotations

import re
from typing import Any

from poneglyph import __version__
from poneglyph.service import SkillService

__all__ = ["INDEX_SCHEMA_VERSION", "build_skill_index", "estimate_tokens", "skill_sections"]

#: Bumped only on a breaking change of the index shape; new fields are additive.
INDEX_SCHEMA_VERSION = 1

_PAGE = 100
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")


def estimate_tokens(size: int) -> int:
    """Rough token estimate: one token per four UTF-8 bytes, rounded up."""
    return (size + 3) // 4


def skill_sections(content: str) -> list[str]:
    """Level-2 (``## ``) headings of a SKILL.md in document order.

    The frontmatter block and fenced code blocks are skipped, so a ``## ``
    line inside a code sample is not a section.
    """
    lines = content.splitlines()
    start = 0
    if lines and lines[0] == "---":
        for number, line in enumerate(lines[1:], start=1):
            if line == "---":
                start = number + 1
                break
    sections: list[str] = []
    fence: str | None = None
    for line in lines[start:]:
        match = _FENCE.match(line)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and not line.strip()[len(marker):].strip():
                fence = None
            continue
        if fence is None and line.startswith("## "):
            title = line[3:].strip()
            if title:
                sections.append(title)
    return sections


def build_skill_index(service: SkillService | None = None) -> dict[str, Any]:
    """Return the index for one catalog snapshot, skills ordered by id."""
    catalog = (service or SkillService()).catalog()
    summaries: list[dict[str, Any]] = []
    offset = 0
    catalog_fingerprint = None
    while True:
        page = catalog.browse(limit=_PAGE, offset=offset)
        catalog_fingerprint = page["catalog_fingerprint"]
        summaries.extend(page["skills"])
        if page["next_offset"] is None:
            break
        offset = page["next_offset"]
    skills = []
    for summary in sorted(summaries, key=lambda item: item["id"]):
        opened = catalog.open(summary["id"], fingerprint=summary["fingerprint"])
        size = len(opened["content"].encode("utf-8"))
        skills.append({
            "id": opened["id"],
            "version": opened["version"],
            "fingerprint": opened["fingerprint"],
            "bytes": size,
            "est_tokens": estimate_tokens(size),
            "tags": list(opened["tags"]),
            "requires": list(opened["requires"]),
            "resources": [
                {"path": item["path"], "bytes": item["bytes"], "sha256": item["sha256"]}
                for item in sorted(opened["resources"], key=lambda item: item["path"])
            ],
            "sections": skill_sections(opened["content"]),
        })
    return {
        "schema_version": INDEX_SCHEMA_VERSION,
        "generator": f"poneglyph {__version__}",
        "catalog_fingerprint": catalog_fingerprint,
        "total": len(skills),
        "est_tokens_method": "ceil(bytes / 4) of the SKILL.md returned by skill_open",
        "skills": skills,
    }
