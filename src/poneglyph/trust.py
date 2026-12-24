"""How well a skill has been checked, read from its own frontmatter and said in one short line.

Four different things can be known about a skill, and a reader should not have to know the metadata
fields to tell them apart:

* its text was compared with the sources it cites (`status: verified`, or `partial` for a part of it),
* answers with and without it were scored in a blind test (`evaluation`) and it helped,
* the same test showed no difference,
* none of this has happened yet.

A label says what was done, not that the content is right. It never changes the search order.
"""

from __future__ import annotations

import re
from typing import Any, Mapping

__all__ = ["LEVELS", "trust_of"]

# level -> short name for lists and badges, best first
LEVELS = {
    "sources": "checked against sources",
    "sources-partly": "partly checked against sources",
    "helped": "tested, helped",
    "no-gain": "tested, no gain",
    "unchecked": "not checked yet",
}

_SCORES = re.compile(r"with-skill ((?:\d+/\d+(?:, | and )?)+) vs ((?:\d+/\d+(?:, | and )?)+) without")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _scores(text: str) -> list[tuple[int, int]]:
    return [(int(got), int(of)) for got, of in re.findall(r"(\d+)/(\d+)", text)]


def _label(level: str, text: str) -> dict[str, str]:
    return {"level": level, "text": text}


def trust_of(metadata: Mapping[str, Any], *, assume_unchecked: bool = False) -> dict[str, str] | None:
    """{"level", "text"} for a skill's metadata mapping, or None when it says nothing about checks.

    assume_unchecked: a skill of the bundled library without any check field counts as unchecked."""
    status = str(metadata.get("status") or "").strip().casefold()
    evaluation = str(metadata.get("evaluation") or "")
    if status == "verified":
        date = _DATE.search(str(metadata.get("sources-checked") or ""))
        return _label("sources", LEVELS["sources"] + (f" on {date[0]}" if date else ""))
    if status == "partial":
        return _label("sources-partly", LEVELS["sources-partly"])
    found = _SCORES.search(evaluation)
    if found:
        with_skill, without = _scores(found[1]), _scores(found[2])
        shares = [sum(got for got, _ in side) / max(1, sum(of for _, of in side)) for side in (with_skill, without)]
        numbers = [", ".join(f"{got}/{of}" for got, of in side) for side in (with_skill, without)]
        questions = f"{len(with_skill)} question{'s' if len(with_skill) != 1 else ''}"
        if shares[0] > shares[1]:
            return _label("helped", f"tested on {questions}: {numbers[0]} with it, {numbers[1]} without")
        return _label("no-gain", f"tested on {questions}: no gain, {numbers[0]} with it and {numbers[1]} without")
    if status or metadata.get("not-checked") or assume_unchecked:
        return _label("unchecked", LEVELS["unchecked"])
    return None
