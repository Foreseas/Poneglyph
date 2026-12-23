"""Where the skill index reads from.

A source is a directory plus glob patterns. Four layers are merged, later
ones adding to (never silently replacing) earlier ones:

1. the default list, src/poneglyph/sources.default.json (tracked in git; only the
   bundled library);
2. the user config <config dir>/sources.json (not tracked; the place for the sources of
   one machine). The config dir is PONEGLYPH_CONFIG_DIR, else $XDG_CONFIG_HOME/poneglyph,
   else ~/.config/poneglyph;
3. local additions in <var>/sources.local.json, managed with
   "poneglyph sources add|remove" (not tracked; survives "update --pull");
4. one-off directories from --source PATH or PONEGLYPH_EXTRA_SOURCES
   (os.pathsep separated).

Paths may use {package} (the poneglyph package directory) and {install}
(the checkout root) and ~. A missing directory is not an error: it is
reported by "poneglyph sources" and simply yields no entries.
"""

from __future__ import annotations

import errno
import fnmatch
import hashlib
import json
import os
import re
import stat
import tempfile
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterator

__all__ = [
    "PACKAGE_DIR", "INSTALL_ROOT", "Source", "SourceError", "var_dir", "config_dir", "user_sources_path", "load_sources",
    "add_local_source", "remove_local_source", "local_sources_path", "iter_source_files", "check_sources",
]

PACKAGE_DIR = Path(__file__).resolve().parent
INSTALL_ROOT = PACKAGE_DIR.parent.parent
DEFAULT_CONFIG = PACKAGE_DIR / "sources.default.json"
KINDS = ("skill", "guide", "knowledge")
DEFAULT_PATTERNS = {
    "skill": ["*/SKILL.md", "SKILL.md"],
    "guide": ["*.md"],
    "knowledge": ["*/SKILL.md", "SKILL.md", "*.md"],
}
_NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}\Z")
_MAX_SOURCE_NAME_LEN = 64
MAX_INDEX_FILE_BYTES = 2 * 1024 * 1024


def _normalize_slug(text: str, *, fallback: str) -> str:
    slug = re.sub(r"[^a-z0-9._-]+", "-", text.casefold()).strip("-._")
    while slug and slug[0] not in "abcdefghijklmnopqrstuvwxyz0123456789":
        slug = slug[1:]
    slug = slug[:_MAX_SOURCE_NAME_LEN].rstrip("-._")
    if not slug or not _NAME.fullmatch(slug):
        return fallback
    return slug


def _string_list(values: object, *, origin: str, name: str, label: str,
                 allow_empty: bool) -> tuple[str, ...]:
    if not isinstance(values, (list, tuple)):
        raise SourceError(f"{origin}: source {name} {label} must be a list of non-empty strings")
    if not allow_empty and len(values) == 0:
        raise SourceError(f"{origin}: source {name} {label} must be a list of non-empty strings")
    if not all(isinstance(p, str) and p.strip() and "\0" not in p for p in values):
        raise SourceError(f"{origin}: source {name} {label} must be a list of non-empty strings")
    return tuple(values)


class SourceError(ValueError):
    """Invalid source configuration or arguments."""


@dataclass(frozen=True)
class Source:
    name: str
    path: str
    kind: str = "knowledge"
    category: str = ""
    patterns: tuple = ("*/SKILL.md", "*.md")
    exclude: tuple = ()
    origin: str = "default"
    description: str = ""
    drop_revisions: bool = False  # skip "name-rN.md" when a newer copy of the note exists

    @property
    def root(self) -> Path:
        return expand_path(self.path)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["patterns"], data["exclude"] = list(self.patterns), list(self.exclude)
        return data


def expand_path(value: str) -> Path:
    text = value.replace("{package}", str(PACKAGE_DIR)).replace("{install}", str(INSTALL_ROOT))
    return Path(os.path.expanduser(text))


