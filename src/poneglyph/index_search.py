"""Search v2 for the skill index: mixed German/English queries, synonyms, typos, stems.

Everything is deterministic and runs on the standard library only; no model and
no network call happens per search. The pieces:

* fold(): casefold plus umlaut folding (ae/oe/ue/ss) and accent stripping, applied
  to queries and documents alike, so "Kleidung", "kleidung" and "für"/"fuer" meet.
* stem(): a light English + German suffix stemmer (plural, -ing/-ed, -ung, -en, ...).
* A lexicon (src/poneglyph/data/synonyms.json per entry id and glossary.json with
  English/German pairs). update writes each entry's expansion terms into the index
  (expansions()); a hit on an expansion scores below a hit on the entry's own words.
* Typos: a query word that is not in the metadata vocabulary is matched against it
  with optimal-string-alignment (Damerau-Levenshtein) distance 1, or 2 for long words.
* German compounds: an unknown long word is split into two known parts.
* Real skills rank above guides and notes; drafts and superseded notes rank lower.

The MCP catalog (skill_list/skill_search/skill_open) keeps its own ranker in
poneglyph.search, so its results stay byte-compatible for MCP hosts.
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from poneglyph.search import QueryError
from poneglyph.search import stem as _english_stem
from poneglyph.sources import config_dir

__all__ = [
    "fold", "words", "stem", "Lexicon", "load_lexicon", "expansions", "IndexRanker", "osa_distance",
    "split_compound", "lexicon_dirs", "query_words", "synonym_words", "lexicon_files", "MAX_QUERY_CHARS", "DATA_DIR", "entry_flags", "body_vocabulary",
]

DATA_DIR = Path(__file__).parent / "data"

_FOLD = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "æ": "ae", "ø": "o", "œ": "oe"})
_WORD = re.compile(r"[a-z0-9]+")

STOPWORDS = frozenset("""
    a about above after again all also am an and any are as at be because been before being
    below between both but by can could did do does doing done down during each either else
    etc even ever every few for from further get gets getting got had has have having he help
    her here him his how i if in into is it its itself just let like may me might more most much
    must my need needs no nor not now of off on onto or other our out over own please really
    same shall she should so some something such than that the their them then there these
    they thing things this those through to too under until up upon us use used using very via
    want wants was way we were what when where whether which while who whom why will with
    d ll m re s t ve
    within without would yet you your yours skill skills
    aber alle allem allen aller alles als also am an andere anderen auch auf aus bei beim bin
    bis bitte brauch brauche brauchst da damit dann das dass dein deine deinem deinen dem den
    denn der des dich die dies diese diesem diesen dieser dir doch dort du durch ein eine einem
    einen einer eines einfach er es etwas euch fuer gibt hab habe haben hat hatte ich ihm ihn
    ihr ihre im in ist ja jetzt kann kannst kein keine man mal mehr mein meine meinem meinen
    meiner mich mir mit moechte muss musst nach nicht noch nun nur ob oder ohne schon sein
    seine sich sie sind so soll sollte sowie ueber um und uns unser unsere unter vom von vor
    war waere warum was weil welche welcher welches wenn wer werden wie wieder will wir wird
    wo wollen zu zum zur geht gehts gerade irgendwie halt eben ganz sehr statt anstatt soll
    sollen damit dabei dafuer davon wieso weshalb welchen jemand immer
