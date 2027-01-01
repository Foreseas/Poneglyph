"""The shared skill index: every skill, guide and knowledge note from all sources.

"poneglyph update" (or any read after a source changed) scans the sources,
parses each file tolerantly and writes one JSON index to <var>/index.json
atomically. Reads load that file and rebuild it automatically when the cheap
source signature (file list, sizes, mtimes, configuration) no longer matches,
so a new skill is findable even before someone runs update.

Entry ids: a skill uses its frontmatter name (or its folder name), a plain
Markdown file its file stem, lowercased with spaces and underscores turned
into hyphens. The first source (in configuration order) owns a bare id; a
later entry with the same id is still reachable as "<source>/<id>", which is
every entry's unambiguous key. When several files in one source share an id,
each of their keys gets a "~<digest>" suffix taken from the file's relative
path, and the plain "<source>/<id>" form is reported as ambiguous.
"""

from __future__ import annotations

import contextvars
import difflib
import hashlib
import json
import os
import re
import stat
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from poneglyph import __version__
from poneglyph import find as finding
from poneglyph.frontmatter import first_heading, first_paragraph, parse_lenient
from poneglyph.index_search import (IndexRanker, Lexicon, body_vocabulary, entry_flags, fold, lexicon_files,
                                    load_lexicon, synonym_words)
from poneglyph.readahead import read_ahead
from poneglyph.search import QueryError
from poneglyph.topics import OTHER, topics_for
from poneglyph.trust import LEVELS, trust_of
from poneglyph.variants import Variant, rerank, variant_from, variant_keys
from poneglyph.sources import (Source, _is_link, iter_source_files, load_sources, signature, snapshot_sources, var_dir,
                               write_private)

__all__ = ["Ambiguous", "Index", "IndexError_", "NotFound", "build_index", "load_index", "index_path"]

INDEX_SCHEMA = 5  # 5: entries carry "trust" and "topics", and no stored translations
_SLUG = re.compile(r"[^a-z0-9.-]+")


class IndexError_(RuntimeError):
    """The index cannot be built or read."""


class Ambiguous(LookupError):
    """A bare id names entries in more than one source; the caller has to pick a key."""

    def __init__(self, query: str, candidates: list[dict[str, Any]]):
        self.query = query
        self.candidates = [{"key": e["key"], "source": e["source"], "path": e["path"]} for e in candidates]
        lines = [f"{query!r} is ambiguous ({len(candidates)} entries); open one by its full key:"]
        lines += [f"  {c['key']}  {c['path']}" for c in self.candidates]
        super().__init__("\n".join(lines))


class NotFound(LookupError):
    def __init__(self, query: str, suggestions: list[str]):
        hint = f"; did you mean: {', '.join(suggestions)}" if suggestions else ""
        super().__init__(f"no entry named {query!r}{hint}")
        self.query = query
        self.suggestions = suggestions


def index_path() -> Path:
    return var_dir() / "index.json"


def _slug(value: str) -> str:
    return _SLUG.sub("-", value.strip().casefold().replace("_", "-")).strip("-.") or "entry"


def _as_list(value: Any) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        items = [str(v).strip() for v in value if not isinstance(v, (dict, list))]
    elif isinstance(value, dict):
        return []
    else:
        items = [part.strip() for part in str(value).split(",")]
    return list(dict.fromkeys(item for item in items if item))


def _text(value: Any) -> str:
    if isinstance(value, (dict, list)):
        return ""
    return str(value or "").strip()


_ACTIVE_SNAPSHOT: contextvars.ContextVar[tuple[dict[str, list[tuple[Path, os.stat_result]]], dict[Path, os.stat_result]] | None] = contextvars.ContextVar("_ACTIVE_SNAPSHOT", default=None)


