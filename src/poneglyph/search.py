"""Deterministic keyword ranking shared by the MCP catalog and the skill index.

The model scores each query term by the best field it hits (identifier, tags,
description, example task, body), weighted by how rare the term is in the
searchable metadata (smoothed IDF). It keeps the behaviour of the tuned 0.2
ranker so skill_search results stay stable for MCP hosts, but works on plain
documents so any indexed entry (skill, guide, knowledge note) can be ranked.

Queries are expected in English; common English and German function words are
ignored unless a query consists of nothing else.
"""

from __future__ import annotations

import functools
import math
import re
from dataclasses import dataclass
from typing import Callable, Iterable, Mapping, Sequence

__all__ = [
    "Document", "Hit", "Ranker", "QueryError", "query_terms", "content_terms", "compounds", "tokens", "stem",
]

# Function words and generic request verbs carry no topic. "once" and "per"
# stay searchable (exactly-once, rate per client). A hyphenated compound that
# contains a stopword ("one-way-hash") is kept whole as an extra term.
STOPWORDS = frozenset("""
    a about above across after again against all also am among an and any are
    around as at be because been before being below between both but by can could
    d did didn do does doesn doing don done down during e each either else etc even ever
    every few find for from further g get gets getting got had has have having he help
    her here hers him his how i if in into is isn it its itself just let like ll m
    make makes making may me might mine more most much must my myself need needs no
    nor not now of off on one only onto or other our ours out over own please re
    really s same shall she should so some something still such t than that the
    their theirs them then there these they thing things this those through to too
    try under until up upon us use used using ve very via want wants was way we were
    what when where whether which while who whom why will with within without won
    would yet you your yours
""".split()) | frozenset("""
    aber auch auf aus bei bitte das dass dein deine dem den der die du ein eine
    einem einen einer eines er fuer für hat ich ihr im ist kann mache machen mein meine
    meinem meinen meiner mich mir mit muss nach oder ob sich sie sind soll uns
    unser unsere und vom von warum was weil wenn werden wie wir wird wo zu zum zur
""".split())

# Distinct words stem() keeps memoised. Catalogs are re-indexed on every MCP
# call, so the same words are stemmed again each time; the bound caps memory.
STEM_CACHE_SIZE = 1 << 16
_VOWELS = frozenset("aeiouy")
_KEEP_DOUBLE = frozenset("lsz")
_WORD = re.compile(r"[^\W_]+")
_COMPOUND = re.compile(r"[^\W_]+(?:-[^\W_]+)+")

EXACT_POINTS, STEM_POINTS = 5, 4
WEIGHTS = {"id": 8, "tags": 6, "description": 5, "example": 4, "body": 1}
FIELD_ORDER = ("id", "tags", "description", "example", "body")
METADATA_FIELDS = 3  # id, tags, description count for coverage
PRIMARY_BONUS = 2
BODY_ONLY_CUTOFF = 0.5
# Above this catalog size, effective N for IDF grows with sqrt(N) so multi-domain
# growth does not compress rare-vs-common term contrast toward 1.0.
IDF_REFERENCE_DOCS = 200


class QueryError(ValueError):
    """The query has no searchable word."""


def tokens(value: str) -> set[str]:
    return set(_WORD.findall(value.casefold()))


@functools.lru_cache(maxsize=STEM_CACHE_SIZE)
def stem(token: str) -> str:
    """Light, deterministic suffix folding applied to query and index alike."""
    if len(token) <= 3 or not token.isalpha():
        return token
    if token.endswith(("ies", "ied")) and len(token) > 4:
        token = token[:-3] + "y"
    elif token.endswith("sses"):
        token = token[:-2]
    elif token.endswith(("xes", "zes", "ches", "shes")):
        token = token[:-2]
    elif token.endswith("s") and not token.endswith(("ss", "us")) and len(token) > 4:
        token = token[:-1]
    for suffix, minimum in (("ing", 3), ("ed", 3), ("ly", 4)):
        base = token[:-len(suffix)]
        if (token.endswith(suffix) and len(base) >= minimum and _VOWELS & set(base)
                and not (suffix == "ed" and base.endswith("e"))):
            if (suffix != "ly" and len(base) > 3 and base[-1] == base[-2]
                    and base[-1] not in _VOWELS | _KEEP_DOUBLE):
                base = base[:-1]
            token = base
            break
    if len(token) > 4 and token.endswith("e"):
        token = token[:-1]
    return token


def content_terms(found: set[str]) -> dict[str, str]:
    """Map each token that is not a stopword to its stem."""
    return {token: stem(token) for token in found if token not in STOPWORDS}


def compounds(value: str) -> dict[str, str]:
    """Hyphenated words that contain a stopword, mapped to their stemmed phrase.

    tokens() splits "one-way-hash" into one, way and hash and the stopword
    filter keeps only "hash"; the whole compound is kept as an extra term that
    matches its parts in a row, so the skill naming the concept ranks first.
    """
    found = {}
    for compound in _COMPOUND.findall(value.casefold()):
        parts = compound.split("-")
        if STOPWORDS.intersection(parts):
            found[compound] = " ".join(stem(part) for part in parts)
    return found