def var_dir() -> Path:
    """State directory: PONEGLYPH_VAR, else <checkout>/var for a source checkout,
    else $XDG_STATE_HOME/poneglyph when set, else ~/.local/state/poneglyph."""
    configured = os.environ.get("PONEGLYPH_VAR", "").strip()
    if configured:
        return Path(configured).expanduser()
    if (INSTALL_ROOT / "pyproject.toml").is_file():
        return INSTALL_ROOT / "var"
    base = os.environ.get("XDG_STATE_HOME", "").strip()
    if base:
        return Path(base).expanduser() / "poneglyph"
    return Path.home() / ".local" / "state" / "poneglyph"


def config_dir() -> Path:
    """User configuration: PONEGLYPH_CONFIG_DIR, else $XDG_CONFIG_HOME/poneglyph, else ~/.config/poneglyph."""
    configured = os.environ.get("PONEGLYPH_CONFIG_DIR", "").strip()
    if configured:
        return Path(configured).expanduser()
    base = os.environ.get("XDG_CONFIG_HOME", "").strip()
    return (Path(base).expanduser() if base else Path.home() / ".config") / "poneglyph"


def user_sources_path() -> Path:
    return config_dir() / "sources.json"


def local_sources_path() -> Path:
    return var_dir() / "sources.local.json"


def _source_from(data: dict, origin: str) -> Source:
    if not isinstance(data, dict):
        raise SourceError(f"{origin}: each source must be an object")
    raw_name = data.get("name")
    if not isinstance(raw_name, str):
        raise SourceError(f"{origin}: source name must be a string")
    name = raw_name.strip()
    if not _NAME.fullmatch(name):
        raise SourceError(f"{origin}: invalid source name {name!r} (use [a-z0-9._-], max 64)")
    raw_path = data.get("path")
    if not isinstance(raw_path, str):
        raise SourceError(f"{origin}: source {name} path must be a string")
    path = raw_path.strip()
    if not path or "\0" in path:
        raise SourceError(f"{origin}: source {name} has no path")
    if "kind" in data and data["kind"] is not None:
        kind = data["kind"]
        if not isinstance(kind, str):
            raise SourceError(f"{origin}: source {name} kind must be a string")
    else:
        kind = "knowledge"
    if kind not in KINDS:
        raise SourceError(f"{origin}: source {name} kind must be one of {', '.join(KINDS)}")
    if "category" in data and data["category"] is not None:
        category_value = data["category"]
        if not isinstance(category_value, str):
            raise SourceError(f"{origin}: source {name} category must be a string")
        category = category_value.strip() or name
    else:
        category = name
    if "description" in data and data["description"] is not None:
        description = data["description"]
        if not isinstance(description, str):
            raise SourceError(f"{origin}: source {name} description must be a string")
    else:
        description = ""
    if "drop_revisions" in data and data["drop_revisions"] is not None:
        drop_revisions = data["drop_revisions"]
        if not isinstance(drop_revisions, bool):
            raise SourceError(f"{origin}: source {name} drop_revisions must be a boolean")
    else:
        drop_revisions = False
    if "patterns" not in data or data["patterns"] is None:
        patterns = tuple(DEFAULT_PATTERNS[kind])
    else:
        patterns = _string_list(data["patterns"], origin=origin, name=name, label="patterns", allow_empty=False)
    if "exclude" not in data or data["exclude"] is None:
        exclude: tuple[str, ...] = ()
    else:
        exclude = _string_list(data["exclude"], origin=origin, name=name, label="exclude", allow_empty=True)
    for pattern in patterns:
        parts = Path(pattern).parts
        if not parts or Path(pattern).anchor or ".." in parts or any("**" in p and p != "**" for p in parts):
            raise SourceError(f"{origin}: source {name} has an invalid relative glob {pattern!r}")
    return Source(name=name, path=path, kind=kind, category=category,
                  patterns=patterns, exclude=exclude, origin=origin,
                  description=description, drop_revisions=drop_revisions)


def _read_list(path: Path, origin: str) -> list[Source]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError, RecursionError) as error:
        raise SourceError(f"cannot read {path}: {error}") from error
    items = raw.get("sources") if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        raise SourceError(f"{path}: expected a list of sources")
    return [_source_from(item, origin) for item in items]