""".split())

# Field weights: own words of an entry, then expansion terms, then body text.
WEIGHTS = {"id": 10.0, "title": 6.0, "tags": 6.0, "description": 5.5, "example": 4.0, "synonym": 4.5,
           "expansion": 3.0, "body": 1.6}
META_FIELDS = ("id", "title", "tags", "description", "example")
STEM_FACTOR = 0.85
FUZZY_FACTOR = 0.6
GLOSSARY_FACTOR = 0.7
COMPOUND_FACTOR = 0.7
KIND_FACTOR = {"skill": 1.35, "guide": 1.0, "knowledge": 0.9}
DRAFT_FACTOR = 0.6
SUPERSEDED_FACTOR = 0.35
BODY_ONLY_CUTOFF = 0.3
MULTI_FIELD_BONUS = 0.25
# Long tag lists (some library skills carry 100+ tags) match many generic words;
# their weight shrinks with the square root of the list length beyond this size.
TAG_LIST_SIZE = 20
MIN_TAG_FACTOR = 0.5
BODY_SATURATION = 4.0
MAX_BODY_CHARS = 200_000
MAX_QUERY_CHARS = 1000  # same bound as the MCP skill_search query
MAX_QUERY_TOKEN = 64  # longer words are not words; they are ignored
MAX_QUERY_TERMS = 32
IDF_CACHE_LIMIT = 4096
OWN_FIELDS = ("id", "title", "tags", "description", "example")
DIRECT_FIELDS = OWN_FIELDS + ("synonym",)
GENERIC_SHARE = 0.10  # up to GENERIC_REFERENCE_ENTRIES, a stem in this share of the entries' own words names no topic
GENERIC_REFERENCE_ENTRIES = 80  # above this size the cutoff grows with the square root of the size (see _generic)
GENERIC_WORDS = (
    "write make create build add fix use check find get set run show handle manage improve change update new "
    "best good better how what why which when where need want help please tell give "
    "schreiben schreib erstellen erstell machen mach bauen nutzen verwenden finden suchen zeigen "
    "wie was warum welche wann wo brauche will hilf bitte neue neu beste gut besser "
    "datei dateien fehler test tests design api file files error errors "
    "erkennen verhindern vermeiden beheben loesen verbessern absichern").split()
# No-match gate (see IndexRanker.is_confident). Scores are those of a 149-entry index; they are
# scaled to the size of the actual index because the IDF part of a score grows with it.
GATE_MIN_ENTRIES = 30  # a smaller index has too few entries to confuse: every ranked hit is returned
REFERENCE_ENTRIES = 149
# Above this index size, effective N for IDF and _score_scale grows with sqrt(N)
# so multi-domain growth preserves rare-vs-common contrast and no-match gate calibration.
IDF_DAMPING_START = 700
SINGLE_TERM_MIN_SCORE = 500  # a lone topic word must name the entry (id, title, tags)
ONE_MATCH_MIN_SCORE = 450  # several topic words but only one of them names the entry
LONG_QUERY_TERMS = 4  # longer questions routinely contain words no entry uses
LONG_QUERY_MIN_SCORE = 250
TWO_MATCH_MIN_SCORE = 215  # two topic words still need a minimum score to rule out coincidental hits
STRONG_FIELDS = ("id", "title", "tags", "synonym")  # a typo repair names an entry only through these
SHORT_TOKEN = 2  # tokens up to this length ("go", "c", "js") are context, not a topic
PHRASE_MIN_WORDS = 2  # query words that spell consecutive words of an entry's id name it ("cross site scripting")
SUPPORT_MIN_SCORE = 250  # one topic word plus a common word of the entry's id or title ("cache" + invalidation)
WEAK_SCORE = 500  # a returned hit below this scaled score is marked low confidence
NO_TOPIC_MIN_SCORE = 500  # only common words ("read your writes"): a high score or no answer
EXACT_BONUS = 200.0

_DRAFT_BASE = (r"entwurf, wartet", r"status: (?:entwurf|draft)")
_SUPERSEDED_BASE = (r"\(ersetzt\)", r"^ersetzt am ", r"\bsuperseded by\b", r"heisst seit .* \*\*", r"nicht mehr verwenden")


@functools.lru_cache(maxsize=1 << 16)
def fold(text: str) -> str:
    """Casefold, fold German umlauts to ae/oe/ue/ss and drop other accents."""
    if not text.isascii():
        text = unicodedata.normalize("NFKC", text)  # decomposed and precomposed spellings meet
    text = text.casefold().translate(_FOLD)
    if text.isascii():
        return text
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


_WORD_FINDALL = _WORD.findall
_EMPTY_FS: frozenset[str] = frozenset()


def words(text: str) -> list[str]:
    if not text:
        return []
    return _WORD_FINDALL(text.lower() if text.isascii() else fold(text))


_DE_SUFFIXES = ("ungen", "heiten", "keiten", "ung", "heit", "keit", "lich", "isch", "ern", "en", "er", "es", "em", "e", "n", "s")
_DE_SUFFIXES_BY_LAST: dict[str, tuple[tuple[str, int], ...]] = {}
for _suf in _DE_SUFFIXES:
    _DE_SUFFIXES_BY_LAST[_suf[-1]] = _DE_SUFFIXES_BY_LAST.get(_suf[-1], ()) + ((_suf, len(_suf)),)


@functools.lru_cache(maxsize=1 << 16)
def stem(token: str) -> str:
    """Light English + German stemmer on folded tokens (deterministic, lossy)."""
    n = len(token)
    if n <= 3 or not token.isalpha():
        return token
    if n == 4 and token[-1] == "s" and token[-2] not in ("s", "u", "i"):
        return token[:-1]  # bugs, logs, jobs
    token = _english_stem(token)
    for _ in range(2):
        candidates = _DE_SUFFIXES_BY_LAST.get(token[-1])
        if not candidates:
            break
        tlen = len(token)
        for suffix, slen in candidates:
            if tlen - slen >= 4 and token.endswith(suffix):
                token = token[:-slen]
                break
        else:
            break
    return token


_GENERIC_WORD_STEMS = frozenset(stem(w) for w in GENERIC_WORDS)


def osa_distance(a: str, b: str, limit: int) -> int:
    """Optimal string alignment distance (Damerau-Levenshtein without repeated edits), capped at limit+1."""
    if a == b:
        return 0
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    previous2: list[int] = []
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i] + [0] * len(b)
        low = current[0]
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            value = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
            if i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == cb:
                value = min(value, previous2[j - 2] + 1)
            current[j] = value
            low = min(low, value)
        if low > limit:
            return limit + 1
        previous2, previous = previous, current
    return min(previous[-1], limit + 1)


def _max_typos(token: str) -> int:
    if len(token) < 5:
        return 0
    return 1 if len(token) < 10 else 2


# -- lexicon ----------------------------------------------------------------

def _clean_terms(values: Any) -> list[str]:
    """Keep only plain short terms (letters, digits, spaces, hyphens)."""
    if not isinstance(values, list):
        return []
    kept = []
    for value in values:
        if not isinstance(value, str):
            continue
        value = " ".join(value.split())
        if 1 < len(value) <= 60 and re.fullmatch(r"[\w .'/+#&-]+", value) and len(value.split()) <= 5:
            kept.append(value)
    return list(dict.fromkeys(kept))


@dataclass
class Lexicon:
    synonyms: dict[str, list[str]] = field(default_factory=dict)
    # stem -> set of folded translation words (both directions)
    translations: dict[str, set[str]] = field(default_factory=dict)
    fingerprint: str = ""
    draft_patterns: tuple = ()  # extra regular expressions (on folded text) that mark an unreviewed draft
    superseded_patterns: tuple = ()
    _sorted_cache: dict[str, tuple[str, ...]] = field(default_factory=dict, repr=False, compare=False)

    def translate(self, token: str) -> set[str]:
        return self.translations.get(stem(fold(token)), set())

    def translate_sorted(self, token: str) -> tuple[str, ...]:
        cached = self._sorted_cache.get(token)
        if cached is not None:
            return cached
        result = tuple(sorted(self.translations.get(stem(fold(token)), ())))
        self._sorted_cache[token] = result
        return result


def _read_snapshot(path: Path, digest) -> Any:
    """Read a data file once: the bytes that are hashed are the bytes that are parsed."""
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    digest.update(path.name.encode() + b"\0" + raw)
    try:
        return json.loads(raw.decode("utf-8"))
    except ValueError:
        return None


def lexicon_dirs(directory: Path | None = None) -> list[Path]:
    """The packaged data directory plus the optional <config dir>/lexicon of the machine."""
    if directory is not None:
        return [directory]
    return [DATA_DIR, config_dir() / "lexicon"]


def _lexicon_paths(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted([*directory.glob("synonyms*.json"), *directory.glob("glossary*.json"), *directory.glob("flags*.json")])


def lexicon_files(directory: Path | None = None) -> tuple:
    """Cheap change signature of the lexicon data files (name, size, mtime)."""
    found = []
    for folder in lexicon_dirs(directory):
        for path in _lexicon_paths(folder):
            try:
                info = path.stat()
            except OSError:
                continue
            found.append((str(path) if folder != DATA_DIR else path.name, info.st_size, info.st_mtime_ns))
    return tuple(found)


def _clean_patterns(values: Any) -> list[str]:
    """Regular expressions from a flags file: short strings that compile."""
    kept = []
    for value in values if isinstance(values, list) else []:
        if isinstance(value, str) and 0 < len(value) <= 200:
            try:
                re.compile(value)
            except (re.error, OverflowError):
                continue
            kept.append(value)
    return kept


def load_lexicon(directory: Path | None = None) -> Lexicon:
    """Synonyms, glossary and status flags from the packaged data and <config dir>/lexicon."""
    digest = hashlib.sha256()
    synonyms: dict[str, list[str]] = {}
    translations: dict[str, set[str]] = {}
    draft: list[str] = []
    superseded: list[str] = []
    for folder in lexicon_dirs(directory):
        for path in (p for p in _lexicon_paths(folder) if p.name.startswith("synonyms")):
            data = _read_snapshot(path, digest)
            if isinstance(data, dict):
                for key, values in data.items():
                    if isinstance(key, str) and not key.startswith("_"):
                        synonyms.setdefault(key, [])
                        synonyms[key] = list(dict.fromkeys(synonyms[key] + _clean_terms(values)))
        for path in (p for p in _lexicon_paths(folder) if p.name.startswith("glossary")):
            data = _read_snapshot(path, digest)
            pairs = data.get("pairs", []) if isinstance(data, dict) else data
            for pair in pairs if isinstance(pairs, list) else []:
                if not isinstance(pair, dict):
                    continue
                english = _clean_terms([pair.get("en")] if isinstance(pair.get("en"), str) else pair.get("en"))
                german = _clean_terms([pair.get("de")] if isinstance(pair.get("de"), str) else pair.get("de"))
                if not english or not german:
                    continue
                for side, other in ((english, german), (german, english)):
                    other_words = {w for term in other for w in words(term) if w not in STOPWORDS}
                    for term in side:
                        term_words = [w for w in words(term) if w not in STOPWORDS]
                        if len(term_words) == 1:  # only single words are looked up
                            translations.setdefault(stem(term_words[0]), set()).update(other_words)
        for path in (p for p in _lexicon_paths(folder) if p.name.startswith("flags")):
            data = _read_snapshot(path, digest)
            if isinstance(data, dict):
                draft += _clean_patterns(data.get("draft"))
                superseded += _clean_patterns(data.get("superseded"))
    return Lexicon(synonyms, translations, digest.hexdigest(), tuple(dict.fromkeys(draft)),
                   tuple(dict.fromkeys(superseded)))


def _meta_words(entry: Mapping[str, Any]) -> list[str]:
    headings = " ".join(line.lstrip("#") for line in (entry.get("body") or "").splitlines()[:400]
                        if line.startswith("#"))
    text = " ".join([entry["id"].replace("-", " "), entry.get("title") or "", " ".join(entry.get("tags") or []),
                     entry.get("description") or "", entry.get("example_task") or "", headings])
    return [w for w in words(text) if w not in STOPWORDS]


def synonym_words(entry: Mapping[str, Any], lexicon: Lexicon) -> list[str]:
    """Words of the synonym terms listed for this entry id in the lexicon."""
    found: list[str] = []
    for term in lexicon.synonyms.get(entry["id"], []):
        found.extend(w for w in words(term) if w not in STOPWORDS)
    return list(dict.fromkeys(found))


_VOCAB_WORD_FINDALL = re.compile(r"(?<![a-z0-9])[a-z]{5,}(?![a-z0-9])").findall


def expansions(entry: Mapping[str, Any], lexicon: Lexicon) -> list[str]:
    """Glossary translations of an entry's metadata words (weighted below synonyms)."""
    found: list[str] = []
    translate_sorted = lexicon.translate_sorted
    for word in _meta_words(entry):
        found.extend(translate_sorted(word))
    return list(dict.fromkeys(found))


