"""Query guide returned when a search finds nothing or only weak matches.

The guide tells a calling agent how to search again in a targeted way: how to phrase a query,
which topics (or categories) exist, three example queries built from the index, the three closest entries and
the sentence that says when to proceed without a skill. It is deterministic and reads only the index.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any, Iterable, Mapping, Sequence

NO_SKILL_SENTENCE = "If none fits, no skill exists for this task; proceed without one."
HOW_TO_SEARCH = ("How to search: use 2-4 core terms instead of a sentence, in German or English, "
                 "combining a technical term with an activity.")
MAX_CATEGORIES = 8
SHORT_DESCRIPTION = 90

_SKIP_WORDS = {"skill", "skills", "guide", "note", "notes", "with", "without", "from", "into", "and", "after", "before", "over",
               "under", "that", "this", "your", "clean", "clear", "correctly", "effective", "effectively", "safe", "safely",
               "simple", "small", "structured"}


def _short(text: str, width: int = SHORT_DESCRIPTION) -> str:
    text = " ".join(str(text or "").split())
    sentence = re.split(r"(?<=[.;])\s", text, maxsplit=1)[0]
    if len(sentence) < 30:
        sentence = text
    return sentence if len(sentence) <= width else sentence[: width - 1].rstrip() + "\u2026"


def example_queries(entries: Sequence[Mapping[str, Any]], count: int = 3) -> list[str]:
    """Three queries built from the index: the most common activity words (first word of the skill ids,
    e.g. "prevent") are each joined with the most frequent plain tag of the skills that share it."""
    skills = [e for e in entries if e.get("kind", "skill") == "skill"] or list(entries)
    verbs: Counter[str] = Counter()
    members: dict[str, list[Mapping[str, Any]]] = {}
    for entry in skills:
        verb = str(entry.get("id", "")).split("-")[0].casefold()
        if verb.isalpha() and len(verb) >= 3:
            verbs[verb] += 1
            members.setdefault(verb, []).append(entry)
    queries: list[str] = []
    for verb, n in sorted(verbs.items(), key=lambda item: (-item[1], item[0])):
        if n < 2:
            break
        # topic words of the ids, weighted by how many skills of this activity carry them
        topics: Counter[str] = Counter()
        for entry in members[verb]:
            words = {w for w in str(entry.get("id", "")).casefold().split("-")[1:]
                     if w.isalpha() and len(w) >= 4 and w not in _SKIP_WORDS}
            topics.update(words)
        if not topics:
            continue
        best = sorted(topics.items(), key=lambda item: (-item[1], item[0]))[0][0]
        query = f"{verb} {best}"
        if query not in queries:
            queries.append(query)
        if len(queries) == count:
            break
    return queries


def topic_counts(entries: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Topics of the entries with their number of entries, largest first (see poneglyph.topics)."""
    counts = Counter(topic for entry in entries for topic in entry.get("topics") or ())
    return [{"topic": topic, "entries": n} for topic, n in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]


def build_guidance(reason: str, categories: Iterable[Mapping[str, Any]], entries: Sequence[Mapping[str, Any]],
                   closest: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Structured guide plus its text rendering. reason is "no_match" or "only_weak"."""
    cats = [{"category": c["category"], "entries": c["entries"]} for c in categories]
    topics = topic_counts(entries)
    # One category that holds the whole library says nothing; its topics do.
    label, groups = ("Topics", [(t["topic"], t["entries"]) for t in topics]) if len(topics) > 1 else (
        "Categories", [(c["category"], c["entries"]) for c in cats])
    shown = groups[:MAX_CATEGORIES]
    examples = example_queries(entries)
    near = [{"id": c["id"], "description": _short(c.get("description", "")), "closest": True} for c in closest[:3]]
    lines = [HOW_TO_SEARCH]
    if shown:
        more = f", and {len(groups) - len(shown)} more" if len(groups) > len(shown) else ""
        lines.append(f"{label}: " + ", ".join(f"{name} ({count})" for name, count in shown) + more + ".")
    if examples:
        lines.append("Example queries: " + "; ".join(examples) + ".")
    if near:
        lines.append("Closest:")
        lines.extend(f"- {c['id']}: {c['description']} (closest)" for c in near)
    lines.append(NO_SKILL_SENTENCE)
    return {
        "reason": reason,
        "how_to_search": HOW_TO_SEARCH,
        "categories": cats,
        "example_queries": examples,
        "closest": near,
        "no_skill": NO_SKILL_SENTENCE,
        "text": "\n".join(lines),
        "topics": topics,
    }


def needs_guidance(results: Sequence[Mapping[str, Any]]) -> str | None:
    """"no_match" for no results, "only_weak" when every result is weak, otherwise None."""
    if not results:
        return "no_match"
    if all(r.get("low_confidence") for r in results):
        return "only_weak"
    return None