def adhoc_source(path: str, index: int = 0) -> Source:
    if not isinstance(path, str) or not path.strip() or "\0" in path:
        raise SourceError("source path must be a non-empty string without null bytes")
    root = expand_path(path).absolute()
    slug = _normalize_slug(root.name, fallback="extra")
    prefix = "extra-" if index == 0 else f"extra{index}-"
    combined = f"{prefix}{slug}"[:_MAX_SOURCE_NAME_LEN]
    if not _NAME.fullmatch(combined):
        combined = _normalize_slug(combined, fallback="extra")
    return Source(name=combined,
                  path=str(root), kind="knowledge", category="extra",
                  patterns=("*/SKILL.md", "SKILL.md", "*.md"), origin="adhoc")


def _load_raw_sources(extra: list[str] | None = None, *, include_defaults: bool = True) -> list[Source]:
    """Default + user + local + ad-hoc sources without rejecting duplicate names."""
    result: list[Source] = []
    if include_defaults:
        config = os.environ.get("PONEGLYPH_CONFIG", "").strip()
        result.extend(_read_list(Path(config).expanduser() if config else DEFAULT_CONFIG, "default"))
        result.extend(_read_list(user_sources_path(), "user"))
    result.extend(_read_list(local_sources_path(), "local"))
    extras = [p for p in os.environ.get("PONEGLYPH_EXTRA_SOURCES", "").split(os.pathsep) if p.strip()]
    extras += list(extra or [])
    for index, path in enumerate(extras):
        result.append(adhoc_source(path, index))
    return result


def load_sources(extra: list[str] | None = None, *, include_defaults: bool = True) -> list[Source]:
    """Default + local + ad-hoc sources; names must be unique."""
    result = _load_raw_sources(extra, include_defaults=include_defaults)
    seen: set[str] = set()
    for source in result:
        if source.name in seen:
            raise SourceError(f"duplicate source name: {source.name}")
        seen.add(source.name)
    return result


def check_sources(extra: list[str] | None = None, *, include_defaults: bool = True) -> dict[str, object]:
    """Read-only health check of configured sources.

    Reports duplicate source names, missing directories, broken symlinks (root or
    nested), unreadable paths, and overlapping source roots. Never writes to disk.
    """
    sources = _load_raw_sources(extra, include_defaults=include_defaults)
    issues: list[dict[str, str]] = []
    seen_names: set[str] = set()
    resolved_roots: list[tuple[Source, Path]] = []

    for source in sources:
        if source.name in seen_names:
            issues.append({
                "code": "duplicate_name",
                "source": source.name,
                "path": source.path,
                "message": f"duplicate source name: {source.name}",
            })
        else:
            seen_names.add(source.name)

        root = source.root
        try:
            linfo = os.lstat(root)
        except FileNotFoundError:
            issues.append({
                "code": "missing_directory",
                "source": source.name,
                "path": str(root),
                "message": f"source directory does not exist: {root}",
            })
            continue
        except OSError as error:
            issues.append({
                "code": "unreadable_path",
                "source": source.name,
                "path": str(root),
                "message": f"cannot access source path {root}: {error.strerror or error}",
            })
            continue

        if stat.S_ISLNK(linfo.st_mode) and not root.exists():
            issues.append({
                "code": "broken_symlink",
                "source": source.name,
                "path": str(root),
                "message": f"source root is a broken symlink: {root}",
            })
            continue

        if not root.is_dir():
            issues.append({
                "code": "unreadable_path",
                "source": source.name,
                "path": str(root),
                "message": f"source path is not a directory: {root}",
            })
            continue

        try:
            os.listdir(root)
        except OSError as error:
            issues.append({
                "code": "unreadable_path",
                "source": source.name,
                "path": str(root),
                "message": f"cannot read source directory {root}: {error.strerror or error}",
            })
            continue

        resolved_roots.append((source, root.resolve()))

        def _on_walk_error(error: OSError, *, _src: Source = source) -> None:
            bad = error.filename or str(_src.root)
            issues.append({
                "code": "unreadable_path",
                "source": _src.name,
                "path": str(bad),
                "message": f"cannot read directory {bad}: {error.strerror or error}",
            })

        for current, dirs, files in os.walk(root, onerror=_on_walk_error, followlinks=False):
            for entry_name in list(dirs) + list(files):
                full = os.path.join(current, entry_name)
                try:
                    st = os.lstat(full)
                except OSError:
                    continue
                if stat.S_ISLNK(st.st_mode) and not os.path.exists(full):
                    issues.append({
                        "code": "broken_symlink",
                        "source": source.name,
                        "path": full,
                        "message": f"broken symlink inside source {source.name}: {full}",
                    })

    for idx, (first, first_root) in enumerate(resolved_roots):
        for second, second_root in resolved_roots[idx + 1:]:
            if first_root == second_root or first_root.is_relative_to(second_root) or second_root.is_relative_to(first_root):
                issues.append({
                    "code": "overlapping_roots",
                    "source": first.name,
                    "other_source": second.name,
                    "path": str(first_root),
                    "other_path": str(second_root),
                    "message": f"source {first.name} ({first_root}) overlaps with {second.name} ({second_root})",
                })

    return {
        "ok": len(issues) == 0,
        "sources_checked": len(sources),
        "issues": issues,
    }


