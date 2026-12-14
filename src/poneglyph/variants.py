"""Variant-aware search: variant metadata in skills and variant signals in the query and context.

A skill may name the variant of a task it covers with optional metadata keys: variant-family
(for example ui-visual-style), variant (for example glassmorphism) and variant-default ("true"
for the family's default variant); see docs/variants.md. Both search paths (the MCP catalog and
the skill index) rank as before and then call rerank(), which:

* detects variant signals in the query and the optional context text (data/variants.json);
* boosts hits of an asked-for variant and demotes other variants of that family;
* when a family is implied but no variant is named, ranks the default variant first among
  the family's hits;
* describes each involved family (selected variant, pick, default, alternatives).

A catalog without variant metadata is returned unchanged, so existing results do not move.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

__all__ = ["Variant", "variant_from", "detect", "rerank", "variant_keys", "vocabulary", "canonical",
           "context_from_files", "KEYS", "SLUG", "VARIANT_BOOST", "VARIANT_FLOOR", "MAX_CONTEXT_CHARS"]

DATA = Path(__file__).resolve().parent / "data" / "variants.json"
KEYS = ("variant-family", "variant", "variant-default")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
VARIANT_BOOST = 2  # a hit of an asked-for variant scores this many times its own score
VARIANT_FLOOR = 0.35  # ... if it already scored this share of the best hit (no far-fetched jumps)
CUE_WINDOW = 5  # a family cue alone counts when a hit of that family is among the first hits
MAX_CONTEXT_CHARS = 8000  # context text read for signals
MAX_CONTEXT_FILE_BYTES = 64 * 1024


@dataclass(frozen=True)
class Variant:
    family: str
    name: str
    default: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {"family": self.family, "name": self.name, "default": self.default}


def variant_from(metadata: Any) -> Variant | None:
    """The variant named by variant-family / variant / variant-default, or None if absent or malformed."""
    if not isinstance(metadata, dict):
        return None
    family, name = (str(metadata.get(key) or "").strip() for key in KEYS[:2])
    if not (SLUG.match(family) and SLUG.match(name)):
        return None
    return Variant(family, name, str(metadata.get("variant-default") or "").strip().lower() == "true")


# -- vocabulary -------------------------------------------------------------

def fold(text: str) -> list[str]:
    """Lowercase words without accents; umlauts become ae/oe/ue and punctuation separates words."""
    text = text.casefold().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", text)


def _phrases(values: Iterable[str]) -> tuple[tuple[str, ...], ...]:
    out = []
    for value in values:
        words = fold(value)
        if words:
            if value.endswith("*"):
                words[-1] += "*"
            out.append(tuple(words))
    return tuple(out)


@lru_cache(maxsize=1)
def vocabulary() -> dict[str, dict[str, Any]]:
    """family -> {"cues", "variants": {name: {"strong", "weak", "not", "aliases"}}} from data/variants.json."""
    raw = json.loads(DATA.read_text(encoding="utf-8"))["families"]
    table: dict[str, dict[str, Any]] = {}
    for family, spec in raw.items():
        variants = {}
        for name, lists in spec["variants"].items():
            variants[name] = {kind: _phrases(lists.get(kind, ())) for kind in ("strong", "weak", "not")}
            variants[name]["aliases"] = frozenset(lists.get("aliases", ()))
        table[family] = {"cues": _phrases(spec.get("cues", ())), "variants": variants}
    return table


def canonical(family: str, name: str) -> str | None:
    """The vocabulary name of a skill's variant (aliases resolved), or None if the vocabulary lacks it."""
    variants = vocabulary().get(family, {}).get("variants", {})
    if name in variants:
        return name
    return next((key for key, spec in variants.items() if name in spec["aliases"]), None)


def _find(words: Sequence[str], present: frozenset, phrase: tuple[str, ...]) -> int:
    """Position of the phrase in words, or -1. A last word ending in * matches any ending."""
    if not phrase[0].endswith("*") and phrase[0] not in present:
        return -1
    for start in range(len(words) - len(phrase) + 1):
        for offset, wanted in enumerate(phrase):
            word = words[start + offset]
            if not (word.startswith(wanted[:-1]) if wanted.endswith("*") else word == wanted):
                break
        else:
            return start
    return -1


