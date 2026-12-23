"""Read-only diagnostics for a Poneglyph installation, sources, index and lockfile.

    poneglyph doctor [--json]

Never writes or modifies any file on disk.
"""

from __future__ import annotations

import platform
import shutil
import sys
from pathlib import Path
from typing import Any, Sequence

from poneglyph import __version__
from poneglyph.frontmatter import parse_lenient
from poneglyph.index import INDEX_SCHEMA, _slug, check_index, index_path, read_stored
from poneglyph import lockfile
from poneglyph.sources import SourceError, check_sources, config_dir, iter_source_files, load_sources, var_dir

__all__ = ["CHECK_NAMES", "DoctorError", "run_doctor", "render_text", "exit_code"]

CHECK_NAMES: tuple[str, ...] = ("runtime", "sources", "integrity", "index", "lockfile", "mcp", "clients")


class DoctorError(ValueError):
    """Invalid doctor arguments such as an unknown check name."""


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
    if sources is not None:
        report = check_index(sources)
        counts = report["counts"]
        metadata_drift = list(report["metadata_drift"])
        details["fresh"] = report["up_to_date"]
        details["added"] = counts["added"]
        details["modified"] = counts["modified"]
        details["removed"] = counts["removed"]
        details["metadata_drift"] = metadata_drift
        if schema != INDEX_SCHEMA:
            return {
                "name": "index",
                "status": "warn",
                "summary": f"schema {schema} differs from current {INDEX_SCHEMA}; run 'poneglyph update'",
                "details": details,
            }
        if not report["up_to_date"]:
            if counts["added"] or counts["modified"] or counts["removed"]:
                drift = f"+{counts['added']} ~{counts['modified']} -{counts['removed']}"
            elif metadata_drift:
                drift = f"{', '.join(metadata_drift)} changed"
            else:
                drift = "sources changed"
            return {
                "name": "index",
                "status": "warn",
                "summary": f"stale ({drift}, {entries} entries); run 'poneglyph update'",
                "details": details,
            }
    elif schema != INDEX_SCHEMA:
        return {
            "name": "index",
            "status": "warn",
            "summary": f"schema {schema} differs from current {INDEX_SCHEMA}; run 'poneglyph update'",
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


def _check_clients() -> dict[str, Any]:
    from poneglyph.setup.config import SetupError, inspect_setup_status
    try:
        report = inspect_setup_status()
    except (SetupError, OSError) as error:
        return {
            "name": "clients",
            "status": "error",
            "summary": f"client setup inspection failed: {error}",
            "details": {"error": str(error)},
        }
    records = report["clients"]
    summary = report["summary"]
    configured = summary.get("configured", 0)
    not_configured = summary.get("not_configured", 0)
    stale = summary.get("stale_command", 0)
    invalid = summary.get("invalid_config", 0)
    unreadable = summary.get("unreadable", 0)
    details: dict[str, Any] = {"clients": records, "summary": summary}

    issue_parts: list[str] = []
    if invalid:
        names = ", ".join(r["client"] for r in records if r["status"] == "invalid_config")
        issue_parts.append(f"{invalid} invalid config{'s' if invalid != 1 else ''} ({names})")
    if unreadable:
        names = ", ".join(r["client"] for r in records if r["status"] == "unreadable")
        issue_parts.append(f"{unreadable} unreadable config{'s' if unreadable != 1 else ''} ({names})")
    if stale:
        names = ", ".join(r["client"] for r in records if r["status"] == "stale_command")
        issue_parts.append(f"{stale} stale command{'s' if stale != 1 else ''} ({names})")

    if invalid or unreadable:
        return {
            "name": "clients",
            "status": "error",
            "summary": "; ".join(issue_parts),
            "details": details,
        }
    if stale:
        return {
            "name": "clients",
            "status": "warn",
            "summary": "; ".join(issue_parts) + "; run 'poneglyph setup'",
            "details": details,
        }
    if configured:
        return {
            "name": "clients",
            "status": "ok",
            "summary": f"{configured} configured, {not_configured} not configured",
            "details": details,
        }
    return {
        "name": "clients",
        "status": "ok",
        "summary": f"no MCP clients configured ({not_configured} checked)",
        "details": details,
    }


def _entry_id_for_file(source: Any, path: Path) -> str:
    with open(path, "rb") as fh:
        raw = fh.read()
    meta, _ = parse_lenient(raw.decode("utf-8", errors="replace"))
    nested = meta.get("metadata") if isinstance(meta.get("metadata"), dict) else {}
    declared = ""
    for scope in (meta, nested):
        val = scope.get("name")
        if val not in (None, "", [], {}) and not isinstance(val, (dict, list)):
            declared = str(val).strip()
            break
    is_skill = path.name == "SKILL.md"
    folder = path.parent.name if is_skill and path.parent != source.root else (
        source.root.name if is_skill else path.stem)
    return _slug(declared) if declared and len(declared) <= 80 and "\n" not in declared else _slug(folder)


def _check_integrity(sources: list[Any] | None) -> dict[str, Any]:
    try:
        source_report = check_sources()
    except SourceError as error:
        return {
            "name": "integrity",
            "status": "info",
            "summary": "skipped because source configuration could not be loaded",
            "details": {
                "error": str(error),
                "broken_symlinks": [],
                "unreadable_paths": [],
                "missing_paths": [],
                "overlapping_roots": [],
                "duplicate_names": [],
                "unreadable_skills": [],
                "duplicate_keys": [],
                "source_issues": [],
            },
        }

    issues: list[dict[str, Any]] = list(source_report.get("issues") or [])
    broken_symlinks = [
        {"source": item["source"], "path": item["path"]}
        for item in issues if item.get("code") == "broken_symlink"
    ]
    unreadable_paths = [
        {"source": item["source"], "path": item["path"], "message": item["message"]}
        for item in issues if item.get("code") == "unreadable_path"
    ]
    missing_paths = [
        {"source": item["source"], "path": item["path"], "message": item["message"]}
        for item in issues if item.get("code") == "missing_directory"
    ]
    overlapping_roots = [
        {
            "source": item["source"],
            "other_source": item["other_source"],
            "path": item["path"],
            "other_path": item["other_path"],
            "message": item["message"],
        }
        for item in issues if item.get("code") == "overlapping_roots"
    ]
    duplicate_names = [
        {"source": item["source"], "path": item["path"], "message": item["message"]}
        for item in issues if item.get("code") == "duplicate_name"
    ]

    unreadable_skills: list[dict[str, str]] = []
    unreadable_skill_paths: set[str] = set()
    by_full_key: dict[str, list[str]] = {}
    by_bare_id: dict[str, list[tuple[str, str]]] = {}

    if sources is not None:
        for source in sources:
            if not source.root.is_dir():
                continue
            for fpath in iter_source_files(source):
                if str(fpath) in unreadable_skill_paths:
                    continue
                try:
                    entry_id = _entry_id_for_file(source, fpath)
                except OSError as error:
                    if fpath.name == "SKILL.md":
                        unreadable_skill_paths.add(str(fpath))
                        unreadable_skills.append({"source": source.name, "path": str(fpath), "error": str(error)})
                    continue
                full_key = f"{source.name}/{entry_id}"
                by_full_key.setdefault(full_key, []).append(str(fpath))
                by_bare_id.setdefault(entry_id, []).append((source.name, str(fpath)))

    duplicate_keys: list[dict[str, Any]] = []
    for full_key, paths in sorted(by_full_key.items()):
        if len(paths) > 1:
            duplicate_keys.append({"key": full_key, "scope": "within-source", "paths": sorted(paths)})
    for bare_id, items in sorted(by_bare_id.items()):
        distinct_sources = sorted({src for src, _ in items})
        if len(distinct_sources) > 1:
            duplicate_keys.append({
                "key": bare_id,
                "scope": "cross-source",
                "sources": distinct_sources,
                "paths": sorted(path for _, path in items),
            })

    details = {
        "broken_symlinks": broken_symlinks,
        "unreadable_paths": unreadable_paths,
        "missing_paths": missing_paths,
        "overlapping_roots": overlapping_roots,
        "duplicate_names": duplicate_names,
        "unreadable_skills": unreadable_skills,
        "duplicate_keys": duplicate_keys,
        "source_issues": issues,
    }
    parts: list[str] = []
    if overlapping_roots:
        n = len(overlapping_roots)
        parts.append(f"{n} overlapping source root{'s' if n != 1 else ''}")
    if duplicate_names:
        n = len(duplicate_names)
        parts.append(f"{n} duplicate source name{'s' if n != 1 else ''}")
    if missing_paths:
        n = len(missing_paths)
        parts.append(f"{n} missing source path{'s' if n != 1 else ''}")
    if unreadable_paths:
        n = len(unreadable_paths)
        parts.append(f"{n} unreadable source path{'s' if n != 1 else ''}")
    if broken_symlinks:
        n = len(broken_symlinks)
        parts.append(f"{n} broken symlink{'s' if n != 1 else ''}")
    if unreadable_skills:
        n = len(unreadable_skills)
        parts.append(f"{n} unreadable SKILL.md file{'s' if n != 1 else ''}")
    if duplicate_keys:
        n = len(duplicate_keys)
        parts.append(f"{n} duplicate key{'s' if n != 1 else ''}")
    if parts:
        return {
            "name": "integrity",
            "status": "warn",
            "summary": ", ".join(parts),
            "details": details,
        }
    return {
        "name": "integrity",
        "status": "ok",
        "summary": "no source integrity issues, unreadable SKILL.md files or duplicate keys",
        "details": details,
    }


def _validate_checks(checks: Sequence[str] | None) -> list[str]:
    if not checks:
        return list(CHECK_NAMES)
    cleaned = [name.strip() for name in checks]
    unknown = sorted({name for name in cleaned if name not in CHECK_NAMES})
    if unknown:
        valid = ", ".join(CHECK_NAMES)
        raise DoctorError(f"unknown doctor check(s): {', '.join(unknown)} (valid checks: {valid})")
    requested = set(cleaned)
    return [name for name in CHECK_NAMES if name in requested]


def run_doctor(checks: Sequence[str] | None = None) -> dict[str, Any]:
    """Run read-only health checks (all by default, or a selected subset) and return a structured report."""
    selected = _validate_checks(checks)
    needs_sources = any(name in selected for name in ("sources", "integrity", "index", "lockfile"))
    src_check: dict[str, Any] | None = None
    sources: list[Source] | None = None
    if needs_sources:
        src_check, sources = _check_sources()
    results: list[dict[str, Any]] = []
    for name in selected:
        if name == "runtime":
            results.append(_check_runtime())
        elif name == "sources" and src_check is not None:
            results.append(src_check)
        elif name == "integrity":
            results.append(_check_integrity(sources))
        elif name == "index":
            results.append(_check_index(sources))
        elif name == "lockfile":
            results.append(_check_lockfile(sources))
        elif name == "mcp":
            results.append(_check_mcp())
        elif name == "clients":
            results.append(_check_clients())
    counts = {level: sum(1 for c in results if c["status"] == level) for level in ("ok", "info", "warn", "error")}
    healthy = counts["warn"] == 0 and counts["error"] == 0
    return {"healthy": healthy, "summary": counts, "checks": results}


def exit_code(report: dict[str, Any], *, strict: bool = False) -> int:
    if strict:
        counts = report.get("summary") or {}
        return 1 if (counts.get("warn", 0) > 0 or counts.get("error", 0) > 0) else 0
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


def render_github_annotations(report: dict[str, Any]) -> str:
    """Render doctor warnings and errors as GitHub Actions annotations."""
    from poneglyph.github_actions import format_github_annotation

    lines: list[str] = []
    for check in report.get("checks", []):
        status = check.get("status")
        if status == "error":
            level = "error"
        elif status == "warn":
            level = "warning"
        else:
            continue
        lines.append(
            format_github_annotation(
                level,
                str(check.get("summary", "")),
                title=str(check.get("name", "doctor")),
            )
        )
    return "\n".join(lines)