_LOCK_TIMEOUT = 10.0


@contextmanager
def _local_write_lock() -> Iterator[None]:
    """Serialize read-modify-write of the local source list across processes."""
    path = local_sources_path().with_suffix(".lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    # The lock file is never removed: another process may already hold it open.
    with path.open("a+b") as handle:
        deadline = time.monotonic() + _LOCK_TIMEOUT
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as error:
                if error.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                    raise
                if time.monotonic() >= deadline:
                    raise SourceError(f"timed out waiting for {path}") from error
                time.sleep(0.05)
        try:
            yield
        finally:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            # on POSIX the lock is released when the file is closed


def write_private(path: Path, text: str, *, errors: str = "strict") -> None:
    """Atomically replace path with text, readable by the owner only.

    The file holds copies of indexed notes or the source list, so it is created with mode 0600 (not
    the umask default) and a missing state directory with mode 0700. Data is flushed and fsynced
    before replacing the target, and a failed write cleans up its temp file and keeps the old file."""
    payload = text.encode("utf-8", errors=errors)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    temporary = Path(name)
    closed = False
    try:
        with os.fdopen(descriptor, "wb") as stream:
            closed = True
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if not closed:
            try:
                os.close(descriptor)
            except OSError:
                pass
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


def _write_local(sources: list[Source]) -> None:
    payload = {"sources": [
        {k: v for k, v in s.to_dict().items() if k not in ("origin",)} for s in sources
    ]}
    write_private(local_sources_path(), json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


@_local_write_lock()
def add_local_source(path: str, *, name: str | None = None, kind: str = "knowledge",
                     category: str | None = None, patterns: list[str] | None = None) -> Source:
    if not isinstance(path, str) or not path.strip() or "\0" in path:
        raise SourceError("source path must be a non-empty string without null bytes")
    root = expand_path(path).absolute()
    if not root.is_dir():
        raise SourceError(f"not a directory: {root}")
    if name is None:
        name = _normalize_slug(root.name, fallback="source")
    data = {"name": name, "path": str(root), "kind": kind, "category": category or name}
    if patterns:
        data["patterns"] = patterns
    source = _source_from(data, "local")
    existing = load_sources()
    if any(s.name == source.name for s in existing):
        raise SourceError(f"a source named {source.name} already exists")
    local = _read_list(local_sources_path(), "local")
    _write_local([*local, source])
    return source


@_local_write_lock()
def remove_local_source(name: str) -> Source:
    local = _read_list(local_sources_path(), "local")
    keep = [s for s in local if s.name != name]
    if len(keep) == len(local):
        configured = next((s for s in load_sources() if s.name == name), None)
        if configured is not None and configured.origin == "user":
            raise SourceError(f"{name} is a user-config source; edit {user_sources_path()} instead")
        if configured is not None:
            raise SourceError(f"{name} is a default source; edit src/poneglyph/sources.default.json instead")
        raise SourceError(f"no local source named {name}")
    _write_local(keep)
    return next(s for s in local if s.name == name)


def _excluded(relative: str, source: Source) -> bool:
    name = relative.rsplit("/", 1)[-1]
    if any(part.startswith(".") for part in relative.split("/")):
        return True
    return any(fnmatch.fnmatchcase(relative, pattern) or fnmatch.fnmatchcase(name, pattern)
               for pattern in source.exclude)


_REVISION = re.compile(r"(?P<base>.+)-r(?P<number>\d+)\Z")


def _latest_revisions(paths: list[Path]) -> list[Path]:
    """Keep the unsuffixed file of a note; drop its "-rN" copies, or all but the highest N if it is gone."""
    newest: dict[tuple, tuple] = {}
    names = {(p.parent, p.stem) for p in paths}
    kept = []
    for path in paths:
        match = _REVISION.fullmatch(path.stem)
        if not match:
            kept.append(path)
        elif (path.parent, match["base"]) not in names:
            key = (path.parent, match["base"])
            if key not in newest or int(match["number"]) > newest[key][0]:
                newest[key] = (int(match["number"]), path)
    return kept + [path for _, path in newest.values()]


def _is_link(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def _eligible_stat(root: Path, relative_parts: tuple[str, ...],
                   dir_ok: dict[str, bool] | None = None) -> os.stat_result | None:
    """stat_result for a regular file below root, within the size limit, reached without a link or junction.

    The configured root itself may be a link; only the components below it are checked."""
    try:
        current = str(root)
        last = len(relative_parts) - 1
        if last < 0:
            return None
        for idx, part in enumerate(relative_parts):
            current = os.path.join(current, part)
            if idx < last and dir_ok is not None and current in dir_ok:
                if not dir_ok[current]:
                    return None
                continue
            info = os.lstat(current)
            if _is_link(info):
                if idx < last and dir_ok is not None:
                    dir_ok[current] = False
                return None
            if idx < last and dir_ok is not None:
                dir_ok[current] = True
        if stat.S_ISREG(info.st_mode) and info.st_size <= MAX_INDEX_FILE_BYTES:
            return info
        return None
    except (OSError, ValueError):
        return None


def _eligible(root: Path, path: Path) -> bool:
    """A regular file below root, within the size limit, reached without a link or junction."""
    try:
        parts = path.relative_to(root).parts
    except ValueError:
        return False
    return _eligible_stat(root, parts) is not None


def _iter_source_entries(source: Source) -> list[tuple[Path, os.stat_result]]:
    root = source.root
    if not root.is_dir():
        return []
    seen: set[str] = set()
    dir_ok: dict[str, bool] = {}
    found: list[tuple[Path, os.stat_result]] = []
    for pattern in source.patterns:
        for path in root.glob(pattern):
            rel = path.relative_to(root)
            relative = rel.as_posix()
            if relative in seen or _excluded(relative, source):
                continue
            info = _eligible_stat(root, rel.parts, dir_ok)
            if info is None:
                continue
            seen.add(relative)
            found.append((path, info))
    if source.drop_revisions:
        kept = set(_latest_revisions([p for p, _ in found]))
        found = [(p, info) for p, info in found if p in kept]
    found.sort(key=lambda item: item[0])
    return found


def iter_source_files(source: Source) -> Iterator[Path]:
    """Regular files under the source that match its patterns, sorted, no links."""
    for path, _ in _iter_source_entries(source):
        yield path


def snapshot_sources(sources: list[Source]) -> tuple[str, dict[str, list[tuple[Path, os.stat_result]]]]:
    """Compute the source signature and return the scanned (path, stat) entries per source."""
    digest = hashlib.sha256()
    entries: dict[str, list[tuple[Path, os.stat_result]]] = {}
    for source in sources:
        digest.update(json.dumps(source.to_dict(), sort_keys=True).encode())
        scanned = _iter_source_entries(source)
        entries[source.name] = scanned
        for path, info in scanned:
            digest.update(os.fsencode(path) + f"\0{info.st_size}\0{info.st_mtime_ns}\n".encode())
    return digest.hexdigest(), entries


def signature(sources: list[Source]) -> str:
    """Cheap change detector: configuration plus path, size and mtime of every file."""
    digest = hashlib.sha256()
    for source in sources:
        digest.update(json.dumps(source.to_dict(), sort_keys=True).encode())
        for path, info in _iter_source_entries(source):
            digest.update(os.fsencode(path) + f"\0{info.st_size}\0{info.st_mtime_ns}\n".encode())
    return digest.hexdigest()
