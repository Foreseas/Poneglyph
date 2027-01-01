"""A short list to choose from: what `poneglyph find` and the MCP tool skill_find show an agent.

The agent knows its task better than any ranking does. So it words the search itself and picks the skill,
or none. Nothing is opened, hidden or ruled out here because of a score. This module only makes sure that
the candidates can be compared at a glance: a name, one or two sentences, and how the skill was checked, if it was.
"""

from __future__ import annotations

import re

__all__ = ["BRIEF", "CHOICES", "MAX_CHOICES", "brief"]

CHOICES = 8  # in the practice questions the right skill is rarely further down, and ten found no more than eight
MAX_CHOICES = 20
BRIEF = 200  # characters of a description in the list, without its "Not for ..."
BRIEF_LIMITS = 90

_OPENING = re.compile(r"^use (?:this )?(?:skill )?(?=(?:when|whenever|if|for|to)\b)", re.IGNORECASE)
# A sentence that starts with "Not", up to its end: a dot inside "X.509", "CHANGELOG.md" or "e.g. apples" is none.
_LIMITS = re.compile(r"(?:^|(?<=[.!?)] ))Not\b.*?(?:(?<!\be\.g)(?<!\bi\.e)\.(?= |$)|$)")


def _cut(text: str, width: int) -> str:
    """text, shortened at a word boundary when it is longer than width."""
    if len(text) <= width:
        return text
    short = text[:width - 1]
    if not text[width - 1].isspace() and " " in short:
        short = short.rsplit(" ", 1)[0]
    return short.rstrip(" ,;:-(") + "\u2026"


def brief(description: str, width: int = BRIEF) -> str:
    """One or two sentences of a description: what the skill is for and, if it says so, what it is not for.

    The second part is kept even when the first one is cut, because it tells similar skills apart."""
    text = " ".join(str(description or "").split())
    limits = _LIMITS.search(text)
    if limits:
        text = " ".join((text[:limits.start()] + text[limits.end():]).split())
    text = _OPENING.sub("", text)
    parts = [_cut(text[:1].upper() + text[1:], width)] if text else []
    if limits:
        parts.append(_cut(limits[0].strip(), BRIEF_LIMITS))
    return " ".join(parts)