def body_vocabulary(bodies: Iterable[str]) -> list[str]:
    """Sorted folded words (length 5+) that occur in the given texts; stored by update."""
    found: set[str] = set()
    for body in bodies:
        if not body:
            continue
        snippet = body[:MAX_BODY_CHARS]
        found.update(_VOCAB_WORD_FINDALL(snippet.lower() if snippet.isascii() else fold(snippet)))
    return sorted(found)


@functools.lru_cache(maxsize=32)
def _status_pattern(base: tuple, extra: tuple) -> "tuple[re.Pattern[str], ...]":
    # compiled one by one: inline flags or repeated group names cannot clash across patterns
    return tuple(re.compile(pattern) for pattern in (*base, *extra))


def entry_flags(entry: Mapping[str, Any], lexicon: Lexicon | None = None) -> dict[str, bool]:
    """Status of a note from its title and first lines: unreviewed draft or superseded.

    The lexicon may add site-specific markers (flags*.json in the lexicon directories)."""
    head = fold("\n".join([entry.get("title") or "", *(entry.get("body") or "").splitlines()[:12]]))
    draft = _status_pattern(_DRAFT_BASE, lexicon.draft_patterns if lexicon else ())
    superseded = _status_pattern(_SUPERSEDED_BASE, lexicon.superseded_patterns if lexicon else ())
    return {"draft": any(p.search(head) for p in draft),
            "superseded": any(p.search(head) for p in superseded)}


# -- query ------------------------------------------------------------------

@dataclass(frozen=True)
class _Alt:
    token: str
    stem: str
    factor: float
    exact_ok: bool = True  # fuzzy and glossary alternatives also match exactly
    kind: str = "query"  # "query" (the typed word), "fuzzy" (typo repair) or "glossary" (translation)