@dataclass(frozen=True)
class Signal:
    family: str
    variants: tuple[str, ...]  # vocabulary names, in the order they appear
    cue: bool
    source: str  # "query" or "context"


def _scan(words: list[str], cue: bool, spec: dict[str, Any]) -> list[tuple[int, str]]:
    present = frozenset(words)
    found = []
    for name, lists in spec["variants"].items():
        if any(_find(words, present, p) >= 0 for p in lists["not"]):
            continue
        positions = [_find(words, present, p) for p in lists["strong"] + (lists["weak"] if cue else ())]
        positions = [p for p in positions if p >= 0]
        if positions:
            found.append((min(positions), name))
    return sorted(found)


def detect(query: str, context: str = "") -> dict[str, Signal]:
    """Families the query (or else the context) points at, with the variants it names."""
    words = fold(query)
    context_words = fold(context[:MAX_CONTEXT_CHARS]) if context else []
    present, context_present = frozenset(words), frozenset(context_words)
    signals: dict[str, Signal] = {}
    for family, spec in vocabulary().items():
        query_cue = any(_find(words, present, p) >= 0 for p in spec["cues"])
        context_cue = bool(context_words) and any(_find(context_words, context_present, p) >= 0 for p in spec["cues"])
        cue = query_cue or context_cue
        named, source = _scan(words, cue, spec), "query"
        if not named and context_words:
            named, source = _scan(context_words, cue, spec), "context"
        if named or cue:
            signals[family] = Signal(family, tuple(name for _, name in named), cue,
                                     source if named else ("query" if query_cue else "context"))
    return signals


def context_from_files(paths: Iterable[str | Path]) -> str:
    """Context text from project files: each file name plus the start of its content."""
    parts = []
    for value in paths:
        path = Path(value)
        parts.append(path.name)
        try:
            with open(path, "rb") as stream:
                parts.append(stream.read(MAX_CONTEXT_FILE_BYTES).decode("utf-8", errors="replace"))
        except OSError:
            continue
    return "\n".join(parts)


# -- ranking ----------------------------------------------------------------

def _named(variant: Variant | None, signals: dict[str, Signal]) -> bool:
    return (variant is not None and variant.family in signals
            and canonical(variant.family, variant.name) in signals[variant.family].variants)


def variant_keys(catalog: Sequence[tuple[str, Variant | None]], query: str, context: str = "") -> set[str]:
    """Identifiers of the entries whose variant the query (or else the context) names."""
    signals = detect(query, context)
    return {key for key, variant in catalog if _named(variant, signals)}


def literal_key(catalog: Sequence[tuple[str, Variant | None]], query: str) -> str | None:
    """The entry the query spells out exactly: its full key ("team/render-cards"), or an id that only
    one entry has ("render-cards"). None for any other query."""
    wanted = query.strip().casefold()
    if not wanted:
        return None
    keys = [key for key, _ in catalog]
    exact = [key for key in keys if key.casefold() == wanted]
    if len(exact) == 1:
        return exact[0]
    by_id = [key for key in keys if key.rsplit("/", 1)[-1].casefold() == wanted]
    return by_id[0] if len(by_id) == 1 else None