def _entry(source: Source, path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    meta, body = parse_lenient(text)
    nested = meta.get("metadata") if isinstance(meta.get("metadata"), dict) else {}

    def field(*names: str) -> Any:
        for name in names:
            for scope in (meta, nested):
                if name in scope and scope[name] not in (None, "", [], {}):
                    return scope[name]
        return None

    is_skill = path.name == "SKILL.md"
    folder = path.parent.name if is_skill and path.parent != source.root else (
        source.root.name if is_skill else path.stem)
    declared = _text(field("name"))
    entry_id = _slug(declared) if declared and len(declared) <= 80 and "\n" not in declared else _slug(folder)
    title = _text(field("title")) or first_heading(body) or declared or folder
    description = _text(field("description", "summary")) or first_paragraph(body)
    tags = _as_list(field("tags", "keywords"))
    categories = [source.category, *_as_list(field("category", "categories"))]
    active = _ACTIVE_SNAPSHOT.get()
    info = active[1].get(path) if active is not None else None
    if info is None:
        info = path.stat()
    return {
        "id": entry_id,
        "key": f"{source.name}/{entry_id}",
        "title": title[:200],
        "description": description[:1024],
        "kind": "skill" if is_skill else source.kind,
        "source": source.name,
        "categories": list(dict.fromkeys(c for c in categories if c)),
        "tags": tags,
        "version": _text(field("version")) or None,
        "example_task": _text(field("example-task", "example_task")) or None,
        "path": str(path),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "modified": datetime.fromtimestamp(info.st_mtime, timezone.utc).isoformat(timespec="seconds"),
        "body": body.strip(),
        "variant": variant.as_dict() if (variant := variant_from(nested) or variant_from(meta)) else None,
        "trust": trust_of({**meta, **nested}) if is_skill else None,
        "topics": [topic for topic in topics_for(entry_id, tags) if topic != OTHER],
    }


MAX_FILES = 64  # files listed of one skill folder


def _folder_files(folder: Path) -> list[str]:
    """Relative paths of the files next to a SKILL.md: no links, no hidden files, no nested skills."""
    found: list[str] = []
    pending = [folder]
    while pending and len(found) < MAX_FILES:
        parent = pending.pop()
        try:
            children = sorted(os.scandir(parent), key=lambda child: child.name)
            if parent != folder and any(child.name == "SKILL.md" for child in children):
                continue  # another skill, an entry of its own
            for child in children:
                info = os.lstat(child.path)
                if child.name.startswith((".", "__")) or _is_link(info):
                    continue
                if stat.S_ISDIR(info.st_mode):
                    pending.append(Path(child.path))
                elif stat.S_ISREG(info.st_mode) and not (parent == folder and child.name == "SKILL.md"):
                    found.append(Path(child.path).relative_to(folder).as_posix())
        except OSError:
            continue
    return sorted(found[:MAX_FILES])


NO_MATCH_MESSAGE = "No matching skill found"
NO_MATCH_HINT = "Try other words, or browse with: poneglyph categories, poneglyph list"

_LEXICON: tuple[tuple, Lexicon] | None = None


def lexicon() -> Lexicon:
    """The checked-in synonym and glossary data (src/poneglyph/data).

    Cached per process but reloaded when a data file changes (name, size or mtime), so a
    long-running web server and explicit refreshes see edits."""
    global _LEXICON
    files = lexicon_files()
    if _LEXICON is None or _LEXICON[0] != files:
        _LEXICON = (files, load_lexicon())
    return _LEXICON[1]


def build_index(sources: list[Source] | None = None, *, write: bool = True) -> dict[str, Any]:
    """Scan every source; write the index unless asked not to or a source is ad hoc.

    The source signature is taken before and after the scan, so a file edited
    while it is read is never stored as current. One rescan is tried."""
    sources = load_sources() if sources is None else sources
    for _ in range(2):
        before, snapshot = snapshot_sources(sources)
        stat_map = {path: info for items in snapshot.values() for path, info in items}
        token = _ACTIVE_SNAPSHOT.set((snapshot, stat_map))
        try:
            payload = _scan(sources, before)
        finally:
            _ACTIVE_SNAPSHOT.reset(token)
        if signature(sources) == before:
            break
    else:
        raise IndexError_("sources changed during the index scan; run 'poneglyph update' again")
    if write and not any(s.origin == "adhoc" for s in sources):
        _publish(payload)
    return payload


def _disambiguate(entries: list[dict[str, Any]], sources: list[Source]) -> None:
    """Give entries that share a key within one source a suffix from their relative path."""
    roots = {s.name: s.root for s in sources}
    groups: dict[str, list[dict[str, Any]]] = {}
    for entry in entries:
        groups.setdefault(entry["key"], []).append(entry)
    for key, group in groups.items():
        if len(group) < 2:
            continue
        for entry in group:
            relative = Path(entry["path"]).relative_to(roots[entry["source"]]).as_posix()
            digest = hashlib.sha256(os.fsencode(relative)).hexdigest()[:16]
            entry["key"] = f"{key}~{digest}"  # "~" never occurs in a slug or a source name


def _scan(sources: list[Source], before: str) -> dict[str, Any]:
    words = lexicon()
    entries: list[dict[str, Any]] = []
    problems: list[dict[str, str]] = []
    counts: dict[str, int] = {}
    for source in sources:
        counts[source.name] = 0
        if not source.root.is_dir():
            problems.append({"source": source.name, "error": f"directory not found: {source.root}"})
            continue
        active = _ACTIVE_SNAPSHOT.get()
        paths = [p for p, _ in active[0][source.name]] if (active is not None and source.name in active[0]) else iter_source_files(source)
        paths = list(paths)

        def read(path: Path, source: Source = source, active=active) -> dict[str, Any]:
            _ACTIVE_SNAPSHOT.set(active)  # a new thread starts without it
            return _entry(source, path)

        with read_ahead(read, paths) as entry_of:
            for path in paths:
                try:
                    entries.append(entry_of(path))
                    counts[source.name] += 1
                except (OSError, ValueError) as error:
                    problems.append({"source": source.name, "path": str(path), "error": str(error)})
    _disambiguate(entries, sources)
    owners: dict[str, str] = {}
    for entry in entries:
        entry.update(entry_flags(entry, words))
        entry["synonyms"] = synonym_words(entry, words)
        owner = owners.setdefault(entry["id"], entry["key"])
        entry["shadowed_by"] = None if owner == entry["key"] else owner
    payload = {
        "schema": INDEX_SCHEMA,
        "generator": f"poneglyph {__version__}",
        "built": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "signature": before,
        "lexicon": words.fingerprint,
        "body_vocabulary": body_vocabulary(entry["body"] for entry in entries),
        "sources": [dict(s.to_dict(), entries=counts.get(s.name, 0), exists=s.root.is_dir()) for s in sources],
        "problems": problems,
        "entries": entries,
    }
    return payload


def _publish(payload: dict[str, Any]) -> None:
    # backslashreplace keeps undecodable file names as JSON escapes that read back unchanged
    write_private(index_path(), json.dumps(payload, ensure_ascii=False), errors="backslashreplace")


def load_index(extra_sources: list[str] | None = None, *, refresh: bool = False,
               write: bool = True) -> "Index":
    """Load the stored index, rebuilding it when sources changed (or always with refresh).

    Ad-hoc sources (--source) are indexed in memory only and never written.
    With write=False a rebuild stays in memory and the stored file is left untouched."""
    sources = load_sources(extra_sources)
    if any(s.origin == "adhoc" for s in sources):  # --source or PONEGLYPH_EXTRA_SOURCES
        return Index(build_index(sources, write=False))
    data = None if refresh else read_stored()
    if data is not None and (data.get("schema") != INDEX_SCHEMA or data.get("signature") != signature(sources)
                             or data.get("lexicon") != lexicon().fingerprint):
        data = None
    if data is None:
        data = build_index(sources, write=False)
        if write:
            try:
                _publish(data)
            except OSError:
                pass  # read-only var dir: still answer without rescanning
    return Index(data)


@dataclass
class Index:
    data: dict[str, Any]

    def __post_init__(self) -> None:
        self.entries: list[dict[str, Any]] = self.data["entries"]
        self.by_key = {entry["key"]: entry for entry in self.entries}
        self.by_id: dict[str, dict[str, Any]] = {}
        for entry in self.entries:
            self.by_id.setdefault(entry["id"], entry)
        self._ranker: IndexRanker | None = None

    def _filter(self, category: str | None = None, source: str | None = None,
                kind: str | None = None, tags: Sequence[str] | None = None) -> list[dict[str, Any]]:
        wanted_tags = [tag.strip().casefold() for tag in (tags or ()) if tag and tag.strip()]
        def keep(entry: dict[str, Any]) -> bool:
            if category and category.casefold() not in {
                    c.casefold() for c in entry["categories"] + entry["tags"] + entry["topics"]}:
                return False
            if wanted_tags:
                entry_tags = {t.casefold() for t in entry["tags"]}
                if not all(tag in entry_tags for tag in wanted_tags):
                    return False
            if source and entry["source"] != source:
                return False
            return not kind or entry["kind"] == kind
        return [entry for entry in self.entries if keep(entry)]

    def list(self, *, sort: str | None = None, **filters: Any) -> list[dict[str, Any]]:
        entries = self._filter(**filters)
        if sort is None:
            return sorted(entries, key=lambda e: (e["source"], e["id"]))
        sort_keys = {
            "key": lambda e: (e["key"].casefold(), e["key"]),
            "title": lambda e: (e["title"].casefold(), e["key"]),
            "source": lambda e: (e["source"].casefold(), e["id"].casefold(), e["key"]),
            "kind": lambda e: (e["kind"].casefold(), e["source"].casefold(), e["id"].casefold(), e["key"]),
        }
        if sort not in sort_keys:
            raise ValueError(f"unknown sort field: {sort}")
        return sorted(entries, key=sort_keys[sort])

    def _get_ranker(self) -> IndexRanker:
        if self._ranker is None:
            self._ranker = IndexRanker(self.entries, lexicon(), self.data.get("body_vocabulary"))
        return self._ranker

    def search(self, query: str, *, limit: int = 10, **filters: Any) -> list[dict[str, Any]]:
        return self.search_variants(query, limit=limit, **filters)[0]

    def search_variants(self, query: str, *, limit: int = 10, context: str = "",
                        **filters: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Results plus variant notes (docs/variants.md); the notes are empty when no entry with a variant is involved."""
        allowed = [entry["key"] for entry in self._filter(**filters)]
        ranker = self._get_ranker()
        hits = ranker.rank(query, allowed)  # raises QueryError
        pool = [self.by_key[key] for key in allowed]
        catalog = [(entry["key"], _variant(entry)) for entry in pool]
        has_variants = any(variant for _, variant in catalog)
        named = variant_keys(catalog, query, context) if has_variants and hits else set()
        if hits and not ranker.is_confident(hits[0]) and hits[0]["key"] not in named:
            # Coincidental word overlap is not a match. Skip such leaders and keep the first
            # qualifying hit below them, or report "no match" if there is none. A hit of a
            # variant the query names (docs/variants.md) qualifies too.
            start = next((i for i, hit in enumerate(hits)
                          if ranker.is_confident(hit) or hit["key"] in named), len(hits))
            hits = hits[start:]
        notes: list[dict[str, Any]] = []
        weak = None
        if hits and has_variants:
            weak = {hit["key"]: ranker.is_weak(hit) for hit in hits}
            hits, notes = rerank(hits, catalog, query, context, ident=lambda hit: hit["key"])
        snippet_words = ranker.snippet_words(query) if hits else []
        results = []
        for hit in hits[:limit]:
            entry = self.by_key[hit["key"]]
            results.append({**_summary(entry), "score": hit["score"], "matched_terms": hit["matched_terms"],
                            "snippet": _snippet(entry["body"], snippet_words),
                            "low_confidence": weak[hit["key"]] if weak is not None else ranker.is_weak(hit),
                            "match": hit["match"]})
            if entry.get("variant"):
                results[-1]["variant"] = entry["variant"]
        return results, notes

    def find(self, query: str, *, limit: int = finding.CHOICES, **filters: Any) -> dict[str, Any]:
        """The best hits for a task in ranking order, for a reader who picks one of them or none (see poneglyph.find).

        Nothing is left out because of its score. "good_match" is false when even the first hit is no more
        than a coincidental word overlap. The "name" of a skill is what `open` takes."""
        ranker = self._get_ranker()
        hits = ranker.rank(query, [entry["key"] for entry in self._filter(**filters)])  # raises QueryError
        names = Counter(entry["id"] for entry in self.entries)
        skills = []
        for hit in hits[:limit]:
            entry = self.by_key[hit["key"]]
            skills.append({"name": entry["id"] if names[entry["id"]] == 1 else entry["key"],
                           "summary": finding.brief(entry["description"]),
                           **{k: entry[k] for k in ("key", "title", "description", "source", "kind", "path", "trust")},
                           "match": hit["match"]})
        return {"query": query, "total_indexed": len(self.entries),
                "good_match": bool(hits) and ranker.is_confident(hits[0]), "skills": skills}

    def explain(self, query: str, *, limit: int = 5, **filters: Any) -> dict[str, Any]:
        """Explain query parsing, translations, top candidate scoring and confidence gate decisions."""
        allowed = [entry["key"] for entry in self._filter(**filters)]
        return self._get_ranker().explain(query, allowed, limit=limit)

    def guidance(self, query: str, results: list[dict[str, Any]], **filters: Any) -> dict[str, Any] | None:
        """The query guide when the search found nothing or only weak matches, otherwise None."""
        from poneglyph import guidance as guide
        reason = guide.needs_guidance(results)
        if reason is None:
            return None
        allowed = [entry["key"] for entry in self._filter(**filters)]
        closest = []
        ranked = self._get_ranker().rank(query, allowed)
        if results:  # start at the first shown result, after any skipped leaders
            start = next((i for i, hit in enumerate(ranked) if hit["key"] == results[0]["key"]), 0)
            ranked = ranked[start:]
        for hit in ranked[:3]:
            entry = self.by_key[hit["key"]]
            closest.append({"id": entry["key"],
                            "description": entry["description"]})
        pool = [self.by_key[key] for key in allowed]
        return guide.build_guidance(reason, self._categories_of(pool), pool, closest)

    def _categories_of(self, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
        counts: dict[str, int] = {}
        for entry in entries:
            for category in entry["categories"]:
                counts[category] = counts.get(category, 0) + 1
        return [{"category": c, "entries": n} for c, n in sorted(counts.items(), key=lambda i: (-i[1], i[0]))]

    def _candidates(self, text: str) -> list[dict[str, Any]]:
        """All entries a bare id names, in source order (the slug form is tried when the id itself is unknown)."""
        for wanted in (text, _slug(text)):
            found = [e for e in self.entries if e["id"] == wanted]
            if found:
                return found
        return []

    def resolve(self, name: str) -> dict[str, Any]:
        """The entry for a key ("source/id"), a bare id that names exactly one entry, or a file path.

        A bare id that names entries in several sources raises Ambiguous instead of silently picking one.
        """
        text = name.strip()
        entry = self.by_key.get(text)
        if entry is not None:
            return entry
        if "/" in text:
            group = [e for e in self.entries if f"{e['source']}/{e['id']}" == text]
            if len(group) > 1:
                raise Ambiguous(text, group)
        if not re.search(r"[a-z0-9]", text.casefold()):
            raise NotFound(text, [])
        looks_like_path = any(mark in text for mark in ("/", "\\", ":"))
        found: list[dict[str, Any]] = []
        if looks_like_path or text.casefold().endswith(".md"):
            # a file path or a path suffix, compared with the platform's own path rules
            path = Path(text)
            found = [e for e in self.entries if Path(e["path"]) == path]
            if not found and path.parts and not path.anchor and ".." not in path.parts:
                size = len(path.parts)
                found = [e for e in self.entries if Path(*Path(e["path"]).parts[-size:]) == path]
        if not found and not looks_like_path:
            found = self._candidates(text)
        if len(found) > 1:
            raise Ambiguous(text, found)
        entry = found[0] if found else None
        if entry is None:
            pool = list(self.by_id) + list(self.by_key)
            raise NotFound(text, difflib.get_close_matches(_slug(text), pool, n=5, cutoff=0.5))
        return entry

    def suggest_keys(self, query: str, limit: int = 3) -> list[str]:
        """Return up to `limit` close canonical entry keys for an unknown key/id query."""
        raw = query.strip()
        if not raw or limit <= 0 or not self.entries:
            return []
        folded = raw.casefold()
        slugged = _slug(raw)
        id_to_keys: dict[str, list[str]] = {}
        keys: list[str] = []
        for entry in self.entries:
            key = entry["key"]
            keys.append(key)
            id_to_keys.setdefault(entry["id"], []).append(key)

        suggestions: list[str] = []
        seen: set[str] = set()

        def _add(key: str) -> None:
            if key not in seen and len(suggestions) < limit:
                seen.add(key)
                suggestions.append(key)

        pool = keys + list(id_to_keys)
        for variant in (folded, slugged):
            for match in difflib.get_close_matches(variant, pool, n=limit * 2, cutoff=0.5):
                if match in self.by_key:
                    _add(match)
                else:
                    for key in id_to_keys.get(match, ()):
                        _add(key)
                if len(suggestions) >= limit:
                    return suggestions

        sub_matches: list[tuple[int, int, str]] = []
        for entry in self.entries:
            key = entry["key"]
            if key in seen:
                continue
            key_cf = key.casefold()
            id_cf = entry["id"].casefold()
            if folded in id_cf or slugged in id_cf:
                sub_matches.append((0, len(key), key))
            elif folded in key_cf or slugged in key_cf:
                sub_matches.append((1, len(key), key))
        sub_matches.sort()
        for _, _, key in sub_matches:
            _add(key)
            if len(suggestions) >= limit:
                break
        return suggestions

    def read_entry(self, name: str) -> tuple[dict[str, Any], bytes]:
        """The entry and the exact bytes of its file; IndexError_ if the file cannot be read."""
        entry = self.resolve(name)
        try:
            return entry, Path(entry["path"]).read_bytes()
        except OSError as error:
            raise IndexError_(f"cannot read {entry['key']}: {error}; run 'poneglyph update'") from error

    def open(self, name: str) -> dict[str, Any]:
        """The entry plus its current file content."""
        entry, raw = self.read_entry(name)
        stale = hashlib.sha256(raw).hexdigest() != entry["sha256"]
        return {**_summary(entry), "content": raw.decode("utf-8", errors="replace"), "changed_since_index": stale}

    def files(self, name: str) -> list[str]:
        """The other files of a skill, such as references/background.md; none for a note that is a single file."""
        path = Path(self.resolve(name)["path"])
        return _folder_files(path.parent) if path.name == "SKILL.md" else []

    def read_file(self, name: str, file: str) -> tuple[dict[str, Any], Path, bytes]:
        """The entry, the path and the bytes of one of its other files, named exactly as in files()."""
        entry = self.resolve(name)
        files = self.files(entry["key"])
        if file not in files:  # an exact name from the list, so no path can lead out of the folder
            raise IndexError_(f"{entry['key']} has no file {file!r}" + (f"; its files: {', '.join(files)}" if files else ""))
        path = Path(entry["path"]).parent / file
        try:
            return entry, path, path.read_bytes()
        except OSError as error:
            raise IndexError_(f"cannot read {file} of {entry['key']}: {error}") from error

    def metadata(self, name: str) -> dict[str, Any]:
        """Structured metadata for one entry without its markdown body."""
        entry = self.resolve(name)
        payload: dict[str, Any] = {
            **_summary(entry),
            "bytes": entry.get("bytes"),
            "sha256": entry["sha256"],
        }
        if entry.get("example_task"):
            payload["example_task"] = entry["example_task"]
        if entry.get("variant"):
            payload["variant"] = entry["variant"]
        return payload

    def category_counts(
        self,
        *,
        min_entries: int | None = None,
        limit: int | None = None,
        source: str | None = None,
    ) -> list[dict[str, Any]]:
        """Aggregate category entry counts, optionally filtered by source, min_entries and limit."""
        counts: dict[str, dict[str, Any]] = {}
        for entry in self.entries:
            if source is not None and entry["source"] != source:
                continue
            for category in entry["categories"]:
                item = counts.setdefault(category, {"category": category, "entries": 0, "sources": set()})
                item["entries"] += 1
                item["sources"].add(entry["source"])
        items = [
            dict(item, sources=sorted(item["sources"]))
            for item in sorted(counts.values(), key=lambda i: (-i["entries"], i["category"]))
            if min_entries is None or item["entries"] >= min_entries
        ]
        if limit is not None:
            items = items[:limit]
        return items

    def categories(self) -> list[dict[str, Any]]:
        return self.category_counts()

    def topic_counts(self, *, min_entries: int | None = None, limit: int | None = None,
                     source: str | None = None) -> list[dict[str, Any]]:
        """Topics with their number of entries and a one-line description, largest first."""
        from poneglyph.guidance import topic_counts
        from poneglyph.topics import TOPIC_INFO
        items = [dict(item, about=TOPIC_INFO.get(item["topic"], ""))
                 for item in topic_counts(e for e in self.entries if source is None or e["source"] == source)
                 if min_entries is None or item["entries"] >= min_entries]
        return items if limit is None else items[:limit]

    def tag_counts(
        self,
        *,
        min_entries: int | None = None,
        limit: int | None = None,
        source: str | None = None,
        category: str | None = None,
    ) -> list[dict[str, Any]]:
        """Aggregate tag entry counts, optionally filtered by source, category, min_entries and limit."""
        counts: dict[str, int] = {}
        for entry in self.entries:
            if source is not None and entry["source"] != source:
                continue
            if category is not None and category not in entry["categories"]:
                continue
            for tag in entry["tags"]:
                counts[tag] = counts.get(tag, 0) + 1
        items = [
            {"tag": tag, "entries": count}
            for tag, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
            if min_entries is None or count >= min_entries
        ]
        if limit is not None:
            items = items[:limit]
        return items

    def tags(self) -> list[tuple[str, int]]:
        return [(item["tag"], item["entries"]) for item in self.tag_counts()]


def _variant(entry: dict[str, Any]) -> Variant | None:
    variant = entry.get("variant")
    return Variant(variant["family"], variant["name"], bool(variant.get("default"))) if isinstance(variant, dict) else None


def _summary(entry: dict[str, Any]) -> dict[str, Any]:
    return {k: entry[k] for k in ("id", "key", "title", "description", "kind", "source", "categories",
                                   "tags", "version", "path", "modified", "shadowed_by", "trust", "topics")}


def _snippet(body: str, terms: list[str], width: int = 160) -> str:
    # Short terms must match whole words (git is not github); longer ones may be word stems.
    parts = [re.escape(t) + (r"\b" if len(t) <= 4 else "") for t in sorted(terms, key=len, reverse=True)]
    pattern = re.compile(r"\b(?:" + "|".join(parts) + ")") if parts else None
    for line in body.splitlines():
        if pattern is None:
            break
        found = line.split()
        position = next((i for i, word in enumerate(found) if pattern.search(fold(word))), None)
        if position is not None:
            text = " ".join(found)
            if len(text) <= width:
                return text
            offset = len(" ".join(found[:position]))
            start = max(0, min(offset - width // 3, len(text) - (width - 1)))
            end = start + width - 1
            return ("\u2026" if start else "") + text[start:end].strip() + ("\u2026" if end < len(text) else "")
    return ""


def diff(old: dict[str, Any] | None, new: dict[str, Any]) -> dict[str, list[str]]:
    before = {e["key"]: e["sha256"] for e in (old or {}).get("entries", [])}
    after = {e["key"]: e["sha256"] for e in new["entries"]}
    return {
        "added": sorted(set(after) - set(before)),
        "removed": sorted(set(before) - set(after)),
        "changed": sorted(k for k in set(after) & set(before) if after[k] != before[k]),
    }


_REQUIRED_ENTRY_KEYS = frozenset({"id", "key", "path", "sha256", "source", "kind", "categories", "tags", "title",
                                  "description", "body", "modified", "version", "shadowed_by", "trust", "topics"})
_ENTRY_STR_FIELDS = ("id", "key", "path", "sha256", "source", "kind", "title", "description", "body", "modified")


def _int_not_bool(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _str_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _optional_str(value: Any) -> bool:
    return value is None or isinstance(value, str)


def _valid_variant(value: Any) -> bool:
    if value is None:
        return True
    if not isinstance(value, dict):
        return False
    if not isinstance(value.get("family"), str) or not isinstance(value.get("name"), str):
        return False
    if "default" in value and not isinstance(value["default"], bool):
        return False
    return True


def _valid_trust(value: Any) -> bool:
    return value is None or (isinstance(value, dict) and value.get("level") in LEVELS and isinstance(value.get("text"), str))


def _valid_stored_source(record: Any) -> bool:
    if not isinstance(record, dict):
        return False
    return (isinstance(record.get("name"), str) and isinstance(record.get("path"), str)
            and _int_not_bool(record.get("entries")) and isinstance(record.get("exists"), bool))


def _valid_stored_entry(entry: Any) -> bool:
    if not isinstance(entry, dict) or not _REQUIRED_ENTRY_KEYS <= entry.keys():
        return False
    if not all(isinstance(entry[field], str) for field in _ENTRY_STR_FIELDS):
        return False
    if not _optional_str(entry.get("version")) or not _optional_str(entry.get("shadowed_by")):
        return False
    if "example_task" in entry and not _optional_str(entry["example_task"]):
        return False
    if not _str_list(entry["categories"]) or not _str_list(entry["tags"]) or not _str_list(entry["topics"]):
        return False
    if "synonyms" in entry and not _str_list(entry["synonyms"]):
        return False
    if not _valid_trust(entry["trust"]):
        return False
    for key in ("draft", "superseded"):
        if key in entry and not isinstance(entry[key], bool):
            return False
    if "bytes" in entry and not _int_not_bool(entry["bytes"]):
        return False
    if "variant" in entry and not _valid_variant(entry["variant"]):
        return False
    return True


def read_stored() -> dict[str, Any] | None:
    """The stored index, or None if it is missing, unreadable or not shaped like an index."""
    try:
        data = json.loads(index_path().read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(data, dict):
        return None
    if not _int_not_bool(data.get("schema")):
        return None
    if "signature" in data and not isinstance(data["signature"], str):
        return None
    if "lexicon" in data and not isinstance(data["lexicon"], str):
        return None
    vocabulary = data.get("body_vocabulary")
    if vocabulary is not None and not _str_list(vocabulary):
        return None
    if "problems" in data:
        problems = data["problems"]
        if not isinstance(problems, list) or not all(isinstance(item, dict) for item in problems):
            return None
    sources = data.get("sources")
    entries = data.get("entries")
    if not isinstance(sources, list) or not isinstance(entries, list):
        return None
    if not all(_valid_stored_source(source) for source in sources):
        return None
    seen: set[str] = set()
    for entry in entries:
        if not _valid_stored_entry(entry):
            return None
        key = entry["key"]
        if key in seen:
            return None
        seen.add(key)
    return data


def check_index(sources: list[Source] | None = None) -> dict[str, Any]:
    """Compare a fresh read-only source scan against the stored index without writing to disk."""
    stored_path = index_path()
    old = read_stored()
    active_sources = load_sources() if sources is None else sources
    new = build_index(active_sources, write=False)
    changes = diff(old, new)
    added = changes["added"]
    modified = changes["changed"]
    removed = changes["removed"]
    metadata_drift: list[str] = []
    if old is not None:
        if old.get("schema") != INDEX_SCHEMA:
            metadata_drift.append("schema")
        if old.get("lexicon") != new.get("lexicon"):
            metadata_drift.append("lexicon")
        if old.get("signature") != new.get("signature"):
            metadata_drift.append("signature")
    if old is None:
        status = "corrupt" if stored_path.exists() else "missing"
        up_to_date = False
        stored_entries = 0
    else:
        has_drift = bool(added or modified or removed or metadata_drift)
        status = "stale" if has_drift else "up_to_date"
        up_to_date = not has_drift
        stored_entries = len(old.get("entries", []))
    return {
        "index": str(stored_path),
        "written": False,
        "status": status,
        "up_to_date": up_to_date,
        "entries": len(new["entries"]),
        "stored_entries": stored_entries,
        "counts": {
            "added": len(added),
            "modified": len(modified),
            "removed": len(removed),
        },
        "added": added,
        "modified": modified,
        "removed": removed,
        "metadata_drift": metadata_drift,
        "problems": new["problems"],
    }


__all__ += ["diff", "read_stored", "check_index", "QueryError"]
