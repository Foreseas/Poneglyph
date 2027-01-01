"""The skill catalog of a running MCP server: loaded once, and again as soon as a file of it changes.

Reading and checking every package takes about a second, and an agent makes several calls for one task. So each
call only looks at the folders: names, sizes and times of all files. If they are as before, the loaded catalog is
still right. In any doubt (a link, a folder that cannot be read, a file changed a moment ago) the catalog is loaded
as if there were no cache, and the loader reports what is wrong. A failed load is never kept.
"""

from __future__ import annotations

import os
import stat
import time
from pathlib import Path
from typing import Callable, Sequence

from poneglyph.library import MAX_PACKAGE_FILES, SkillCatalog, _is_link, default_roots, load_skill_catalog

__all__ = ["CachedCatalog"]

# A file changed twice within one tick of the file system clock can keep its size and time. A state this fresh is
# not trusted, which is the rule git uses for its index.
SETTLE_NS = 2_000_000_000


def _package_files(folder: str) -> list[tuple] | None:
    """Path, type, size and times of everything in one package; None when only the loader can judge it."""
    found: list[tuple] = []
    pending = [folder]
    while pending:
        parent = pending.pop()
        with os.scandir(parent) as entries:
            children = list(entries)
        if parent == folder and not any(child.name.casefold() == "skill.md" for child in children):
            return []  # not a skill, whatever else is in there
        for child in children:
            info = child.stat(follow_symlinks=False)
            if _is_link(info) or len(found) >= MAX_PACKAGE_FILES * 2:
                return None
            if stat.S_ISDIR(info.st_mode):
                pending.append(child.path)
            found.append((child.path, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns))
    return found


def _state(roots: Sequence[Path]) -> tuple | None:
    """What the files of all packages look like from outside; None when that cannot be told reliably."""
    found: list[tuple] = []
    try:
        for root in roots:
            root = Path(root).expanduser().absolute()
            if _is_link(os.lstat(root)):
                return None
            found.append((str(root),))
            with os.scandir(root) as entries:
                folders = sorted((entry for entry in entries if not entry.name.startswith(".")), key=lambda e: e.name)
            for folder in folders:
                if _is_link(folder.stat(follow_symlinks=False)):
                    return None
                if folder.is_dir(follow_symlinks=False):
                    files = _package_files(folder.path)
                    if files is None:
                        return None
                    found.extend(files)
    except OSError:
        return None
    return tuple(found)


def _settled(state: tuple, now: int) -> bool:
    return not any(abs(now - changed) < SETTLE_NS for _, *info in state if info for changed in info[2:])


class CachedCatalog:
    """A catalog loader: call it for the current catalog of the default roots."""

    def __init__(self, load: Callable[[Sequence[Path]], SkillCatalog] = load_skill_catalog):
        self._load = load
        self._known: tuple | None = None
        self._catalog: SkillCatalog | None = None

    def __call__(self) -> SkillCatalog:
        roots = default_roots()
        now = time.time_ns()
        state = _state(roots)  # before loading: a file that changes meanwhile differs from it at the next call
        if state is not None and state == self._known and self._catalog is not None:
            return self._catalog
        self._known = self._catalog = None
        catalog = self._load(roots)
        if state is not None and _settled(state, now):
            self._known, self._catalog = state, catalog
        return catalog