def rerank(hits: list[dict[str, Any]], catalog: Sequence[tuple[str, Variant | None]], query: str,
           context: str = "", *, ident: Callable[[dict], str] = lambda hit: hit["id"]
           ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Reorder ranked hits (dicts with an integer "score") by variant; return (hits, variant notes).

    catalog lists (identifier, variant) for every searchable entry, so defaults and alternatives
    are known even when they are not among the hits. Hits are copied, never changed in place.
    """
    families: dict[str, list[tuple[str, Variant]]] = {}
    for key, variant in catalog:
        if variant is not None:
            families.setdefault(variant.family, []).append((key, variant))
    if not families or not hits:
        return hits, []
    by_key = {key: variant for key, variant in catalog}
    found = [by_key.get(ident(hit)) for hit in hits]
    active: dict[str, tuple[tuple[str, ...], str]] = {}
    for family, signal in detect(query, context).items():
        if family not in families:
            continue
        if signal.variants:
            active[family] = (signal.variants, signal.source)
        elif signal.cue and any(v is not None and v.family == family for v in found[:CUE_WINDOW]):
            active[family] = ((), signal.source)
    if any(requested for requested, _ in active.values()):  # a named variant outweighs bare family cues
        active = {family: value for family, value in active.items() if value[0]}
    elif found[0] is not None and found[0].family not in active:
        active[found[0].family] = ((), "results")
    literal = literal_key(catalog, query)
    pinned = by_key.get(literal) if literal is not None and any(ident(hit) == literal for hit in hits) else None
    if pinned is not None:  # an exact identifier names one entry: no default or context outranks it
        active.setdefault(pinned.family, ((), "query"))
    if not active:
        return hits, []
    top = max(hit["score"] for hit in hits)
    scores = [hit["score"] for hit in hits]
    picks: dict[str, tuple[str | None, str | None]] = {}
    for family, (requested, _) in active.items():
        members = families[family]
        names = {canonical(family, v.name) for _, v in members}
        wanted = [name for name in requested if name in names]
        rows = [i for i, v in enumerate(found) if v is not None and v.family == family]
        default = next((key for key, v in sorted(members) if v.default), None)
        if pinned is not None and family == pinned.family:
            name = canonical(family, pinned.name)
            picks[family] = (name if name in requested else None, default)
            continue
        if wanted:
            for i in rows:
                if canonical(family, found[i].name) in wanted:
                    if hits[i]["score"] >= VARIANT_FLOOR * top:
                        scores[i] = hits[i]["score"] * VARIANT_BOOST
                else:
                    scores[i] = hits[i]["score"] // 2
            picks[family] = (wanted[0], default)
        else:
            position = next((i for i in rows if ident(hits[i]) == default), None)
            if position is not None:
                best = max(scores[i] for i in rows)
                if scores[position] < best:
                    scores[position] = best + 1
            picks[family] = (None, default)
    if pinned is not None:
        position = next(i for i, hit in enumerate(hits) if ident(hit) == literal)
        best = max(score for i, score in enumerate(scores) if i != position) if len(scores) > 1 else 0
        if scores[position] <= best:
            scores[position] = best + 1
    order = sorted(range(len(hits)), key=lambda i: -scores[i])  # stable: ties keep the old order
    ranked = []
    for i in order:
        hit = dict(hits[i])
        hit["score"] = scores[i]
        ranked.append(hit)
    notes = []
    for family, (requested, source) in active.items():
        selected, default = picks[family]

        def fits(key: str) -> bool:
            variant = by_key.get(key)
            return (variant is not None and variant.family == family
                    and (selected is None or canonical(family, variant.name) == selected))
        chosen = next((ident(hit) for hit in ranked if fits(ident(hit))), None)
        if chosen is None and selected is not None:  # asked-for variant that matched no query word
            chosen = next((key for key, _ in sorted(families[family]) if fits(key)), None)
        notes.append(_note(family, families[family], selected=selected, requested=list(requested),
                           default=default, chosen=chosen or default, source=source))
    return ranked, notes


def _note(family: str, members: Sequence[tuple[str, Variant]], *, selected: str | None, requested: list[str],
          default: str | None, chosen: str | None, source: str) -> dict[str, Any]:
    by_key = dict(members)
    alternatives = [{"id": key, "variant": v.name}
                    for key, v in sorted(members, key=lambda item: (item[1].name, item[0])) if key != chosen]
    return {
        "family": family,
        "selected": selected,
        "requested": requested,
        "pick": {"id": chosen, "variant": by_key[chosen].name} if chosen in by_key else None,
        "default": {"id": default, "variant": by_key[default].name} if default in by_key else None,
        "alternatives": alternatives,
        "source": source,
    }