@dataclass
class _Term:
    text: str
    weight: float
    alts: list


def query_words(query: str) -> list[str]:
    """Distinct searchable words of a query (bounded: length, word size and word count)."""
    if len(query) > MAX_QUERY_CHARS:
        raise QueryError(f"query must be at most {MAX_QUERY_CHARS} characters")
    found = [w for w in words(query) if len(w) <= MAX_QUERY_TOKEN]
    if not found:
        raise QueryError("query must contain a word or number")
    content = [w for w in found if w not in STOPWORDS]
    return list(dict.fromkeys(content or found))[:MAX_QUERY_TERMS]


def split_compound(token: str, known) -> list[str] | None:
    """Split an unknown German compound into two known parts (with an optional linking s)."""
    if len(token) < 8:
        return None
    best = None
    for cut in range(4, len(token) - 3):
        left, right = token[:cut], token[cut:]
        for head in (left, left[:-1] if left.endswith("s") and len(left) > 4 else None):
            if head and known(head) and known(right):
                if best is None or abs(len(head) - len(right)) < abs(len(best[0]) - len(best[1])):
                    best = (head, right)
    return list(best) if best else None


# -- ranker -----------------------------------------------------------------

class _Doc:
    __slots__ = ("key", "id", "fields", "body_counts", "factor", "id_words", "id_stems", "id_text",
                 "all_meta_stems", "tag_factor", "shadowed", "lead")

    def __init__(self, key, id_, fields, body_counts, factor, id_words, all_meta_stems=None):
        self.key, self.id, self.fields, self.body_counts, self.factor = key, id_, fields, body_counts, factor
        self.id_words = id_words
        self.id_stems = tuple(map(stem, id_words))
        self.id_text = " ".join(id_words)
        if all_meta_stems is not None:
            self.all_meta_stems = all_meta_stems
        else:
            self.all_meta_stems = _EMPTY_FS.union(*(stems for _, stems in fields.values()))
        self.tag_factor = 1.0
        self.shadowed = False
        self.lead = ""


def generic_cutoff(size: int) -> float:
    """Entries a stem must appear in (own words) to count as common rather than a topic word.

    A fixed share stops working as the index grows: a topic word such as "password" is shared by
    more entries, but by a smaller share of them. Up to GENERIC_REFERENCE_ENTRIES the cutoff is
    GENERIC_SHARE of the entries; above it the cutoff grows with the square root of the size.
    """
    size = max(1, size)
    return GENERIC_SHARE * min(size, math.sqrt(GENERIC_REFERENCE_ENTRIES * size))


