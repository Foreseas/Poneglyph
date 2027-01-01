"""Lockfile of skill sources: deterministic content hashes, and a check that reports drift.

A lockfile lists every indexed file of the configured sources. A file named SKILL.md stands for its
skill folder, hashed over every regular file below it (sorted relative paths, CRLF and CR turned into
LF); any other indexed file is hashed on its own. No timestamps, so the file is reproducible.
Standard library only; search, the index and MCP do not read the lockfile.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import tempfile
from pathlib import Path
from typing import Any

from poneglyph import __version__
from poneglyph.sources import Source, config_dir, iter_source_files

__all__ = ["LOCK_VERSION", "LockError", "build_lock", "compare", "default_path", "load_lock", "render_check_text", "write_lock"]

LOCK_VERSION = 1
LOCK_NAME = "poneglyph.lock.json"
MAX_WALK_FILES = 5000


class LockError(ValueError):
    """Missing or unreadable lockfile, or a path that cannot be written."""


def default_path() -> Path:
    """<config dir>/poneglyph.lock.json (config dir: PONEGLYPH_CONFIG_DIR, else $XDG_CONFIG_HOME/poneglyph, else ~/.config/poneglyph)."""
    return config_dir() / LOCK_NAME


def _normalized(data: bytes) -> bytes:
    if b"\x00" in data:
        return data  # binary
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def _digest_files(base: Path, files: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(files, key=lambda p: p.relative_to(base).as_posix()):
        relative = path.relative_to(base).as_posix()
        try:
            data = _normalized(path.read_bytes())
        except OSError as error:  # a skipped file would hide its changes behind an "in sync"
            raise LockError(f"cannot read {path}: {error.strerror or error}") from error
        digest.update(relative.encode("utf-8") + b"\0" + str(len(data)).encode() + b"\0" + data + b"\0")
    return digest.hexdigest()


def _folder_files(folder: Path) -> list[Path]:
    """Every regular file below folder; LockError when the folder cannot be scanned completely."""
    def walk_error(error: OSError) -> None:
        raise LockError(f"cannot list {error.filename}: {error.strerror or error}") from error

    files: list[Path] = []
    for current, directories, names in os.walk(folder, onerror=walk_error, followlinks=False):
        directories[:] = [d for d in directories if not os.path.islink(os.path.join(current, d))]
        for name in names:
            path = Path(current) / name
            if path.is_file() and not path.is_symlink():
                files.append(path)
                if len(files) > MAX_WALK_FILES:  # a partial hash would miss changes in the rest
                    raise LockError(f"{folder} holds more than {MAX_WALK_FILES} files; cannot hash it completely")
    return files


def _entries_for(source: Source) -> list[dict[str, Any]]:
    root = source.root
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    for path in iter_source_files(source):
        if path.name == "SKILL.md":
            folder = path.parent
            relative = folder.relative_to(root).as_posix() if folder != root else "."
            kind, sha = "skill", _digest_files(folder, _folder_files(folder))
            key = folder.name if folder != root else root.name
        else:
            relative = path.relative_to(root).as_posix()
            kind, sha = "file", _digest_files(path.parent, [path])
            key = relative
        if relative in seen:
            continue
        seen.add(relative)
        entries.append({"source": source.name, "key": key, "path": relative, "kind": kind, "sha256": sha})
    return entries


def build_lock(sources: list[Source] | None = None) -> dict[str, Any]:
    """The lockfile content for the given sources (default: all configured sources)."""
    if sources is None:
        from poneglyph.sources import load_sources
        sources = load_sources()
    entries: list[dict[str, Any]] = []
    listed = []
    for source in sources:
        listed.append({"name": source.name, "kind": source.kind, "present": source.root.is_dir()})
        entries.extend(_entries_for(source))
    entries.sort(key=lambda e: (e["source"], e["path"]))
    return {"lockfile_version": LOCK_VERSION, "generator": f"poneglyph {__version__}",
            "sources": sorted(listed, key=lambda s: s["name"]), "entries": entries}


def dumps(lock: dict[str, Any]) -> str:
    return json.dumps(lock, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def _validate_sources(sources: Any, path: Path) -> None:
    if not isinstance(sources, list):
        raise LockError(f"invalid sources in {path}: expected a list")
    seen: set[str] = set()
    for item in sources:
        if not isinstance(item, dict):
            raise LockError(f"invalid source entry in {path}: expected a dict")
        name = item.get("name")
        if not isinstance(name, str) or not name:
            raise LockError(f"invalid source entry in {path}: missing or empty name")
        if name in seen:
            raise LockError(f"duplicate source entry in {path}: {name}")
        seen.add(name)


def _validate_entries(entries: Any, path: Path) -> None:
    if not isinstance(entries, list):
        raise LockError(f"not a Poneglyph lockfile: {path}")
    seen: set[tuple[str, str]] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise LockError(f"invalid lock entry in {path}: expected a dict")
        source = entry.get("source")
        rel = entry.get("path")
        sha = entry.get("sha256")
        if not isinstance(source, str) or not source:
            raise LockError(f"invalid lock entry in {path}: missing or empty source")
        if not isinstance(rel, str) or not rel:
            raise LockError(f"invalid lock entry in {path}: missing or empty path")
        if not isinstance(sha, str) or not sha:
            raise LockError(f"invalid lock entry in {path}: missing or empty sha256")
        key = (source, rel)
        if key in seen:
            raise LockError(f"duplicate lock entry in {path}: {source}/{rel}")
        seen.add(key)


def write_lock(path: Path, lock: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = dumps(lock).encode("utf-8")  # bytes: no newline translation on Windows
    mode = stat.S_IMODE(path.stat().st_mode) if path.is_file() else 0o644
    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp:
            tmp.write(payload)
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp_path = tmp.name
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, path)
        tmp_path = None
    except OSError as error:
        if tmp_path is not None:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        raise LockError(f"cannot write lockfile {path}: {error}") from error


def load_lock(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        where = "" if path == default_path() else f' --out "{path}"'
        raise LockError(f"lockfile not found: {path}; write one with: poneglyph lock{where}") from None
    except (OSError, ValueError, RecursionError) as error:
        raise LockError(f"cannot read lockfile {path}: {error}") from error
    if not isinstance(data, dict):
        raise LockError(f"not a Poneglyph lockfile: {path}")
    version = data.get("lockfile_version")
    if isinstance(version, bool) or not isinstance(version, int) or version != LOCK_VERSION:
        raise LockError(f"unsupported lockfile_version {version!r} in {path}")
    _validate_entries(data.get("entries"), path)
    if "sources" in data:
        _validate_sources(data["sources"], path)
    return data


def _index(entries: list) -> dict[tuple[str, str], dict[str, Any]]:
    result = {}
    for entry in entries:
        if isinstance(entry, dict) and isinstance(entry.get("source"), str) and isinstance(entry.get("path"), str):
            result[(entry["source"], entry["path"])] = entry
    return result


def compare(locked: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    """Added, removed and changed entries, plus sources that were added or removed."""
    before, after = _index(locked["entries"]), _index(current["entries"])
    def brief(entry: dict[str, Any]) -> dict[str, Any]:
        return {k: entry.get(k) for k in ("source", "key", "path", "kind", "sha256")}
    added = [brief(after[k]) for k in sorted(after.keys() - before.keys())]
    removed = [brief(before[k]) for k in sorted(before.keys() - after.keys())]
    changed = []
    for k in sorted(before.keys() & after.keys()):
        if before[k].get("sha256") != after[k].get("sha256"):
            item = brief(after[k])
            item["locked_sha256"] = before[k].get("sha256")
            changed.append(item)
    old_sources = {s.get("name") for s in locked.get("sources", []) if isinstance(s, dict)}
    new_sources = {s.get("name") for s in current.get("sources", []) if isinstance(s, dict)}
    sources_added = sorted(s for s in new_sources - old_sources if isinstance(s, str))
    sources_removed = sorted(s for s in old_sources - new_sources if isinstance(s, str))
    drift = bool(added or removed or changed or sources_added or sources_removed)
    return {"in_sync": not drift, "added": added, "removed": removed, "changed": changed,
            "sources_added": sources_added, "sources_removed": sources_removed}


def render_check_text(
    report: dict[str, Any],
    path: Path,
    entry_count: int,
    escape: Any = lambda s: s,
) -> str:
    """Render a lock --check comparison report in human-readable text."""
    if report["in_sync"]:
        return f"in sync with {escape(str(path))} ({entry_count} entries)"
    lines: list[str] = []
    for entry in report["added"]:
        sha = (entry.get("sha256") or "")[:12]
        suffix = f"  ({sha})" if sha else ""
        lines.append(f"added    {escape(entry['source'])}/{escape(entry['path'])}{suffix}")
    for entry in report["removed"]:
        sha = (entry.get("sha256") or "")[:12]
        suffix = f"  ({sha})" if sha else ""
        lines.append(f"removed  {escape(entry['source'])}/{escape(entry['path'])}{suffix}")
    for entry in report["changed"]:
        old_sha = (entry.get("locked_sha256") or "")[:12]
        new_sha = (entry.get("sha256") or "")[:12]
        suffix = f"  ({old_sha} -> {new_sha})" if old_sha and new_sha else ""
        lines.append(f"changed  {escape(entry['source'])}/{escape(entry['path'])}{suffix}")
    for name in report["sources_added"]:
        lines.append(f"added    source {escape(name)}")
    for name in report["sources_removed"]:
        lines.append(f"removed  source {escape(name)}")
    parts = [
        f"{len(report['added'])} added",
        f"{len(report['removed'])} removed",
        f"{len(report['changed'])} changed",
    ]
    if report["sources_added"]:
        parts.append(f"{len(report['sources_added'])} sources added")
    if report["sources_removed"]:
        parts.append(f"{len(report['sources_removed'])} sources removed")
    lines.append("drift: " + ", ".join(parts))
    return "\n".join(lines)
