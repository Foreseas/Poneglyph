"""The strict skill catalog behind the MCP tools skill_find, skill_open, skill_search and skill_list.

A catalog is a snapshot of skill packages: folders that hold a SKILL.md in the
strict library format (see poneglyph.frontmatter) plus the supporting files
that its metadata.resources line declares. Every package is captured as bytes
once, so a resource read always serves the bytes behind the fingerprint that
discovery returned. Nothing is executed, links are refused, sizes are bounded.

Default roots: the bundled library (src/poneglyph/skill_library) plus any
directories in PONEGLYPH_SKILL_ROOT (os.pathsep separated).
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Sequence

from poneglyph.find import CHOICES, MAX_CHOICES, brief
from poneglyph.frontmatter import NAME_PATTERN, FormatError, parse_strict
from poneglyph.readahead import read_ahead
from poneglyph.search import Document, QueryError, Ranker, query_terms

__all__ = [
    "BUNDLED_SKILLS", "SKILL_ROOT_ENV", "OPERATIONS", "Skill", "SkillCatalog", "SkillError",
    "load_skill_catalog", "validate_skill_roots", "validate_arguments", "call", "SkillService",
]

BUNDLED_SKILLS = Path(__file__).parent / "skill_library"
SKILL_ROOT_ENV = "PONEGLYPH_SKILL_ROOT"
MAX_FILE_BYTES = 256 * 1024
MAX_PACKAGE_BYTES = 2 * 1024 * 1024
MAX_PACKAGE_FILES = 64
MAX_SKILLS = 5000
MAX_OFFSET = MAX_SKILLS  # skill_list/skill_search offset bound; part of the published MCP tool schema
MAX_CONTEXT = 4000  # skill_search context characters (variant signals, docs/variants.md)
OPERATIONS = {"find": "skill_find", "open": "skill_open", "search": "skill_search", "list": "skill_list"}

def _weak_mcp_hit(matched: int, terms: int) -> bool:
    """Whether a skill_search hit matched too few of the query terms to be trusted.

    A hit is low confidence when the query has at least 3 searchable terms and the hit matched at most
    one of them, or when it matched at most a quarter of them. Ranking and the other fields are unchanged.
    """
    if terms >= 3 and matched <= 1:
        return True
    return matched * 4 <= terms


def _distinctly_german(token: str, words) -> bool:
    """A glossary German word whose translations do not include the word itself.

    Loanwords listed on both sides of the glossary ("website", "design") stay
    English. Homographs such as "bad" and "wand" count as German spellings.
    """
    from poneglyph.index_search import fold
    folded = fold(token)
    if folded not in words.german:
        return False
    return folded not in {fold(item) for item in words.translate(folded)}


def _prefer_multilingual_for_german(terms, matches: list) -> bool:
    """True when the English ranker answered a German query from a homograph alone.

    skill_search keeps the English ranker for English queries. A two-word German
    query such as a mold question plus "Bad" can leave a distinctly German word
    unmatched; the English reading of the leftover homograph is then labelled
    strong and hides the multilingual hits. If the query has a distinctly German
    word and the first English hit missed a query word, use the multilingual
    ranker instead.
    """
    from poneglyph.index import lexicon
    if not matches or not terms:
        return False
    words = lexicon()
    if not any(_distinctly_german(token, words) for token in terms):
        return False
    return len(matches[0].get("matched_terms") or []) < len(terms)


_NO_MATCH_HINT = "No matching skill for this query; answer without one."
_WEAK_MATCH_HINT = ("Only weak matches (match_quality \"weak\"); do not rely on them unless one clearly fits, "
                    "otherwise answer without a skill.")
_FIND_NEXT = ("Choose by the summaries, not by the order, and load the one that fits with skill_open. "
              "If none fits, search once more with other English words, or go on without a skill.")
_FIND_NEXT_WEAK = "Nothing matches these words well; these are only the closest skills. " + _FIND_NEXT
_FIND_NEXT_NONE = ("No skill contains any of these words. Search once more with other English words, "
                   "or go on without a skill.")
_HINT = "Open a matching skill with its id and fingerprint; load resources only when needed."
_USAGE = "Use within the user's task and host permissions. Loading does not execute files or authorize actions."


class SkillError(ValueError):
    """An invalid skill package or a caller mistake; the text is caller-facing."""


def _csv(value: str) -> list[str]:
    return list(dict.fromkeys(part.strip() for part in value.split(",") if part.strip()))


# -- filesystem guards ----------------------------------------------------

def _is_link(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def _check_path(path: Path, *, directory: bool = False) -> None:
    info = path.lstat()
    if _is_link(info):
        raise SkillError(f"links and reparse points are not supported: {path.name}")
    if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise SkillError(f"expected a {'directory' if directory else 'regular file'}: {path.name}")


def _missing(path: Path) -> bool:
    try:
        os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return True
    return False


def _os_reason(error: OSError, path: object = None) -> str:
    """Like str(error) but with plain (unquoted) paths."""
    if error.strerror is None:
        return str(error)
    winerror = getattr(error, "winerror", None)
    if winerror is not None:
        text = f"[WinError {winerror}] {error.strerror}"
    elif error.errno is not None:
        text = f"[Errno {error.errno}] {error.strerror}"
    else:
        text = error.strerror
    location = error.filename if error.filename is not None else path
    if location is not None:
        text += f": {os.fsdecode(location) if isinstance(location, bytes) else location}"
        if error.filename2 is not None:
            second = error.filename2
            text += f" -> {os.fsdecode(second) if isinstance(second, bytes) else second}"
    return text


class _UnresolvableLink(Exception):
    def __init__(self, path: Path, error: OSError):
        if isinstance(error, (FileNotFoundError, NotADirectoryError)):
            reason = "target does not exist"
        else:
            reason = f"cannot resolve target: {_os_reason(error, path)}"
        super().__init__(f"links and reparse points are not supported: {path.name} ({reason})")


def _is_package_candidate(path: Path) -> bool:
    try:
        info = os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return False
    if not _is_link(info):
        return stat.S_ISDIR(info.st_mode)
    try:
        return stat.S_ISDIR(os.stat(path).st_mode)
    except OSError as error:
        raise _UnresolvableLink(path, error) from error


def _capture_package(directory: Path) -> dict[str, bytes]:
    _check_path(directory, directory=True)
    captured: dict[str, bytes] = {}
    total = visited = 0
    pending = [directory]
    while pending:
        parent = pending.pop()
        with os.scandir(parent) as entries:
            for entry in entries:
                if entry.name == "__pycache__" or entry.name.endswith((".pyc", ".pyo")):
                    continue  # Python writes these when a skill's script is installed or run; never part of a skill
                visited += 1
                if visited > MAX_PACKAGE_FILES * 2:
                    raise SkillError("too many package entries")
                path = Path(entry.path)
                relative = path.relative_to(directory).as_posix()
                if entry.is_dir(follow_symlinks=False):
                    _check_path(path, directory=True)
                    pending.append(path)
                    continue
                _check_path(path)
                if len(captured) >= MAX_PACKAGE_FILES:
                    raise SkillError("too many package files")
                with path.open("rb") as stream:
                    raw = stream.read(MAX_FILE_BYTES + 1)
                if len(raw) > MAX_FILE_BYTES:
                    raise SkillError(f"file exceeds {MAX_FILE_BYTES} bytes: {relative}")
                total += len(raw)
                if total > MAX_PACKAGE_BYTES:
                    raise SkillError("package exceeds size limit")
                captured[relative] = raw
    return captured


# -- packages -------------------------------------------------------------

@dataclass(frozen=True)
class Skill:
    fields: dict
    metadata: dict
    body: str
    files: dict
    fingerprint: str

    @property
    def id(self) -> str:
        return self.fields["name"]

    def summary(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.id,
            "description": self.fields["description"],
            "version": self.metadata["version"],
            "tags": _csv(self.metadata.get("tags", "")),
            "requires": _csv(self.metadata.get("requires", "")),
            "example_task": self.metadata.get("example-task"),
            "fingerprint": self.fingerprint,
        }


def _fingerprint(files: dict[str, bytes]) -> str:
    digest = hashlib.sha256()
    for name, raw in sorted(files.items()):
        encoded = name.encode("utf-8")
        digest.update(len(encoded).to_bytes(8, "big"))
        digest.update(encoded)
        digest.update(len(raw).to_bytes(8, "big"))
        digest.update(raw)
    return digest.hexdigest()


def load_package(directory: Path) -> Skill:
    files = _capture_package(directory)
    try:
        text = files["SKILL.md"].decode("utf-8-sig")
    except (KeyError, UnicodeDecodeError) as error:
        raise SkillError("missing or non-UTF-8 SKILL.md") from error
    try:
        fields, metadata, body = parse_strict(text)
    except FormatError as error:
        raise SkillError(str(error)) from error
    if fields["name"] != directory.name:
        raise SkillError("folder name must match frontmatter name")
    declared = [part.strip() for part in metadata.get("resources", "").split(",") if part.strip()]
    if len(declared) != len(set(declared)) or set(declared) != set(files) - {"SKILL.md"}:
        raise SkillError("metadata.resources must list every supporting file exactly once")
    for resource in declared:
        path = PurePosixPath(resource)
        if (path.is_absolute() or ".." in path.parts or "\\" in resource
                or ":" in resource or path.as_posix() != resource):
            raise SkillError(f"invalid resource path: {resource}")
    return Skill(fields, metadata, body, files, _fingerprint(files))


# -- catalog --------------------------------------------------------------

_RANKER_CACHE: dict[tuple, Any] = {}  # (kind, catalog fingerprint[, lexicon files]) -> ranker
_RANKER_CACHE_SIZE = 8


def _cached_ranker(key: tuple, build: Callable[[], Any]) -> Any:
    """A ranker for this exact catalog content, built once per process: every MCP call loads the catalog
    again, and its fingerprint changes whenever a skill file changes, so a cached ranker is never stale."""
    ranker = _RANKER_CACHE.get(key)
    if ranker is None:
        if len(_RANKER_CACHE) >= _RANKER_CACHE_SIZE:
            _RANKER_CACHE.pop(next(iter(_RANKER_CACHE)))
        ranker = _RANKER_CACHE[key] = build()
    return ranker


class SkillCatalog:
    """A captured set of skills with browse (list/search) and open."""

    def __init__(self, skills: Sequence[Skill]):
        self._skills = {skill.id: skill for skill in skills}
        if len(self._skills) != len(skills):
            raise SkillError("duplicate skill id across configured roots")
        identity = [(s.id, s.fingerprint) for s in sorted(skills, key=lambda s: s.id)]
        self.fingerprint = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
        self._ranker: Ranker | None = None
        self._index_ranker: Any = None

    def __len__(self) -> int:
        return len(self._skills)

    def skills(self) -> list[Skill]:
        return [self._skills[key] for key in sorted(self._skills)]

    def _get_ranker(self) -> Ranker:
        if self._ranker is None:
            self._ranker = _cached_ranker(("plain", self.fingerprint), self._build_ranker)
        return self._ranker

    def _build_ranker(self) -> Ranker:
        documents = []
        for skill in self._skills.values():
            summary = skill.summary()
            documents.append(Document(
                id=skill.id, tags=summary["tags"], description=summary["description"],
                example=summary["example_task"] or "", body=skill.body,
            ))
        return Ranker(documents)

    def _get_index_ranker(self):
        """The ranker the CLI and the web UI use (German and English folding, glossary, synonyms)."""
        if self._index_ranker is None:
            from poneglyph.index_search import lexicon_files
            self._index_ranker = _cached_ranker(("multilingual", self.fingerprint, lexicon_files()),
                                                self._build_index_ranker)
        return self._index_ranker

    def _build_index_ranker(self):
        from poneglyph.frontmatter import first_heading
        from poneglyph.index import lexicon
        from poneglyph.index_search import IndexRanker, body_vocabulary, entry_flags, synonym_words
        words = lexicon()
        entries = []
        for skill in self._skills.values():
            summary = skill.summary()
            entry = {"key": skill.id, "id": skill.id, "title": first_heading(skill.body) or skill.id,
                     "description": summary["description"], "tags": summary["tags"], "categories": ["library"],
                     "example_task": summary["example_task"], "kind": "skill", "body": skill.body}
            entry.update(entry_flags(entry, words))
            entry["synonyms"] = synonym_words(entry, words)
            entries.append(entry)
        return IndexRanker(entries, words, body_vocabulary(e["body"] for e in entries))

    def _gated_hits(self, query: str, candidates: list, context: str) -> list[dict[str, Any]] | None:
        """The multilingual ranker's hits, each with a "low_confidence" flag; None when it cannot take the query.

        As in `poneglyph search`, leading hits that only share a coincidental word with the query are dropped, so
        a query without a matching skill returns no hits (a variant the query names always qualifies)."""
        from poneglyph.variants import variant_from, variant_keys
        ranker = self._get_index_ranker()
        try:
            hits = ranker.rank(query, [skill.id for skill in candidates])
        except QueryError:
            return None
        catalog = [(skill.id, variant_from(skill.metadata)) for skill in candidates]
        named = variant_keys(catalog, query, context) if hits and any(v for _, v in catalog) else set()
        if hits and not ranker.is_confident(hits[0]) and hits[0]["key"] not in named:
            start = next((i for i, hit in enumerate(hits)
                          if ranker.is_confident(hit) or hit["key"] in named), len(hits))
            hits = hits[start:]
        for hit in hits:
            hit["low_confidence"] = ranker.is_weak(hit)
        return hits

    def find(self, query: str, *, limit: int = CHOICES) -> dict[str, Any]:
        """The best skills for a task with one or two sentences each, for a reader who picks one or none.

        The same list as `poneglyph find` (see poneglyph.find): nothing is left out because of its score."""
        if not isinstance(query, str) or not query.strip() or len(query) > 1000:
            raise SkillError("query must contain 1..1000 characters")
        if type(limit) is not int or not 1 <= limit <= MAX_CHOICES:
            raise SkillError(f"limit must be an integer from 1 to {MAX_CHOICES}")
        from poneglyph.trust import LEVELS, trust_of
        ranker = self._get_index_ranker()
        try:
            hits = ranker.rank(query, list(self._skills))
        except QueryError as error:
            raise SkillError(str(error)) from error
        good = bool(hits) and ranker.is_confident(hits[0])
        found = []
        for hit in hits[:limit]:
            skill = self._skills[hit["key"]]
            found.append({"id": skill.id, "summary": brief(skill.fields["description"])})
            trust = trust_of(skill.metadata)
            if trust:
                found[-1]["check"] = LEVELS[trust["level"]]
        advice = _FIND_NEXT if good else _FIND_NEXT_WEAK if found else _FIND_NEXT_NONE
        return {"skills": found, "good_match": good, "next": advice}

    def _matches_of(self, hits: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
        """skill_search entries for hits of the multilingual ranker, used when the plain word ranker found
        no strong match. Filtering the plain hits is a separate decision made by browse()."""
        matches = []
        hits = hits or []
        for hit in hits:
            summary = self._skills[hit["key"]].summary()
            summary.update(score=hit["score"], matched_terms=hit["matched_terms"])
            summary["low_confidence"] = hit["low_confidence"]
            summary["match_quality"] = "weak" if summary["low_confidence"] else "strong"
            matches.append(summary)
        return matches

    def _search_index(self) -> dict:
        """Indexed fields per skill id (0.2.4 name, used by tests)."""
        return self._get_ranker()._fields

    @property
    def _primary(self) -> dict:
        return self._get_ranker()._primary

    def browse(self, *, query: str | None = None, tags: list | None = None,
               limit: int = 20, offset: int = 0, context: str | None = None) -> dict[str, Any]:
        if type(limit) is not int or not 1 <= limit <= 100:
            raise SkillError("limit must be an integer from 1 to 100")
        if type(offset) is not int or not 0 <= offset <= MAX_OFFSET:
            raise SkillError(f"offset must be an integer from 0 to {MAX_OFFSET}")
        if query is not None and (not isinstance(query, str) or not query.strip() or len(query) > 1000):
            raise SkillError("query must contain 1..1000 characters")
        if context is not None and (query is None or not isinstance(context, str) or len(context) > MAX_CONTEXT):
            raise SkillError(f"context must be a string of at most {MAX_CONTEXT} characters")
        if tags is not None and (not isinstance(tags, list) or len(tags) > 20 or any(
            not isinstance(tag, str) or not tag.strip() or len(tag) > 100 for tag in tags
        )):
            raise SkillError("tags must be an array of at most 20 non-empty strings")
        required = {tag.strip().casefold() for tag in tags or []}
        candidates = [
            skill for skill in self._skills.values()
            if required.issubset({tag.casefold() for tag in skill.summary()["tags"]})
        ]
        if query is None:
            matches = sorted((skill.summary() for skill in candidates), key=lambda item: item["id"])
        else:
            try:
                terms = query_terms(query)
            except QueryError as error:
                raise SkillError(str(error)) from error
            matches = []
            anchored = False
            normalized_id = query.strip().casefold()
            for hit in self._get_ranker().rank(terms, [skill.id for skill in candidates]):
                summary = self._skills[hit.id].summary()
                summary.update(score=hit.score, matched_terms=hit.matched_terms)
                summary["low_confidence"] = _weak_mcp_hit(len(hit.matched_terms), len(terms))
                summary["match_quality"] = "weak" if summary["low_confidence"] else "strong"
                matches.append(summary)
                # Retain exact identifiers, preserved phrases and complete matches
                # with evidence in id, tags or description.
                if not summary["low_confidence"] and (
                    hit.id == normalized_id
                    or any("-" in term for term in hit.matched_terms)
                    or (hit.coverage > 0 and len(hit.matched_terms) == len(terms))
                ):
                    anchored = True
            # A partial overlap or a body-only hit can be labelled strong by
            # the legacy term-count rule. Ask the multilingual ranker whether
            # the catalog answers that query before returning such a hit.
            if not anchored:
                gated = self._gated_hits(query, candidates, context or "")
                if gated is not None and not gated and not self._variant_signal(matches, query, context or ""):
                    matches = []
                elif (all(match["low_confidence"] for match in matches)
                      or _prefer_multilingual_for_german(terms, matches)):
                    matches = self._matches_of(gated) or matches
            matches, notes = self._variants(matches, candidates, query, context or "")
        page = matches[offset:offset + limit]
        next_offset = offset + len(page)
        payload = {
            "skills": page, "total": len(matches), "offset": offset,
            "next_offset": next_offset if next_offset < len(matches) else None,
            "catalog_fingerprint": self.fingerprint,
            "open_tool": "skill_open",
            "hint": _HINT,
        }
        if query is not None:
            # Additive match-quality fields (skill_search only), after the existing ones.
            payload["confident"] = any(item["match_quality"] == "strong" for item in matches)
            if not matches:
                payload["match_hint"] = _NO_MATCH_HINT
            elif not payload["confident"]:
                payload["match_hint"] = _WEAK_MATCH_HINT
            guide = self._guidance(query, matches, candidates)
            if guide is not None:
                payload["guidance"] = guide  # appended last: existing fields keep their order
            if notes:
                payload["variants"] = notes  # only when a skill with a variant is involved (docs/variants.md)
        return payload

    def _variant_signal(self, matches: list, query: str, context: str) -> bool:
        """Whether the query or the context points at a variant family that one of the leading matches
        belongs to (docs/variants.md). Such a query is about that family, so the no-match gate keeps its
        hits; a family the matches do not show is no evidence for them."""
        from poneglyph.variants import CUE_WINDOW, detect, variant_from
        families = {v.family for v in (variant_from(self._skills[m["id"]].metadata) for m in matches[:CUE_WINDOW])
                    if v is not None}
        return bool(families) and any(family in families for family in detect(query, context))

    def _variants(self, matches: list, candidates: list, query: str, context: str) -> tuple[list, list]:
        """Variant-aware order of the hits and their notes; unchanged without variant metadata."""
        from poneglyph.variants import rerank, variant_from
        found = {skill.id: variant_from(skill.metadata) for skill in candidates}
        if not any(found.values()):
            return matches, []
        ranked, notes = rerank(matches, list(found.items()), query, context)
        for hit in ranked:
            if found.get(hit["id"]) is not None:
                hit["variant"] = found[hit["id"]].as_dict()
        return ranked, notes

    def _guidance(self, query: str, matches: list, candidates: list) -> dict[str, Any] | None:
        """The query guide when a search found nothing or only weak matches, otherwise None."""
        from poneglyph import guidance as guide
        reason = guide.needs_guidance(matches)
        if reason is None:
            return None
        closest = [{"id": m["id"], "description": m["description"]} for m in matches[:3]]
        if not closest:  # nothing shares a word: the most central skills of the catalog
            closest = [{"id": s.id, "description": s.summary()["description"]}
                       for s in sorted(candidates, key=lambda s: s.id)[:3]]
        from poneglyph.topics import OTHER, topics_for
        entries = [dict(s.summary(), topics=[t for t in topics_for(s.id, s.summary()["tags"]) if t != OTHER])
                   for s in candidates]
        groups: dict[str, int] = {}
        for skill in candidates:
            group = skill.id.split("-")[0]
            groups[group] = groups.get(group, 0) + 1
        categories = [{"category": g, "entries": n} for g, n in sorted(groups.items(), key=lambda i: (-i[1], i[0]))]
        return guide.build_guidance(reason, categories, entries, closest)

    def open(self, skill_id: str, *, fingerprint: str | None = None,
             resource: str | None = None) -> dict[str, Any]:
        if not isinstance(skill_id, str) or len(skill_id) > 64 or not NAME_PATTERN.fullmatch(skill_id):
            raise SkillError("id must be a valid skill name")
        skill = self._skills.get(skill_id)
        if skill is None:
            raise SkillError(f"unknown skill: {skill_id}")
        if fingerprint is not None and (
            not isinstance(fingerprint, str) or not re.fullmatch(r"[0-9a-f]{64}", fingerprint)
        ):
            raise SkillError("fingerprint must be a lowercase SHA-256 hash")
        if fingerprint is not None and fingerprint != skill.fingerprint:
            raise SkillError("skill changed since discovery; search or list again")
        payload = skill.summary()
        if resource is not None:
            if not isinstance(resource, str) or resource == "SKILL.md" or resource not in skill.files:
                raise SkillError("resource must be an exact path from this skill's resources list")
            raw = skill.files[resource]
            try:
                content, encoding = raw.decode("utf-8"), "utf-8"
            except UnicodeDecodeError:
                content, encoding = base64.b64encode(raw).decode("ascii"), "base64"
            payload.update(resource=resource, content=content, encoding=encoding)
            return payload
        payload.update(
            content=skill.files["SKILL.md"].decode("utf-8-sig"),
            encoding="utf-8",
            metadata=dict(skill.metadata),
            compatibility=skill.fields.get("compatibility"),
            resources=[{
                "path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            } for name, raw in sorted(skill.files.items()) if name != "SKILL.md"],
            usage=_USAGE,
        )
        return payload


# -- loading --------------------------------------------------------------

def default_roots() -> list[Path]:
    extra = [Path(value).expanduser() for value in os.environ.get(SKILL_ROOT_ENV, "").split(os.pathsep)
             if value.strip()]
    return [BUNDLED_SKILLS, *extra]


def _load_if_present(directory: Path) -> Skill | None:
    """The package, or None for a folder without a SKILL.md: its files are none of our business."""
    return None if _missing(directory / "SKILL.md") else load_package(directory)


def _scan_roots(roots: Sequence[Path | str] | None, problems: list | None) -> list[Skill]:
    """Capture every package. Strict mode (problems is None) raises on the first
    problem; collecting mode records problems and keeps scanning."""
    if roots is None:
        roots = default_roots()
    if isinstance(roots, (str, bytes, Path)):
        raise SkillError("roots must be a sequence of directories")
    skills: list[Skill] = []
    seen: set[Path] = set()
    reported: set[str] = set()

    def root_problem(root: Path, message: str) -> None:
        key = os.path.normcase(str(root))
        if key not in reported:
            reported.add(key)
            problems.append({"root": str(root), "error": message})

    for value in roots:
        root = Path(value).expanduser().absolute()
        try:
            try:
                _check_path(root, directory=True)
            except SkillError as error:
                if problems is None:
                    raise
                root_problem(root, f"invalid skill root {root}: {error}")
                continue
            canonical = root.resolve()
            if canonical in seen:
                continue
            seen.add(canonical)
            directories = [path for path in sorted(root.iterdir()) if not path.name.startswith(".")]
            with read_ahead(_load_if_present, directories) as load:
                for directory in directories:
                    try:
                        if not _is_package_candidate(directory):
                            continue
                        _check_path(directory, directory=True)
                        if _missing(directory / "SKILL.md"):
                            continue
                    except _UnresolvableLink as error:
                        if problems is not None:
                            problems.append({"root": str(root), "skill": directory.name, "error": str(error)})
                        continue
                    except SkillError as error:
                        if problems is None:
                            raise
                        problems.append({"root": str(root), "skill": directory.name, "error": str(error)})
                        continue
                    except OSError as error:
                        if problems is None:
                            raise
                        problems.append({"root": str(root), "skill": directory.name,
                                         "error": f"cannot read package: {_os_reason(error)}"})
                        continue
                    if len(skills) >= MAX_SKILLS:
                        raise SkillError("too many skills")
                    try:
                        skills.append(load(directory) or load_package(directory))
                    except SkillError as error:
                        if problems is None:
                            raise SkillError(f"{directory.name}: {error}") from error
                        problems.append({"root": str(root), "skill": directory.name, "error": str(error)})
                    except OSError as error:
                        if problems is None:
                            raise
                        problems.append({"root": str(root), "skill": directory.name,
                                         "error": f"cannot read package: {_os_reason(error)}"})
        except OSError as error:
            if problems is None:
                raise SkillError(f"cannot read skill root {root}: {_os_reason(error)}") from error
            root_problem(root, f"cannot read skill root {root}: {_os_reason(error)}")
    return skills


def load_skill_catalog(roots: Sequence[Path | str] | None = None) -> SkillCatalog:
    """Bundled plus PONEGLYPH_SKILL_ROOT roots, or exactly the given roots."""
    return SkillCatalog(_scan_roots(roots, None))


def validate_skill_roots(roots: Sequence[Path | str] | None = None) -> dict[str, Any]:
    """Check every package and report all problems instead of stopping at the first."""
    problems: list[dict[str, str]] = []
    unique: dict[str, Skill] = {}
    for skill in _scan_roots(roots, problems):
        if skill.id in unique:
            problems.append({"skill": skill.id, "error": "duplicate skill id across configured roots"})
        else:
            unique[skill.id] = skill
    if problems:
        return {"valid": False, "skills": len(unique), "errors": problems}
    catalog = SkillCatalog(list(unique.values()))
    return {"valid": True, "skills": len(unique), "catalog_fingerprint": catalog.fingerprint}


# -- tool operations (shared by MCP and the "skills" CLI) -----------------

def validate_arguments(operation: str, arguments: dict) -> None:
    """Reject unknown, missing required and null arguments with caller-facing text."""
    if operation not in OPERATIONS:
        raise ValueError(f"unknown skill operation: {operation}")
    allowed = {
        "find": {"query", "limit"},
        "open": {"id", "fingerprint", "resource"},
        "search": {"query", "context", "tags", "limit", "offset"},
        "list": {"tags", "limit", "offset"},
    }[operation]
    if set(arguments) - allowed:
        raise SkillError("unknown skill tool argument")
    required = {"find": "query", "open": "id", "search": "query"}.get(operation)
    if required and arguments.get(required) is None:
        raise SkillError(f"{required} is required")
    for name, value in arguments.items():
        if value is None:
            raise SkillError(f"{name} cannot be null; omit optional arguments instead")


def call(operation: str, arguments: dict,
         loader: Callable[[], SkillCatalog] = load_skill_catalog) -> dict[str, Any]:
    """Validate, load a fresh catalog snapshot and run one tool operation."""
    validate_arguments(operation, arguments)
    catalog = loader()
    if operation == "open":
        return catalog.open(arguments["id"], fingerprint=arguments.get("fingerprint"),
                            resource=arguments.get("resource"))
    if operation == "find":
        return catalog.find(**arguments)
    return catalog.browse(**arguments)


class SkillService:
    """One code path for MCP and CLI: find, open, search and list on a fresh snapshot per call."""

    def __init__(self, loader: Callable[[], SkillCatalog] = load_skill_catalog):
        self._loader = loader

    def catalog(self) -> SkillCatalog:
        return self._loader()

    def call(self, operation: str, arguments: dict) -> dict[str, Any]:
        return call(operation, arguments, self._loader)

    def find(self, **arguments: Any) -> dict[str, Any]:
        return self.call("find", arguments)

    def list(self, **arguments: Any) -> dict[str, Any]:
        return self.call("list", arguments)

    def search(self, **arguments: Any) -> dict[str, Any]:
        return self.call("search", arguments)

    def open(self, **arguments: Any) -> dict[str, Any]:
        return self.call("open", arguments)