class IndexRanker:
    """Ranks skill index entries; expects entries with an "expansions" list (see expansions())."""

    def __init__(self, entries: Iterable[Mapping[str, Any]], lexicon: Lexicon | None = None,
                 body_vocabulary: Iterable[str] | None = None):
        self.lexicon = lexicon or Lexicon()
        self._body_vocab = frozenset(body_vocabulary) if body_vocabulary is not None else None
        docs: dict[str, _Doc] = {}
        bodies: dict[str, str] = {}
        meta_vocab: set[str] = set()
        meta_stems: set[str] = set()
        meta_vocab_update = meta_vocab.update
        meta_stems_update = meta_stems.update
        stem_fn = stem
        words_fn = words
        empty_fs = _EMPTY_FS
        union_fs = empty_fs.union
        kind_factor_get = KIND_FACTOR.get

        for entry in entries:
            key = entry["key"]
            entry_id = entry["id"]
            id_words = words_fn(entry_id)
            title = entry.get("title")
            tags_raw = entry.get("tags") or ()
            cats_raw = entry.get("categories") or ()
            if tags_raw or len(cats_raw) > 1:
                tags_text = " ".join(tags_raw) + (" " + " ".join(cats_raw[1:]) if len(cats_raw) > 1 else "")
                tags_exact = frozenset(words_fn(tags_text))
            else:
                tags_exact = empty_fs
            desc = entry.get("description")
            example = entry.get("example_task")
            syns_raw = entry.get("synonyms")
            exps_raw = entry.get("expansions")

            id_exact = frozenset(id_words) if id_words else empty_fs
            title_exact = frozenset(words_fn(title)) if title else empty_fs
            desc_exact = frozenset(words_fn(desc)) if desc else empty_fs
            ex_exact = frozenset(words_fn(example)) if example else empty_fs
            try:
                syn_exact = frozenset(syns_raw) if syns_raw else empty_fs
                syn_stems = frozenset(map(stem_fn, syn_exact)) if syn_exact else empty_fs
            except TypeError:
                syn_exact = frozenset(w for w in (syns_raw or ()) if isinstance(w, str))
                syn_stems = frozenset(map(stem_fn, syn_exact)) if syn_exact else empty_fs
            try:
                exp_exact = frozenset(exps_raw) if exps_raw else empty_fs
                exp_stems = frozenset(map(stem_fn, exp_exact)) if exp_exact else empty_fs
            except TypeError:
                exp_exact = frozenset(w for w in (exps_raw or ()) if isinstance(w, str))
                exp_stems = frozenset(map(stem_fn, exp_exact)) if exp_exact else empty_fs

            id_stems = frozenset(map(stem_fn, id_exact)) if id_exact else empty_fs
            title_stems = frozenset(map(stem_fn, title_exact)) if title_exact else empty_fs
            tags_stems = frozenset(map(stem_fn, tags_exact)) if tags_exact else empty_fs
            desc_stems = frozenset(map(stem_fn, desc_exact)) if desc_exact else empty_fs
            ex_stems = frozenset(map(stem_fn, ex_exact)) if ex_exact else empty_fs

            fields = {
                "id": (id_exact, id_stems),
                "title": (title_exact, title_stems),
                "tags": (tags_exact, tags_stems),
                "description": (desc_exact, desc_stems),
                "example": (ex_exact, ex_stems),
                "synonym": (syn_exact, syn_stems),
                "expansion": (exp_exact, exp_stems),
            }
            meta_vocab_update(id_exact, title_exact, tags_exact, desc_exact, ex_exact, syn_exact, exp_exact)
            doc_stems = union_fs(id_stems, title_stems, tags_stems, desc_stems, ex_stems, syn_stems, exp_stems)
            meta_stems_update(doc_stems)

            factor = kind_factor_get(entry.get("kind") or "", 1.0)
            if entry.get("superseded"):
                factor *= SUPERSEDED_FACTOR
            elif entry.get("draft"):
                factor *= DRAFT_FACTOR
            doc = docs[key] = _Doc(key, entry_id, fields, None, factor, id_words, doc_stems)
            doc.shadowed = bool(entry.get("shadowed_by"))
            if tags_raw:
                lead = words_fn(tags_raw[0])
                doc.lead = lead[0] if len(lead) == 1 else ""  # a one-word first tag names the topic ("ssrf")
            tag_count = len(tags_raw)
            if tag_count > TAG_LIST_SIZE:
                doc.tag_factor = max(MIN_TAG_FACTOR, math.sqrt(TAG_LIST_SIZE / tag_count))
            body = entry.get("body")
            bodies[key] = body[:MAX_BODY_CHARS] if body else ""
        self.docs = docs
        self._bodies = bodies
        self.meta_vocab = {t for t in meta_vocab if t.isalpha()}
        self.meta_stems = meta_stems
        self._meta_postings: dict[str, set[str]] = {}
        self._idf_cache: dict[str, float] = {}
        self._body_postings_cache: dict[str, dict[str, int]] = {}
        self._folded_bodies: dict[str, str] = {}
        self._generic_stems: frozenset | None = None
        self._direct_vocab: tuple | None = None
        self._by_length: dict[int, list[str]] | None = None
        self._bigrams: dict[str, frozenset] = {}

    def __len__(self) -> int:
        return len(self.docs)

    # body statistics are built lazily: most queries hit metadata first
    def _body_count(self, doc: _Doc, stem_: str) -> int:
        if doc.body_counts is not None:
            return doc.body_counts.get(stem_, 0)
        folded = self._folded_bodies.get(doc.key)
        if folded is None:
            raw = self._bodies.get(doc.key, "")
            folded = raw.lower() if raw.isascii() else fold(raw)
            self._folded_bodies[doc.key] = folded
        needle = stem_[:-1] if stem_.endswith("y") and len(stem_) >= 2 else stem_
        if needle not in folded:
            return 0
        return self._body(doc).get(stem_, 0)

    def _body(self, doc: _Doc) -> dict[str, int]:
        if doc.body_counts is None:
            folded = self._folded_bodies.get(doc.key)
            if folded is None:
                raw = self._bodies.get(doc.key, "")
                folded = raw.lower() if raw.isascii() else fold(raw)
                self._folded_bodies[doc.key] = folded
            counts: dict[str, int] = {}
            for token, n in Counter(_WORD.findall(folded)).items():
                if token in STOPWORDS:
                    continue
                key = stem(token)
                counts[key] = counts.get(key, 0) + n
            doc.body_counts = counts
        return doc.body_counts

    def _body_hits_for_stem(self, stem_: str) -> dict[str, int]:
        """Cached mapping of doc key -> body stem count for all docs whose body contains stem_."""
        cached = self._body_postings_cache.get(stem_)
        if cached is not None:
            return cached
        hits: dict[str, int] = {}
        for key, doc in self.docs.items():
            count = self._body_count(doc, stem_)
            if count:
                hits[key] = count
        if len(self._body_postings_cache) >= IDF_CACHE_LIMIT:
            self._body_postings_cache.clear()
        self._body_postings_cache[stem_] = hits
        return hits

    def _in_bodies(self, token: str) -> bool:
        """A real word somewhere in the index is not treated as a typo."""
        if self._body_vocab is None:
            self._body_vocab = frozenset(body_vocabulary(self._bodies.values()))
        return token in self._body_vocab

    def _known(self, token: str) -> bool:
        return token in self.meta_vocab or stem(token) in self.meta_stems

    def _fuzzy(self, token: str) -> list[str]:
        limit = _max_typos(token)
        if not limit:
            return []
        if self._by_length is None:
            self._by_length = {}
            for word in self.meta_vocab:
                if len(word) >= 4:
                    self._by_length.setdefault(len(word), []).append(word)
        grams = frozenset(token[i:i + 2] for i in range(len(token) - 1))
        need = len(grams) - 3 * limit
        best: dict[str, int] = {}
        for length in range(len(token) - limit, len(token) + limit + 1):
            for word in self._by_length.get(length, ()):
                other = self._bigrams.get(word)
                if other is None:
                    other = self._bigrams[word] = frozenset(word[i:i + 2] for i in range(len(word) - 1))
                if len(grams & other) < need:
                    continue
                distance = osa_distance(token, word, limit)
                if distance <= limit:
                    best[word] = distance
        if not best:
            return []
        closest = min(best.values())
        return sorted(w for w, d in best.items() if d == closest)[:6]

    def _terms(self, query: str) -> list[_Term]:
        terms: list[_Term] = []
        for token in query_words(query):
            alts = [_Alt(token, stem(token), 1.0)]
            if not self._known(token) and token.isalpha() and not self._in_bodies(token):
                fuzzy = self._fuzzy(token)
                alts += [_Alt(w, stem(w), FUZZY_FACTOR, kind="fuzzy") for w in fuzzy]
                if not fuzzy:
                    parts = split_compound(token, self._known)
                    if parts:
                        for part in parts:
                            part_alts = [_Alt(part, stem(part), 1.0)]
                            for translated in sorted(self.lexicon.translate(part)):
                                if translated != part:
                                    part_alts.append(_Alt(translated, stem(translated), GLOSSARY_FACTOR, kind="glossary"))
                            part_seen: dict[tuple, _Alt] = {}
                            for alt in part_alts:
                                key = (alt.token, alt.stem)
                                if key not in part_seen or part_seen[key].factor < alt.factor:
                                    part_seen[key] = alt
                            terms.append(_Term(part, COMPOUND_FACTOR, list(part_seen.values())))
                        continue
            for alt in list(alts):
                if alt.kind == "fuzzy":
                    continue
                for translated in sorted(self.lexicon.translate(alt.token)):
                    if translated != alt.token:
                        alts.append(_Alt(translated, stem(translated), alt.factor * GLOSSARY_FACTOR, kind="glossary"))
            seen: dict[tuple, _Alt] = {}
            for alt in alts:
                key = (alt.token, alt.stem)
                if key not in seen or seen[key].factor < alt.factor:
                    seen[key] = alt
            terms.append(_Term(token, 1.0, list(seen.values())))
        return terms

    def _meta_hits_for_stem(self, stem_: str) -> set[str] | None:
        if stem_ not in self.meta_stems:
            return None
        cached = self._meta_postings.get(stem_)
        if cached is None:
            cached = {key for key, doc in self.docs.items() if stem_ in doc.all_meta_stems}
            self._meta_postings[stem_] = cached
        return cached

    def _effective_docs(self) -> float:
        total = len(self.docs)
        return float(total) if total <= IDF_DAMPING_START else math.sqrt(IDF_DAMPING_START * total)

    def _idf_for(self, stem_: str) -> float:
        value = self._idf_cache.get(stem_)
        if value is None:
            meta_hits = self._meta_hits_for_stem(stem_)
            df = len(meta_hits) if meta_hits is not None else len(self._body_hits_for_stem(stem_))
            n = max(self._effective_docs(), float(df))
            value = math.log(1 + (n - df + 0.5) / (df + 0.5))
            if len(self._idf_cache) >= IDF_CACHE_LIMIT:
                self._idf_cache.clear()
            self._idf_cache[stem_] = value
        return value

    def _alt_score(self, doc: _Doc, alt: _Alt) -> tuple[float, bool, int]:
        """Best weighted field score of one alternative, whether it came from metadata, and matched field count."""
        if alt.stem in doc.all_meta_stems:
            best = others = 0.0
            field_hits = 0
            for name, (exact, stems) in doc.fields.items():
                if alt.token in exact:
                    points = WEIGHTS[name]
                elif alt.stem in stems:
                    points = WEIGHTS[name] * STEM_FACTOR
                else:
                    continue
                if name == "tags":
                    points *= doc.tag_factor
                field_hits += 1
                others += points
                if points > best:
                    best = points
            if alt.token == doc.lead and alt.kind == "query" and WEIGHTS["id"] > best:
                best = WEIGHTS["id"]
            if best:
                return (best + MULTI_FIELD_BONUS * (others - best)) * alt.factor, True, field_hits
        count = self._body_count(doc, alt.stem)
        if count:
            saturation = min(1.0, math.log1p(count) / math.log1p(BODY_SATURATION))
            return WEIGHTS["body"] * (0.5 + 0.5 * saturation) * alt.factor, False, 1
        return 0.0, False, 0

    def _generic(self) -> frozenset:
        """Stems too common in the entries' own words to identify a topic (see is_confident)."""
        if self._generic_stems is None:
            counts: dict[str, int] = {}
            for doc in self.docs.values():
                seen: set = set()
                for name in OWN_FIELDS:
                    seen |= doc.fields[name][1]
                for item in seen:
                    counts[item] = counts.get(item, 0) + 1
            limit = generic_cutoff(len(self.docs))
            common = {item for item, count in counts.items() if count >= limit and count >= 3}
            self._generic_stems = frozenset(common | {stem(w) for w in GENERIC_WORDS})
        return self._generic_stems

    def _direct_words(self) -> tuple:
        """Exact words and stems of the entries' own fields (plus synonyms): the vocabulary of the topics."""
        if self._direct_vocab is None:
            exact: set = set()
            stems: set = set()
            for doc in self.docs.values():
                for name in DIRECT_FIELDS:
                    exact |= doc.fields[name][0]
                    stems |= doc.fields[name][1]
            self._direct_vocab = (frozenset(exact), frozenset(stems))
        return self._direct_vocab

    def _is_foreign(self, term: _Term, generic: frozenset) -> bool:
        """A topic word of the query that no entry names anywhere (not even via a typo repair)."""
        exact, stems = self._direct_words()
        return not any(alt.token in exact or alt.stem in stems for alt in term.alts if alt.kind != "glossary")

    def _direct_match(self, doc: _Doc, term: _Term, generic: frozenset, *, strong_only: bool = False) -> bool:
        """True when a topic word of the query (or its typo repair or glossary translation) is one of the
        entry's own words. Common words never count, nor do the entry's generated expansion words or the
        words of its example task (an illustration such as "a laptop in Berlin", not its topic). A typo
        repair counts only in the id, title, tags or synonyms: "wetter" is not "setter" in a description."""
        fields = STRONG_FIELDS if strong_only else DIRECT_FIELDS
        for alt in term.alts:
            if alt.stem in generic:
                continue
            for name in fields:
                if name == "example" or (alt.kind == "fuzzy" and name not in STRONG_FIELDS):
                    continue
                exact, stems = doc.fields[name]
                if alt.token in exact or alt.stem in stems:
                    return True
        return False

    def _names_alone(self, doc: _Doc, terms: list) -> bool:
        """A one-word query that is literally one of the entry's id, title, tag or synonym words and not a
        common verb or filler: "ssrf", "retry", "postgres". Such a query names a topic even when many
        entries share the word. With more words, one curated synonym ("datenwettlauf") still names the entry
        when every other word is a common verb or filler or a short language name ("erkennen", "go")."""
        if len(terms) == 1:
            token = terms[0].text
            return stem(token) not in _GENERIC_WORD_STEMS and any(token in doc.fields[name][0] for name in STRONG_FIELDS)
        generic = self._generic()
        topic = [t for t in terms if stem(t.text) not in _GENERIC_WORD_STEMS and len(t.text) > SHORT_TOKEN]
        if len(topic) != 1 or self._is_foreign(topic[0], generic):
            return False
        # a curated term, not a word that is merely part of some entry's name
        return topic[0].text in doc.fields["synonym"][0]

    def _phrase_match(self, doc: _Doc, terms: list, term_stems: list | None = None) -> bool:
        """The query spells a run of consecutive id words of the entry ("cross site scriptng" for
        prevent-cross-site-scripting), none of them a common verb or filler. Words that are individually
        too common to name a topic still name the entry together."""
        id_stems = doc.id_stems
        if len(id_stems) < PHRASE_MIN_WORDS or len(terms) < PHRASE_MIN_WORDS:
            return False
        if term_stems is None:
            term_stems = [{a.stem for a in t.alts if a.kind != "glossary"} for t in terms]
        for i in range(len(terms)):
            for j in range(len(id_stems)):
                k = 0
                while (i + k < len(terms) and j + k < len(id_stems) and id_stems[j + k] in term_stems[i + k]
                       and id_stems[j + k] not in _GENERIC_WORD_STEMS):
                    k += 1
                if k >= PHRASE_MIN_WORDS:
                    return True
        return False

    def _supported(self, doc: _Doc, terms: list, generic: frozenset) -> bool:
        """A common word of the query that is also a word of the entry's id or title ("cache" for
        design-cache-invalidation, "api" for evolve-api-contracts) backs up the topic word that names the entry."""
        own = doc.fields["id"][1] | doc.fields["title"][1]
        return any(stem(t.text) in generic and stem(t.text) in own for t in terms)

    def _score_scale(self) -> float:
        """Size of one rare word's IDF in this index relative to the reference index."""
        def rare(entries: float) -> float:
            return math.log(1 + (max(entries, 1.0) - 0.5) / 1.5)
        return rare(self._effective_docs()) / rare(REFERENCE_ENTRIES)

    def confidence_reason(self, hit: Mapping[str, Any]) -> tuple[bool, str]:
        """Evaluate the confidence gate and return (passed, reason_code)."""
        if hit.get("exact"):
            return True, "exact_id"
        if len(self.docs) < GATE_MIN_ENTRIES:
            return True, "small_index"
        if hit.get("named_alone"):
            return True, "named_alone"
        if hit.get("phrase"):
            return True, "phrase_match"
        found, total = hit.get("specific_hits", 0), hit.get("specific_terms", 0)
        score = hit["score"] / self._score_scale()
        if total == 0:
            return (True, "no_topic_high_score") if score >= NO_TOPIC_MIN_SCORE else (False, "no_topic_below_floor")
        if found < 1:
            return False, "no_topic_match"
        if found >= 2:
            floor = LONG_QUERY_MIN_SCORE if total >= LONG_QUERY_TERMS and found == 2 else TWO_MATCH_MIN_SCORE
            return (True, "two_plus_topics") if score >= floor else (False, "two_plus_topics_below_floor")
        if total == 1:
            return (True, "single_topic_score") if score >= SINGLE_TERM_MIN_SCORE else (False, "single_topic_below_floor")
        if score >= ONE_MATCH_MIN_SCORE and hit.get("strong_topic", True):
            return True, "one_topic_high_score"
        if score >= SUPPORT_MIN_SCORE and hit.get("supported"):
            return True, "supported_topic"
        if total >= LONG_QUERY_TERMS and score >= LONG_QUERY_MIN_SCORE and not hit.get("foreign_terms"):
            return True, "long_query_topic"
        return False, "below_confidence_floor"

    def is_confident(self, hit: Mapping[str, Any]) -> bool:
        """Whether the best hit is a real answer rather than a coincidental word overlap.

        A query is judged by its topic words (those that are not common words such as "write" or "test"):
        the hit must be named by at least one of them in the entry's own fields (id, title, tags,
        description, example task, synonyms), not only through a generated expansion word or a common word
        such as a generic verb ("schreiben" -> "write"). One topic word is enough only when it is the whole query and scores high;
        with several topic words the hit needs two of them or a high score. An entry named by id always
        counts. Hits that fail are not returned by Index.search."""
        return self.confidence_reason(hit)[0]

    def is_weak(self, hit: Mapping[str, Any]) -> bool:
        """Whether a returned hit is only a weak match.

        A hit is weak when it is not named by id, the index has at least GATE_MIN_ENTRIES entries, and its
        score (scaled to the reference corpus like the no-match gate) is below WEAK_SCORE. The gate lets
        hits with a lower score through when two or more topic words name the entry; such hits are the
        ones marked here. Nothing is removed or reordered."""
        if hit.get("exact") or len(self.docs) < GATE_MIN_ENTRIES:
            return False
        return hit["score"] / self._score_scale() < WEAK_SCORE

    def rank(self, query: str, candidates: Sequence[str] | None = None) -> list[dict[str, Any]]:
        terms = self._terms(query)
        keys = list(self.docs) if candidates is None else [k for k in candidates if k in self.docs]
        total_weight = sum(t.weight for t in terms)
        exact = {query.strip().casefold()}
        if re.fullmatch(r"[\w\s-]+", query):  # plain words: "classic style" names classic-style
            exact.add("-".join(words(query)))
        query_set = {t.text for t in terms}
        generic = self._generic()
        seen_specific: set[str] = set()
        specific_terms: list[_Term] = []
        for term in terms:
            term_stem = stem(term.text)
            if term_stem not in generic and term_stem not in seen_specific:
                seen_specific.add(term_stem)
                specific_terms.append(term)
        foreign = sum(1 for t in specific_terms if self._is_foreign(t, generic))
        term_alts = [
            (term, [(alt, self._idf_for(alt.stem), self._meta_hits_for_stem(alt.stem), self._body_hits_for_stem(alt.stem))
                    for alt in term.alts])
            for term in terms
        ]
        active: set[str] = set()
        for _, alts_info in term_alts:
            for _, _, meta_keys, body_hits in alts_info:
                if meta_keys:
                    active.update(meta_keys)
                if body_hits:
                    active.update(body_hits)
        if candidates is not None:
            active &= set(keys)
        phrase_stems = [{a.stem for a in t.alts if a.kind != "glossary"} for t in terms]
        hits = []
        for key in active:
            doc = self.docs[key]
            score = 0.0
            covered = 0.0
            field_evidence = 0
            matched: list[str] = []
            meta_hit = False
            for term, alts_info in term_alts:
                best = 0.0
                best_fields = 0
                for alt, idf, meta_keys, body_hits in alts_info:
                    if meta_keys is not None and key in meta_keys:
                        points, from_meta, alt_fields = self._alt_score(doc, alt)
                    else:
                        count = body_hits.get(key, 0)
                        if not count:
                            continue
                        saturation = min(1.0, math.log1p(count) / math.log1p(BODY_SATURATION))
                        points, from_meta, alt_fields = WEIGHTS["body"] * (0.5 + 0.5 * saturation) * alt.factor, False, 1
                    if points:
                        points *= idf
                        if points > best:
                            best = points
                            best_fields = alt_fields
                        if from_meta:
                            meta_hit = True
                if best:
                    score += best * term.weight
                    covered += term.weight
                    field_evidence += best_fields
                    matched.append(term.text)
            if not matched:
                continue
            specific = sum(1 for t in specific_terms if self._direct_match(doc, t, generic))
            coverage = covered / total_weight if total_weight else 0.0
            score *= 0.35 + 0.65 * coverage ** 2
            if doc.key in exact or (doc.id in exact and not doc.shadowed):
                score += EXACT_BONUS
            elif len(doc.id_words) > 1 and set(doc.id_words) <= query_set:
                score *= 1.5
            score *= doc.factor
            extra = {"named_alone": self._names_alone(doc, terms),
                     "phrase": self._phrase_match(doc, terms, phrase_stems),
                     "supported": specific == 1 and self._supported(doc, terms, generic),
                     "strong_topic": specific >= 1 and any(
                         self._direct_match(doc, t, generic, strong_only=True) for t in specific_terms
                     )}
            rounded = int(round(score * 10))
            hits.append((key, score, rounded, field_evidence, len(doc.id_words), sorted(matched), meta_hit, specific, key in exact or doc.id in exact, extra))
        if len(terms) > 1 and hits:
            best_score = max(h[1] for h in hits)
            hits = [h for h in hits if h[6] or h[1] >= best_score * BODY_ONLY_CUTOFF]
        hits.sort(key=lambda h: (-h[2], -h[3], -h[1], h[4], h[0]))
        return [{"key": key, "score": rounded, "matched_terms": matched,
                 "specific_hits": specific, "specific_terms": len(specific_terms), "foreign_terms": foreign,
                 "exact": named, **extra}
                for key, _, rounded, _, _, matched, _, specific, named, extra in hits]

    def snippet_words(self, query: str) -> list[str]:
        found = []
        for term in self._terms(query):
            found.extend(alt.token for alt in term.alts)
            found.extend(alt.stem for alt in term.alts)
        return list(dict.fromkeys(w for w in found if len(w) >= 2))

    def _explain_doc_terms(self, doc: _Doc, terms: list[_Term]) -> list[dict[str, Any]]:
        """Per-term field match breakdown for one candidate document (used only by explain())."""
        matches: list[dict[str, Any]] = []
        for term in terms:
            best_points = 0.0
            best_alt: _Alt | None = None
            best_fields: list[str] = []
            for alt in term.alts:
                idf = self._idf_for(alt.stem)
                points, from_meta, _ = self._alt_score(doc, alt)
                if not points:
                    continue
                weighted = points * idf
                if weighted > best_points:
                    best_points = weighted
                    best_alt = alt
                    fields: list[str] = []
                    if from_meta:
                        for name, (exact, stems) in doc.fields.items():
                            if alt.token in exact:
                                fields.append(f"{name}:exact")
                            elif alt.stem in stems:
                                fields.append(f"{name}:stem")
                    else:
                        fields.append("body")
                    best_fields = fields
            if best_alt is not None:
                matches.append({
                    "term": term.text,
                    "via": best_alt.token,
                    "kind": best_alt.kind,
                    "fields": best_fields,
                    "matched_fields": [f.split(":", 1)[0] for f in best_fields],
                    "field_count": len(best_fields),
                })
        return matches

    def explain(self, query: str, candidates: Sequence[str] | None = None, limit: int = 5) -> dict[str, Any]:
        """Explain query parsing, term expansions, candidate scoring and confidence gate decisions."""
        terms = self._terms(query)
        keys = list(self.docs) if candidates is None else [k for k in candidates if k in self.docs]
        generic = self._generic()
        scale = self._score_scale()
        ranked = self.rank(query, keys)
        term_rows = []
        for term in terms:
            term_stem = stem(term.text)
            is_topic = term_stem not in generic
            term_rows.append({
                "term": term.text,
                "stem": term_stem,
                "weight": round(term.weight, 3),
                "is_topic": is_topic,
                "is_foreign": is_topic and self._is_foreign(term, generic),
                "alternatives": [
                    {"token": alt.token, "stem": alt.stem, "kind": alt.kind, "factor": round(alt.factor, 3)}
                    for alt in term.alts
                ],
            })
        top_candidates = []
        for hit in ranked[:max(1, limit)]:
            confident, reason = self.confidence_reason(hit)
            term_matches = self._explain_doc_terms(self.docs[hit["key"]], terms)
            field_evidence = sum(m["field_count"] for m in term_matches)
            matched_fields = sorted({field for m in term_matches for field in m["matched_fields"]})
            top_candidates.append({
                "key": hit["key"],
                "score": hit["score"],
                "scaled_score": round(hit["score"] / scale, 1),
                "field_evidence": field_evidence,
                "distinct_field_count": len(matched_fields),
                "matched_fields": matched_fields,
                "confident": confident,
                "confidence_reason": reason,
                "weak": self.is_weak(hit),
                "exact": bool(hit.get("exact")),
                "named_alone": bool(hit.get("named_alone")),
                "phrase": bool(hit.get("phrase")),
                "supported": bool(hit.get("supported")),
                "specific_hits": hit["specific_hits"],
                "specific_terms": hit["specific_terms"],
                "matched_terms": hit["matched_terms"],
                "term_matches": term_matches,
            })
        return {
            "query": query,
            "total_docs": len(self.docs),
            "candidates_considered": len(keys),
            "score_scale": round(scale, 4),
            "terms": term_rows,
            "top_candidates": top_candidates,
        }