def query_terms(query: str) -> dict[str, str]:
    """Map each searchable query term to its stem; raises QueryError if none."""
    found = tokens(query)
    if not found:
        raise QueryError("query must contain a word or number")
    terms = content_terms(found)
    if not terms:  # a query made only of stopwords still matches them
        return {token: stem(token) for token in found}
    return {**terms, **compounds(query)}


def _phrase(segments: list[list[str]], word: Callable[[str], str]) -> str:
    return "".join(f" {' '.join(map(word, words))} |" for words in segments)


@dataclass(frozen=True)
class _Field:
    weight: int
    exact: frozenset
    stems: frozenset
    # The text the field was built from. The phrase texts used for compound
    # terms are derived from it only when a query has one, so ordinary searches
    # do not pay for them on every catalog load.
    source: str

    @classmethod
    def of(cls, text: str, weight: int) -> "_Field":
        found = tokens(text)
        return cls(weight, frozenset(found), frozenset(stem(t) for t in found), text)

    @functools.cached_property
    def _segments(self) -> list:
        # Words in order; punctuation other than hyphens ends a segment, so a
        # phrase never spans two tags or sentences.
        return [words for part in re.split(r"[^\w\s-]|_", self.source.casefold())
                if (words := _WORD.findall(part))]

    @functools.cached_property
    def text(self) -> str:
        return _phrase(self._segments, str)

    @functools.cached_property
    def stem_text(self) -> str:
        return _phrase(self._segments, stem)

    def match(self, token: str, token_stem: str) -> int:
        if "-" in token:
            if f" {token.replace('-', ' ')} " in self.text:
                return EXACT_POINTS
            return STEM_POINTS if f" {token_stem} " in self.stem_text else 0
        if token in self.exact:
            return EXACT_POINTS
        return STEM_POINTS if token_stem in self.stems else 0


@dataclass(frozen=True)
class Document:
    """Searchable text of one entry. tags keep their order: the first tag is
    the entry's own name for its topic and earns the primary bonus."""

    id: str
    tags: Sequence[str] = ()
    description: str = ""
    example: str = ""
    body: str = ""
    name: str = ""  # text of the identifier field; defaults to id


@dataclass(frozen=True)
class Hit:
    id: str
    score: int
    matched_terms: list
    coverage: int


class Ranker:
    """Ranks a fixed set of documents; field indexes are built once."""

    def __init__(self, documents: Iterable[Document]):
        self._fields: dict[str, tuple] = {}
        self._primary: dict[str, _Field] = {}
        for doc in documents:
            name = doc.name or doc.id
            texts = (name, ", ".join(doc.tags), doc.description, doc.example or "", doc.body)
            self._fields[doc.id] = tuple(
                _Field.of(text, WEIGHTS[field_name]) for field_name, text in zip(FIELD_ORDER, texts)
            )
            self._primary[doc.id] = _Field.of(", ".join([name, *list(doc.tags)[:1]]), 0)
        self._rarity: dict[str, int] = {}

    def __len__(self) -> int:
        return len(self._fields)

    def _term_rarity(self, token: str, token_stem: str) -> int:
        rarity = self._rarity.get(token_stem)
        if rarity is None:
            frequency = sum(
                any(field.match(token, token_stem) for field in fields[:-1])
                for fields in self._fields.values()
            )
            total = len(self._fields)
            effective = float(total) if total <= IDF_REFERENCE_DOCS else math.sqrt(IDF_REFERENCE_DOCS * total)
            effective = max(effective, float(frequency))
            rarity = round(100 * (1 + math.log((effective + 1) / (frequency + 1))))
            self._rarity[token_stem] = rarity
        return rarity

    def rank(self, terms: Mapping[str, str], candidates: Iterable[str] | None = None) -> list[Hit]:
        """Hits sorted by score, then metadata coverage, then id."""
        ids = list(self._fields) if candidates is None else [i for i in candidates if i in self._fields]
        hits: list[Hit] = []
        body_only: dict[str, bool] = {}
        for doc_id in ids:
            fields = self._fields[doc_id]
            primary = self._primary[doc_id]
            covered: set[str] = set()
            matched: list[str] = []
            score = 0
            only_body = True
            for token, token_stem in terms.items():
                matches = [field.match(token, token_stem) for field in fields]
                points = [m * field.weight for m, field in zip(matches, fields) if m]
                if not points:
                    continue
                matched.append(token)
                points.append(PRIMARY_BONUS * primary.match(token, token_stem))
                score += (max(points) + len(points) - 2 + points[-1]) * self._term_rarity(token, token_stem)
                if any(matches[:-1]):
                    only_body = False
                if any(matches[:METADATA_FIELDS]):
                    covered.add(token)
            if not matched:
                continue
            hits.append(Hit(doc_id, (score + 50) // 100, sorted(matched), len(covered)))
            body_only[doc_id] = only_body
        if len(terms) > 1 and hits:
            best = max(hit.score for hit in hits)
            hits = [hit for hit in hits if not body_only[hit.id] or hit.score >= best * BODY_ONLY_CUTOFF]
        hits.sort(key=lambda hit: (-hit.score, -hit.coverage, hit.id))
        return hits
