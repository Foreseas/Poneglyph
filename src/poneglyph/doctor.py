"""Read-only diagnostics for a Poneglyph installation, sources, index and lockfile.

    poneglyph doctor [--json]

Never writes or modifies any file on disk.
"""

from __future__ import annotations

import platform
import shutil
import sys
from pathlib import Path
from typing import Any

from poneglyph import __version__
from poneglyph.index import INDEX_SCHEMA, index_path, lexicon, read_stored
from poneglyph import lockfile
from poneglyph.sources import SourceError, config_dir, load_sources, signature, var_dir

__all__ = ["run_doctor", "render_text", "exit_code"]


def _check_runtime() -> dict[str, Any]:
    py_ver = platform.python_version()
    cfg = config_dir()
    var = var_dir()
    return {
        "name": "runtime",
        "status": "ok",
        "summary": f"poneglyph {__version__} on Python {py_ver}",
        "details": {
            "version": __version__,
            "python": py_ver,
            "executable": sys.executable,
            "config_dir": str(cfg),
            "config_dir_exists": cfg.is_dir(),
            "var_dir": str(var),
            "var_dir_exists": var.is_dir(),
        },
    }


def _check_sources() -> tuple[dict[str, Any], list[Any] | None]:
    try:
        sources = load_sources()
    except SourceError as error:
        return {
            "name": "sources",
            "status": "error",
            "summary": f"source configuration error: {error}",
            "details": {"error": str(error)},
        }, None
    missing = [s.name for s in sources if not s.root.is_dir()]
    items = [
        {"name": s.name, "kind": s.kind, "origin": s.origin, "path": str(s.root), "exists": s.root.is_dir()}
        for s in sources
    ]
    if missing:
        return {
            "name": "sources",
            "status": "warn",
            "summary": f"{len(sources)} configured, {len(missing)} missing ({', '.join(missing)})",
            "details": {"count": len(sources), "missing": missing, "sources": items},
        }, sources
    return {
        "name": "sources",
        "status": "ok",
        "summary": f"{len(sources)} configured, all directories present",
        "details": {"count": len(sources), "missing": [], "sources": items},
    }, sources


def _check_index(sources: list[Any] | None) -> dict[str, Any]:
    path = index_path()
    if not path.exists():
        return {
            "name": "index",
            "status": "info",
            "summary": f"not built yet ({path}); run 'poneglyph update' or any search",
            "details": {"path": str(path), "exists": False},
        }
    data = read_stored()
    if data is None:
        return {
            "name": "index",
            "status": "error",
            "summary": f"stored index is unreadable or corrupt ({path}); run 'poneglyph update'",
            "details": {"path": str(path), "exists": True, "valid": False},
        }
    schema = data.get("schema")
    entries = len(data.get("entries", []))
    problems = data.get("problems", [])
    built = data.get("built")
    details: dict[str, Any] = {
        "path": str(path),
        "exists": True,
        "valid": True,
        "schema": schema,
        "expected_schema": INDEX_SCHEMA,
        "entries": entries,
        "built": built,
        "problems": len(problems),
    }
    if schema != INDEX_SCHEMA:
        return {
            "name": "index",
            "status": "warn",
            "summary": f"schema {schema} differs from current {INDEX_SCHEMA}; run 'poneglyph update'",
            "details": details,
        }
    if sources is not None:
        current_sig = signature(sources)
        current_lex = lexicon().fingerprint
        sig_match = data.get("signature") == current_sig
        lex_match = data.get("lexicon") == current_lex
        details["fresh"] = sig_match and lex_match
        if not sig_match or not lex_match:
            reason = "sources changed" if not sig_match else "lexicon changed"
            return {
                "name": "index",
                "status": "warn",
                "summary": f"stale ({reason}, {entries} entries); run 'poneglyph update'",
                "details": details,
            }
    if problems:
        return {
            "name": "index",
            "status": "warn",
            "summary": f"{entries} entries indexed with {len(problems)} source problem(s)",
            "details": details,
        }
    return {
        "name": "index",
        "status": "ok",
        "summary": f"{entries} entries, fresh (schema {schema})",
        "details": details,
    }


def _check_lockfile(sources: list[Any] | None) -> dict[str, Any]:
    path = lockfile.default_path()
    if not path.exists():
        return {
            "name": "lockfile",
            "status": "info",
            "summary": f"not configured ({path}); run 'poneglyph lock' to create one",
            "details": {"path": str(path), "exists": False},
        }
    try:
        stored = lockfile.load_lock(path)
        current = lockfile.build_lock(sources)
        report = lockfile.compare(stored, current)
    except (lockfile.LockError, SourceError, OSError) as error:
        return {
            "name": "lockfile",
            "status": "error",
            "summary": f"lockfile error ({path}): {error}",
            "details": {"path": str(path), "exists": True, "error": str(error)},
        }
    if not report["in_sync"]:
        added, removed, changed = len(report["added"]), len(report["removed"]), len(report["changed"])
        return {
            "name": "lockfile",
            "status": "warn",
            "summary": f"drift detected (+{added} -{removed} ~{changed}); run 'poneglyph lock --check' for details",
            "details": {
                "path": str(path),
                "exists": True,
                "in_sync": False,
                "added": added,
                "removed": removed,
                "changed": changed,
            },
        }
    return {
        "name": "lockfile",
        "status": "ok",
        "summary": f"in sync ({len(current['entries'])} entries)",
        "details": {"path": str(path), "exists": True, "in_sync": True, "entries": len(current["entries"])},
    }


def _check_mcp() -> dict[str, Any]:
    binary = shutil.which("poneglyph-mcp")
    if binary:
        return {
            "name": "mcp",
            "status": "ok",
            "summary": f"poneglyph-mcp found on PATH ({binary})",
            "details": {"binary": binary},
        }
    return {
        "name": "mcp",
        "status": "info",
        "summary": "poneglyph-mcp not on PATH (use 'python -m poneglyph mcp' or 'poneglyph setup --print-config')",
        "details": {"binary": None},
    }


def run_doctor() -> dict[str, Any]:
    """Run all read-only health checks and return a structured report."""
    checks: list[dict[str, Any]] = [_check_runtime()]
    src_check, sources = _check_sources()
    checks.append(src_check)
    checks.append(_check_index(sources))
    checks.append(_check_lockfile(sources))
    checks.append(_check_mcp())
    counts = {level: sum(1 for c in checks if c["status"] == level) for level in ("ok", "info", "warn", "error")}
    healthy = counts["warn"] == 0 and counts["error"] == 0
    return {"healthy": healthy, "summary": counts, "checks": checks}


def exit_code(report: dict[str, Any]) -> int:
    return 0 if report["healthy"] else 1


def render_text(report: dict[str, Any], escape: Any = lambda s: s) -> str:
    badges = {"ok": "OK   ", "info": "INFO ", "warn": "WARN ", "error": "ERROR"}
    lines = []
    for check in report["checks"]:
        badge = badges.get(check["status"], check["status"].upper())
        lines.append(f"[{badge}] {check['name']:<10} {escape(check['summary'])}")
    s = report["summary"]
    status = "healthy" if report["healthy"] else "issues found"
    lines.append(f"doctor: {status} ({s['ok']} ok, {s['info']} info, {s['warn']} warn, {s['error']} error)")
    return "\n".join(lines)
