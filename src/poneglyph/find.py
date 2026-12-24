"""One decision instead of a result list: open this skill, choose between these, or there is none.

A list of ten hits leaves the hard part to the reader, and an agent in the middle of a task tends to take
the first line. This module turns the ranked hits into one of three outcomes:

* open: one hit is clear (match strength at least SURE_MIN) and is given right away,
* choose: up to three candidates with their descriptions; the reader picks one or none,
* none: nothing matches; continue without a skill. The closest names are given all the same.

Health and first-aid skills are never opened unasked: a confusion there (heat stroke, stroke) can hurt
someone, so their descriptions are always read first. For the same reason they are offered earlier than
others: "no skill" is the wrong answer to a badly described emergency. Skills that cover the same task (overlaps*.json)
do not compete for a place in the choice: the one with the better check leads when both fit about
equally well, and it names the others.
"""

from __future__ import annotations

from typing import Any, Collection, Mapping, Sequence

__all__ = ["CHOOSE", "NONE", "OPEN", "decide", "is_careful", "offer_anyway"]

OPEN, CHOOSE, NONE = "open", "choose", "none"
MAX_CHOICES = 3
CHOICE_SHARE = 0.5  # a further candidate needs this share of the first one's score
CAREFUL_TAGS = frozenset({"health", "first-aid"})
CAREFUL_MIN = 0.1  # a health skill is offered from this match strength, below the usual floor
TWIN_SHARE = 0.6  # a better checked skill for the same task leads from this share of the first one's score
CHECK_RANK = {"sources": 2, "sources-partly": 1, "helped": 1}


def is_careful(tags: Collection[str]) -> bool:
    """Whether a skill with these tags must be chosen by its description, never opened directly."""
    return any(tag.casefold() in CAREFUL_TAGS for tag in tags)


def offer_anyway(match: float, tags: Collection[str]) -> bool:
    """Whether the closest hit is offered although it is below the usual floor (health skills only)."""
    return match >= CAREFUL_MIN and is_careful(tags)


def _checked(hit: Mapping[str, Any]) -> int:
    return CHECK_RANK.get((hit.get("trust") or {}).get("level", ""), 0)


def decide(hits: Sequence[Mapping[str, Any]], *, sure: bool, careful: bool,
           overlaps: Mapping[str, Collection[str]]) -> tuple[str, list[Mapping[str, Any]]]:
    """The outcome and the hits it is about.

    hits: confident hits in their final order, each with "id", "score" and "trust". sure and careful
    describe the first hit. overlaps: skill id -> ids that cover the same task."""
    if not hits:
        return NONE, []
    first = hits[0]
    twins = [hit for hit in hits[1:] if hit["id"] in overlaps.get(first["id"], ()) and hit["score"] >= TWIN_SHARE * first["score"]]
    first = max([first, *twins], key=_checked)  # the first one wins a tie
    if sure and not careful:
        return OPEN, [first]
    shown = [first]
    for hit in hits:
        if len(shown) == MAX_CHOICES or hit["score"] < CHOICE_SHARE * first["score"]:
            break
        if not any(hit["id"] == other["id"] or hit["id"] in overlaps.get(other["id"], ()) for other in shown):
            shown.append(hit)
    return CHOOSE, shown
