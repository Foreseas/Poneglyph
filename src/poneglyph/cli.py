"""poneglyph: a skill browser for AI agents.

Skill index (all sources, see "poneglyph sources"):
    find WORDS        a short list of skills for a task, to choose from
    search QUERY      rank skills, guides and knowledge notes
    list              list entries (filter by --category/--source/--kind)
    open NAME         print one entry in full (a unique name, source/ID or a path)
    categories        categories with entry counts (--topics for topics, --tags for tags)
    update            rebuild the index (--pull: git pull --ff-only first)
    sources           list, add or remove index sources
    serve             local web UI on 127.0.0.1

Strict library and integrations:
    new               scaffold a new skill package with a valid SKILL.md
    validate          check skill packages against the strict library format
    skills ...        find/list/search/open/validate/index the MCP catalog as JSON
    mcp               run the MCP stdio server (skill_find, skill_open, skill_search, skill_list)
    tools export      print the MCP tool definitions for other runtimes
    setup             register the MCP server with agent hosts
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, NoReturn, Sequence

from poneglyph import __version__
from poneglyph.find import CHOICES, MAX_CHOICES
from poneglyph.terminal import escape_json_text, escape_terminal, is_terminal

__all__ = ["main"]


def _utf8_stdout() -> None:
    """UTF-8 output with plain LF line ends on every platform (Windows would write CRLF)."""
    for stream, options in ((sys.stdout, {"newline": "\n", "errors": "backslashreplace"}), (sys.stderr, {})):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", **options)
            except (ValueError, OSError):
                pass


def _out(text: str = "") -> None:
    if is_terminal(sys.stdout):
        text = escape_terminal(text, keep_layout=True)
    print(text)


def _print_json(payload: Any) -> None:
    text = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False)
    if is_terminal(sys.stdout):
        text = escape_json_text(text)
    print(text)


def _error(message: str) -> None:
    print(f"error: {escape_terminal(str(message))}", file=sys.stderr)


def _fail(args: argparse.Namespace, error: Exception | str) -> int:
    """Report an error as {"error": ...} on stdout with --json, otherwise on stderr; exit code 2."""
    if getattr(args, "json", False):
        _print_json({"error": str(error)})
    else:
        _error(str(error))
    return 2


def _program() -> str:
    """The command that started this program, so that a printed hint can be used as it is.

    An installed copy is started by <folder>/bin/launch.py and is usually not on the PATH; the installer
    writes agents the full path (poneglyph.installer.shell_command) and the hints name the same one."""
    script = Path(sys.argv[0] if sys.argv else "")
    if script.name != "launch.py" or not script.is_absolute():
        return "poneglyph"
    from poneglyph.installer import launcher_path, shell_command
    return shell_command(launcher_path(script.parent.parent))


def _short(text: str, width: int = 110) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= width else text[: width - 1] + "\u2026"


# -- parser ---------------------------------------------------------------

class _UsageError(SystemExit):
    """A command line that does not fit the parser: exit code 2, as argparse has it. _main reports it."""

    def __init__(self, parser: argparse.ArgumentParser, message: str) -> None:
        super().__init__(2)
        self.parser, self.message = parser, message


class _Parser(argparse.ArgumentParser):
    """An argument parser that leaves the error report to _main, which knows whether JSON was asked for."""

    def error(self, message: str) -> NoReturn:
        raise _UsageError(self, message)


def _usage_hint(message: str) -> str:
    """What was probably meant, when the message is about an unknown command or option value."""
    found = re.search(r"invalid choice: (['\"])(.*?)\1 \(choose from (.*)\)", message, re.S)
    if found is None:
        return ""
    close = difflib.get_close_matches(found[2].casefold(), re.findall(r"[\w-]+", found[3]), n=1)
    if close:
        return f"did you mean '{close[0]}'?"
    if message.startswith("argument COMMAND:"):
        return f'to look for a skill: {_program()} find "KEY WORDS"'
    return ""


def _report_usage_error(error: _UsageError, argv: Sequence[str]) -> NoReturn:
    """Exit code 2 as argparse does it, but as {"error": ...} on stdout when the command line asks for JSON."""
    message, hint = error.message, _usage_hint(error.message)
    options = argv[:argv.index("--")] if "--" in argv else argv
    if "--json" in options:
        _print_json({"error": f"{message}; {hint}" if hint else message})
    else:
        error.parser.print_usage(sys.stderr)
        print(f"{error.parser.prog}: error: {escape_terminal(message)}", file=sys.stderr)
        if hint:
            print(hint, file=sys.stderr)
    raise SystemExit(2)


def _build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="poneglyph", description="Shared skill browser for AI agents.",
                     formatter_class=argparse.RawDescriptionHelpFormatter,
                     epilog="Run 'poneglyph COMMAND -h' for details.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    indexed = argparse.ArgumentParser(add_help=False)
    indexed.add_argument("--source", action="append", metavar="DIR", dest="extra_sources",
                         help="Also index this directory for this call only (repeatable).")
    indexed.add_argument("--json", action="store_true", help="Machine-readable output.")
    filters = argparse.ArgumentParser(add_help=False)
    filters.add_argument("--category", help="Only entries in this category or topic, or with this tag.")
    filters.add_argument("--tag", action="append", dest="tags", metavar="TAG",
                         help="Only entries with this tag (case-insensitive, repeatable).")
    filters.add_argument("--in", dest="source", metavar="SOURCE", help="Only entries from this source.")
    filters.add_argument("--kind", choices=("skill", "guide", "knowledge"))

    context = argparse.ArgumentParser(add_help=False)
    context.add_argument("--context", action="append", metavar="TEXT",
                         help="Project context for variant picks, e.g. \"react app, casual tone\" (repeatable).")
    context.add_argument("--context-file", action="append", metavar="FILE",
                         help="Project file whose name and start count as context, e.g. package.json (repeatable).")

    p = sub.add_parser("find", parents=[indexed, filters],
                       help="List the best skills for a task, with a short description of each to choose from.")
    p.add_argument("query", nargs="+", help="The task in 2 to 6 key words; English works best.")
    p.add_argument("--limit", type=int, default=CHOICES, metavar="N",
                   help=f"Number of skills, 1 to {MAX_CHOICES} (default: {CHOICES}).")
    p = sub.add_parser("search", parents=[indexed, filters, context], help="Search the skill index.")
    p.add_argument("query", nargs="+")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--offset", type=int, default=0, metavar="N",
                   help="Skip the first N matching results (default: 0).")
    p.add_argument("--explain", action="store_true",
                   help="Show parsed query terms, translations, matched fields and confidence gate decisions.")
    p.add_argument("--keys-only", action="store_true",
                   help="Print only one <source>/<id> key per line.")
    p = sub.add_parser("list", parents=[indexed, filters], help="List indexed entries.")
    p.add_argument("--sort", choices=("key", "title", "source", "kind"), default=None,
                   help="Sort entries by key, title, source or kind.")
    p.add_argument("--limit", type=int, default=None, help="Maximum number of entries to print.")
    p.add_argument("--offset", type=int, default=0, metavar="N",
                   help="Skip the first N matching entries (default: 0).")
    p.add_argument("--count", action="store_true", help="Print only the number of matching entries.")
    p.add_argument("--keys-only", action="store_true",
                   help="Print only one <source>/<id> key per line.")
    p = sub.add_parser("open", parents=[indexed], help="Print one entry in full.")
    p.add_argument("id", help="Full key source/id (a bare id only if it names one entry), or a file path.")
    p.add_argument("--raw", action="store_true", help="Only the file, exactly as it is: no header lines, and a skill with its metadata.")
    p.add_argument("--metadata", action="store_true",
                   help="Print structured entry metadata without the file content.")
    p.add_argument("--toc", action="store_true",
                   help="Print the entry's Markdown headings as a table of contents.")
    p.add_argument("--section", action="append", dest="sections", metavar="HEADING",
                   help="Print only the Markdown section(s) matching HEADING (repeatable).")
    p.add_argument("--file", metavar="PATH",
                   help="Print another file of the skill instead, such as references/background.md.")
    p = sub.add_parser("categories", help="Categories with entry counts.")
    p.add_argument("--tags", action="store_true", help="List tags instead of categories.")
    p.add_argument("--topics", action="store_true", help="List the topics of the skills instead of categories.")
    p.add_argument("--min-entries", type=int, default=None, metavar="N",
                   help="Only include categories or tags with at least N entries.")
    p.add_argument("--limit", type=int, default=None, metavar="N",
                   help="Maximum number of categories or tags to print.")
    p.add_argument("--source", dest="source_filter", default=None, metavar="SOURCE",
                   help="Only count categories or tags from entries in this source.")
    p.add_argument("--json", action="store_true", help="Machine-readable output.")
    p.set_defaults(extra_sources=None)
    p = sub.add_parser("tags", help="List tags with entry counts.")
    p.add_argument("--min-entries", type=int, default=None, metavar="N",
                   help="Only include tags with at least N entries.")
    p.add_argument("--limit", type=int, default=None, metavar="N",
                   help="Maximum number of tags to print.")
    p.add_argument("--source", dest="source_filter", default=None, metavar="SOURCE",
                   help="Only count tags from entries in this source.")
    p.add_argument("--category", default=None, metavar="CATEGORY",
                   help="Only count tags from entries in this category.")
    p.add_argument("--json", action="store_true", help="Machine-readable output.")
    p.set_defaults(extra_sources=None)
    p = sub.add_parser("update", parents=[indexed], help="Rebuild the index (after adding skills).")
    p.add_argument("--pull", action="store_true", help="git pull --ff-only the install first.")
    p.add_argument("--check", action="store_true",
                   help="Check whether the stored index matches current sources without writing it.")
    p.add_argument("--format", choices=("text", "json", "github"), default=None,
                   help="Output format for --check: text, json or github (GitHub Actions annotations).")

    p = sub.add_parser("sources", help="List, add or remove index sources.")
    p.add_argument("--json", action="store_true")
    ssub = p.add_subparsers(dest="sources_command")
    a = ssub.add_parser("add", help="Register a directory as a local source.")
    a.add_argument("path")
    a.add_argument("--name")
    a.add_argument("--kind", choices=("skill", "guide", "knowledge"), default="knowledge")
    a.add_argument("--category")
    a.add_argument("--pattern", action="append", dest="patterns",
                   help="Glob relative to the directory (default: */SKILL.md and *.md).")
    r = ssub.add_parser("remove", help="Remove a local source.")
    r.add_argument("name")
    for command in (a, r, ssub.add_parser("list", help="List sources (default).")):
        command.add_argument("--json", action="store_true", dest="check_json", help="Machine-readable output.")
    c = ssub.add_parser("check", help="Validate configured sources (read-only).")
    c.add_argument("--json", action="store_true", dest="check_json", help="Machine-readable output.")
    c.add_argument("--format", choices=("text", "json", "github"), default=None, dest="check_format",
                   help="Output format: text, json or github (GitHub Actions annotations).")

    p = sub.add_parser("serve", help="Local web UI (loopback only).")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)

    p = sub.add_parser("new", help="Scaffold a new skill package with a valid SKILL.md.")
    p.add_argument("id", help="Skill id: lowercase hyphenated slug, 1 to 64 characters.")
    p.add_argument("--dir", type=Path, default=None, metavar="PATH",
                   help="Parent directory for the new package (default: current working directory).")
    p.add_argument("--description", default=None, metavar="TEXT",
                   help="Skill description (default: a placeholder the author should replace).")
    p.add_argument("--force", action="store_true",
                   help="Replace SKILL.md if the package folder already exists; other files are kept.")

    p = sub.add_parser("validate", help="Check skill packages against the strict library format.")
    p.add_argument("--root", type=Path, action="append",
                   help="Skill root to check (repeatable); default: bundled library + PONEGLYPH_SKILL_ROOT.")

    p = sub.add_parser("lint", help="Lint skills: structure checks, a 0-100 score and a security scan.")
    p.add_argument("paths", nargs="*", metavar="PATH",
                   help="Skill folder, SKILL.md or skills root (default: the configured skill sources).")
    p.add_argument("--json", action="store_true", help="Machine-readable output.")
    p.add_argument("--format", choices=("text", "json", "sarif", "github"), default=None,
                   help="Output format: text, json, sarif (SARIF 2.1.0) or github (GitHub Actions annotations).")
    p.add_argument("--strict", action="store_true", help="Exit non-zero on warnings too.")
    p.add_argument("--min-score", type=int, default=None, metavar="N",
                   help="Exit non-zero if any skill scores below N (0-100).")
    p.add_argument("--summary-only", action="store_true",
                   help="Print only the aggregate summary without per-skill details.")
    p.add_argument("--rule", action="append", dest="rules", metavar="CODE",
                   help="Only run this lint rule code (repeatable).")
    p.add_argument("--ignore-rule", action="append", dest="ignore_rules", metavar="CODE",
                   help="Ignore findings from this lint rule code (repeatable).")
    p.add_argument("--category", action="append", dest="categories", metavar="CAT",
                   help="Only run lint rules in this category (repeatable: metadata, structure, security, variant, discovery).")
    p.add_argument("--discovery", action="store_true",
                   help="run each skill's example-task as a search and warn when the skill is not in the top 3")
    p.add_argument("--list-rules", action="store_true",
                   help="List available lint rule codes, severities and descriptions, then exit.")

    p = sub.add_parser("lock", help="Write a lockfile of content hashes for the configured sources, or check it.")
    p.add_argument("--out", type=Path, help="Lockfile path (default: <config dir>/poneglyph.lock.json).")
    p.add_argument("--check", action="store_true", help="Compare the sources with the lockfile; exit 1 on drift.")
    p.add_argument("--json", action="store_true", help="Machine-readable output.")

    p = sub.add_parser("doctor", help="Check installation, sources, index freshness and lockfile health.")
    p.add_argument("--json", action="store_true", help="Machine-readable output.")
    p.add_argument("--format", choices=("text", "json", "github"), default=None,
                   help="Output format: text, json or github (GitHub Actions annotations).")
    p.add_argument("--check", action="append", dest="checks", metavar="NAME",
                   help="Only run this health check (repeatable: runtime, sources, integrity, index, lockfile, mcp, clients).")
    p.add_argument("--strict", action="store_true",
                   help="Exit 1 when any check reports a warning or error.")

    p_skills = sub.add_parser("skills", help="The MCP skill catalog as JSON (0.2 compatible).")
    skill_sub = p_skills.add_subparsers(dest="skill_command", required=True)
    for operation in ("find", "list", "search", "open", "validate", "index"):
        command = skill_sub.add_parser(operation, parents=[context] if operation == "search" else [])
        command.add_argument("--root", type=Path, action="append",
                             help="Use exactly these skill roots instead of the defaults.")
        if operation in ("list", "search"):
            command.add_argument("--tag", action="append", dest="tags")
            command.add_argument("--limit", type=int, default=20)
            command.add_argument("--offset", type=int, default=0)
        if operation in ("find", "search"):
            command.add_argument("query")
        if operation == "find":
            command.add_argument("--limit", type=int, default=CHOICES)
        if operation == "open":
            command.add_argument("id")
            command.add_argument("--fingerprint")
            command.add_argument("--resource")
            command.add_argument("--format", choices=("json", "markdown"), default="json")
        if operation == "index":
            command.add_argument("--json", action="store_true",
                                 help="Print the read-only catalog index as JSON (the only format).")

    sub.add_parser("mcp", help="Run the MCP stdio server.")
    p_tools = sub.add_parser("tools", help="Export the MCP tool definitions.")
    tools_sub = p_tools.add_subparsers(dest="tools_command", required=True)
    export = tools_sub.add_parser("export")
    export.add_argument("--format", choices=("openai", "anthropic", "mcp", "openapi"), required=True,
                        help="openai/anthropic tool lists, MCP tools/list, or documentation-only OpenAPI 3.1.")

    sub.add_parser("uninstall", help="Remove an installation made by tools/install.py (its program folder and skill files).")
    p_setup = sub.add_parser("setup", help="Connect Poneglyph to detected agent hosts.")
    p_setup.add_argument("--client", action="append",
                         choices=("auto", "kiro", "claude", "codex", "opencode", "agy"))
    p_setup.add_argument("--dry-run", action="store_true", help="Report changes without modifying configuration.")
    p_setup.add_argument("--status", action="store_true",
                         help="Inspect supported MCP client config locations read-only and report status.")
    p_setup.add_argument("--json", action="store_true", help="Output status as JSON (requires --status).")
    p_setup.add_argument("--print-config", nargs="?", const="all", metavar="CLIENT",
                         choices=("all", "generic", "kiro", "claude", "codex", "opencode", "agy"),
                         help="Print the MCP registration setup would create and write nothing.")
    return parser


# -- skill index commands -------------------------------------------------

def _index(args: argparse.Namespace, refresh: bool = False):
    from poneglyph.index import load_index
    return load_index(args.extra_sources, refresh=refresh)


def _filters(args: argparse.Namespace) -> dict[str, Any]:
    return {"category": args.category, "source": args.source, "kind": args.kind, "tags": getattr(args, "tags", None)}


def _warn_unknown_filters(index, args: argparse.Namespace) -> None:
    """Tell the user on stderr when --category or --in names something no entry has, so an empty result is not a mystery."""
    category = getattr(args, "category", None)
    source = getattr(args, "source", None) or getattr(args, "source_filter", None)
    if category:
        known = {c.casefold() for e in index.entries for c in e["categories"] + e["topics"] + e["tags"]}
        if category.casefold() not in known:
            print(f"note: no entry has the category or tag '{escape_terminal(category)}'; run 'poneglyph categories' "
                  "(or 'poneglyph categories --topics') to see the valid ones.", file=sys.stderr)
    tags = getattr(args, "tags", None) or ()
    if tags:
        known_tags = {t.casefold() for e in index.entries for t in e["tags"]}
        for tag in tags:
            if tag.strip() and tag.strip().casefold() not in known_tags:
                print(f"note: no entry has the tag '{escape_terminal(tag)}'; run 'poneglyph categories --tags' to see the valid ones.",
                      file=sys.stderr)
    if source and source not in {e["source"] for e in index.entries}:
        print(f"note: no source named '{escape_terminal(source)}'; run 'poneglyph sources' to see the registered ones.", file=sys.stderr)


FIND_NONE_FITS = "If none fits, search once more with other English words, or go on without a skill."


def _run_find(args: argparse.Namespace) -> int:
    """The best skills for a task, short enough to compare. The reader picks one or none (poneglyph.find)."""
    from poneglyph.search import QueryError
    from poneglyph.trust import LEVELS
    query = " ".join(args.query)
    if not 1 <= args.limit <= MAX_CHOICES:
        return _fail(args, f"--limit must be from 1 to {MAX_CHOICES}")
    index = _index(args)
    _warn_unknown_filters(index, args)
    try:
        found = index.find(query, limit=args.limit, **_filters(args))
    except QueryError as error:
        return _fail(args, error)
    if args.json:
        _print_json(found)
        return 0
    skills, total = found["skills"], found["total_indexed"]
    if not skills:
        _out(f'No skill contains a word of "{query}" ({total} searched).')
        _out(FIND_NONE_FITS)
        return 0
    if found["good_match"]:
        _out(f'{len(skills)} of {total} skills for "{query}", best match first. Choose by the text, not by the place in the list:')
    else:
        _out(f'No skill matches "{query}" well. The closest of {total}:')
    for skill in skills:
        notes = [skill["kind"]] if skill["kind"] != "skill" else []
        notes += [LEVELS[skill["trust"]["level"]]] if skill["trust"] else []
        _out(f"- {skill['name']}" + (f"  ({', '.join(notes)})" if notes else ""))
        _out(f"  {skill['summary']}")
    _out(f"Read the one that fits: {_program()} open NAME")
    _out(FIND_NONE_FITS)
    return 0


def _run_search(args: argparse.Namespace) -> int:
    from poneglyph.index import NO_MATCH_HINT, NO_MATCH_MESSAGE
    from poneglyph.search import QueryError
    from poneglyph.trust import LEVELS
    query = " ".join(args.query)
    if not 1 <= args.limit <= 100:
        return _fail(args, "--limit must be from 1 to 100")
    offset = getattr(args, "offset", 0)
    if offset < 0:
        return _fail(args, "--offset must be a non-negative integer")
    if args.keys_only and args.json:
        return _fail(args, "--keys-only cannot be combined with --json")
    if args.keys_only and args.explain:
        return _fail(args, "--keys-only cannot be combined with --explain")
    index = _index(args)
    _warn_unknown_filters(index, args)
    try:
        all_hits, notes = index.search_variants(
            query, limit=max(len(index.entries), 1), context=_context(args), **_filters(args)
        )
    except QueryError as error:
        return _fail(args, error)
    total = len(all_hits)
    hits = all_hits[offset : offset + args.limit]
    if args.keys_only:
        for hit in hits:
            _out(hit["key"])
        return 0
    if args.json:
        payload = {
            "query": query,
            "total_indexed": len(index.entries),
            "total": total,
            "limit": args.limit,
            "offset": offset,
            "results": hits,
        }
        if total == 0:
            payload["message"] = NO_MATCH_MESSAGE
        guide = index.guidance(query, all_hits, **_filters(args))
        if guide is not None:
            payload["guidance"] = guide
        if notes:
            payload["variants"] = notes
        if args.explain:
            payload["explanation"] = index.explain(query, limit=args.limit, **_filters(args))
        _print_json(payload)
        return 0
    guide = index.guidance(query, all_hits, **_filters(args))
    if total == 0:
        _out(f"{NO_MATCH_MESSAGE} for \"{query}\" ({len(index.entries)} entries indexed).")
        if guide is None:
            _out(NO_MATCH_HINT)
        _print_guidance(guide)
        if args.explain:
            _print_explanation(index.explain(query, limit=min(args.limit, 5), **_filters(args)))
        return 0
    if not hits:
        _out(f"0 results shown for \"{query}\" ({total} total matches, offset {offset}, {len(index.entries)} entries indexed)")
        if args.explain:
            _print_explanation(index.explain(query, limit=min(args.limit, 5), **_filters(args)))
        return 0
    if offset > 0:
        _out(
            f"showing {offset + 1}-{offset + len(hits)} of {total} results for \"{query}\" "
            f"({len(index.entries)} entries indexed)"
        )
    else:
        _out(f"{len(hits)} result{'s' if len(hits) != 1 else ''} for \"{query}\" ({len(index.entries)} entries indexed)")
    for number, hit in enumerate(hits, start=offset + 1):
        name = hit["key"]
        check = f" · {LEVELS[hit['trust']['level']]}" if hit["trust"] else ""
        _out(f"{number:2}. {name}  [{hit['source']} · {hit['kind']} · score {hit['score']}{check}]"
             + (" (weak match)" if hit.get("low_confidence") else ""))
        _out(f"    {_short(hit['description'])}")
        if hit["snippet"]:
            _out(f"    > {_short(hit['snippet'], 106)}")
    for note in notes:
        _out(_variant_line(note))
    if hits[0]["low_confidence"]:
        _out("No clear match: open one only if its description fits your task.")
    else:
        _out(f"Read one with: {_program()} open {hits[0]['key']}")
    _print_guidance(guide)
    if args.explain:
        _print_explanation(index.explain(query, limit=min(args.limit, 5), **_filters(args)))
    return 0


def _print_explanation(explanation: dict[str, Any]) -> None:
    _out("")
    _out(f"Explanation (docs={explanation['total_docs']}, considered={explanation['candidates_considered']}, "
         f"scale={explanation['score_scale']}):")
    _out("  Terms:")
    for item in explanation["terms"]:
        flags = ["topic" if item["is_topic"] else "generic"]
        if item["is_foreign"]:
            flags.append("foreign")
        if item["weight"] < 1.0:
            flags.append(f"{'filler' if item['is_filler'] else 'compound'}:{item['weight']}")
        alts = [f"{a['kind']}:{a['token']}" for a in item["alternatives"] if a["kind"] != "query"]
        alt_text = f" -> {', '.join(alts[:6])}" if alts else ""
        _out(f"    - {item['term']} (stem={item['stem']}, {', '.join(flags)}){alt_text}")
    candidates = explanation["top_candidates"]
    if not candidates:
        _out("  Candidates: none matched any query term")
        return
    _out("  Top candidates:")
    for cand in candidates:
        gate = "pass" if cand["confident"] else "reject"
        weak = ", weak" if cand["weak"] else ""
        _out(f"    - {cand['key']}  score={cand['score']} (scaled={cand['scaled_score']})  "
             f"fields={cand['distinct_field_count']} (evidence={cand['field_evidence']})  "
             f"match={cand['match']:.2f} (named={cand['evidence']:.2f}, lead={cand['lead']:.1f}x)  "
             f"gate={gate}:{cand['confidence_reason']}{weak}  "
             f"topics={cand['specific_hits']}/{cand['specific_terms']}")
        for match in cand["term_matches"]:
            via = f" via {match['kind']}:{match['via']}" if match["kind"] != "query" else ""
            _out(f"        {match['term']}{via} -> {', '.join(match['fields'])}")


def _context(args: argparse.Namespace) -> str:
    """The --context texts plus the --context-file hints as one context string."""
    from poneglyph.variants import context_from_files
    parts = list(getattr(args, "context", None) or [])
    if getattr(args, "context_file", None):
        parts.append(context_from_files(args.context_file))
    return "\n".join(parts)


def _variant_line(note: dict) -> str:
    """One line per variant domain: the pick and the alternatives."""
    pick = note["pick"]
    if note["selected"]:
        head = f"Variant ({note['family']}): {note['selected']}, from the {note['source']}"
    elif pick:
        asked = f" ({', '.join(note['requested'])} not available)" if note["requested"] else ""
        kind = "default" if note["default"] and note["default"]["id"] == pick["id"] else "best match"
        head = f"Variant ({note['family']}): none named{asked}; {kind} {pick['variant']}"
    else:
        head = f"Variant ({note['family']}): none named"
    others = ", ".join(f"{alt['variant']} ({alt['id']})" for alt in note["alternatives"][:8])
    return head + (f". Alternatives: {others}" if others else "")


def _print_guidance(guide: dict | None) -> None:
    if guide is not None:
        _out("")
        _out("Query guide:")
        for line in guide["text"].splitlines():
            _out(f"  {line}")


def _run_list(args: argparse.Namespace) -> int:
    if args.limit is not None and args.limit < 1:
        return _fail(args, "--limit must be a positive integer")
    offset = getattr(args, "offset", 0)
    if offset < 0:
        return _fail(args, "--offset must be a non-negative integer")
    if args.keys_only and args.json:
        return _fail(args, "--keys-only cannot be combined with --json")
    if args.keys_only and args.count:
        return _fail(args, "--keys-only cannot be combined with --count")
    index = _index(args)
    _warn_unknown_filters(index, args)
    entries = index.list(**_filters(args), sort=args.sort)
    total = len(entries)
    if args.count:
        if args.json:
            _print_json({"count": total})
        else:
            _out(str(total))
        return 0
    sliced = entries[offset:]
    shown = sliced[: args.limit] if args.limit is not None else sliced
    if args.keys_only:
        for entry in shown:
            _out(entry["key"])
        return 0
    if args.json:
        _print_json({
            "total": total,
            "limit": args.limit,
            "offset": offset,
            "entries": shown and [
                {k: v for k, v in e.items() if k not in ("body", "synonyms")} for e in shown
            ],
        })
        return 0
    width = max((len(e["key"]) for e in shown), default=0)
    for entry in shown:
        name = entry["key"]
        _out(f"{name:<{width}}  [{entry['source']}]  {_short(entry['description'], 90)}")
    if offset > 0:
        if shown:
            _out(f"showing {offset + 1}-{offset + len(shown)} of {total} entries")
        else:
            _out(f"showing 0 of {total} entries (offset {offset})")
    elif args.limit is not None and len(shown) < total:
        _out(f"showing {len(shown)} of {total} entries")
    else:
        _out(f"{len(shown)} entries")
    return 0


def _print_metadata(meta: dict[str, Any]) -> None:
    rows: list[tuple[str, str]] = [
        ("key", str(meta["key"])),
        ("title", str(meta["title"])),
        ("description", str(meta["description"])),
        ("source", str(meta["source"])),
        ("kind", str(meta["kind"])),
        ("categories", ", ".join(meta["categories"]) or "-"),
        ("tags", ", ".join(meta["tags"]) or "-"),
    ]
    if meta.get("version"):
        rows.append(("version", str(meta["version"])))
    if meta.get("bytes") is not None:
        rows.append(("bytes", str(meta["bytes"])))
    if meta.get("modified"):
        rows.append(("modified", str(meta["modified"])))
    if meta.get("example_task"):
        rows.append(("example_task", str(meta["example_task"])))
    if meta.get("trust"):
        rows.append(("check", meta["trust"]["text"]))
    if meta.get("topics"):
        rows.append(("topics", ", ".join(meta["topics"])))
    variant = meta.get("variant")
    if isinstance(variant, dict):
        label = f"{variant.get('family', '')}/{variant.get('name', '')}"
        if variant.get("default"):
            label += " (default)"
        rows.append(("variant", label))
    if meta.get("shadowed_by"):
        rows.append(("shadowed_by", str(meta["shadowed_by"])))
    rows.append(("path", str(meta["path"])))
    width = max(len(label) for label, _ in rows) + 1
    for label, value in rows:
        _out(f"{label + ':':<{width}}  {value}")


def _run_open(args: argparse.Namespace) -> int:
    from poneglyph.frontmatter import extract_headings, extract_section, skill_parts, suggest_sections
    from poneglyph.trust import not_covered
    from poneglyph.index import Ambiguous, NotFound
    if args.metadata and args.raw:
        return _fail(args, "--metadata cannot be combined with --raw")
    if args.toc and args.metadata:
        return _fail(args, "--toc cannot be combined with --metadata")
    if args.toc and args.raw:
        return _fail(args, "--toc cannot be combined with --raw")
    sections = getattr(args, "sections", None)
    if args.toc and sections:
        return _fail(args, "--toc cannot be combined with --section")
    if sections and args.metadata:
        return _fail(args, "--section cannot be combined with --metadata")
    if sections and any(not s.strip() for s in sections):
        return _fail(args, "--section must not be empty")
    if args.file is not None and (args.metadata or args.toc or sections):
        return _fail(args, "--file cannot be combined with --metadata, --toc or --section")
    index = _index(args)
    try:
        if args.metadata:
            meta = index.metadata(args.id)
            if args.json:
                _print_json(meta)
            else:
                _print_metadata(meta)
            return 0
        if args.raw and not sections and not args.json and not is_terminal(sys.stdout):
            # --raw into a pipe or file: the file's bytes exactly, without a header or added newline.
            raw = (index.read_entry(args.id) if args.file is None else index.read_file(args.id, args.file))[-1]
            stream = getattr(sys.stdout, "buffer", None)
            if stream is None:
                sys.stdout.write(raw.decode("utf-8", errors="replace"))
            else:
                sys.stdout.flush()
                stream.write(raw)
                stream.flush()
            return 0
        if args.file is not None:
            entry, path, raw = index.read_file(args.id, args.file)
            content = raw.decode("utf-8", errors="replace")
            if args.json:
                _print_json({"key": entry["key"], "file": args.file, "path": str(path), "content": content})
                return 0
            if not args.raw:
                _out(f"[poneglyph] {entry['key']} · {args.file} · {path}")
                _out()
            _out(content.rstrip("\n"))
            return 0
        opened = index.open(args.id)
    except Ambiguous as error:
        if args.json:
            _print_json({"error": str(error), "ambiguous": True, "candidates": error.candidates})
        else:
            lines = str(error).splitlines()
            print(f"error: {escape_terminal(lines[0])}", file=sys.stderr)
            for line in lines[1:]:
                print(escape_terminal(line), file=sys.stderr)
        return 2
    except NotFound as error:
        suggested = index.suggest_keys(args.id, limit=3)
        if args.json:
            _print_json({"error": str(error), "suggested_keys": suggested})
        else:
            _error(str(error))
            if suggested and "did you mean:" not in str(error):
                print(f"did you mean: {escape_terminal(', '.join(suggested))}", file=sys.stderr)
        return 2
    if args.toc:
        headings = extract_headings(opened["content"])
        if args.json:
            payload = {k: v for k, v in opened.items() if k != "content"}
            payload["headings"] = headings
            _print_json(payload)
            return 0
        _out(f"[poneglyph] {opened['key']} · {len(headings)} headings")
        for heading in headings:
            indent = "  " * (heading["level"] - 1)
            _out(f"{indent}{'#' * heading['level']} {heading['title']}")
        return 0
    if sections:
        extracted: list[dict[str, Any]] = []
        for query in sections:
            sec = extract_section(opened["content"], query)
            if sec is None:
                headings = extract_headings(opened["content"])
                available = [h["title"] for h in headings]
                suggested = suggest_sections(query, available)
                message = f"section not found in {opened['key']}: {query}"
                if args.json:
                    _print_json({
                        "error": message,
                        "key": opened["key"],
                        "headings": available,
                        "available_sections": available,
                        "suggested_sections": suggested,
                    })
                else:
                    _error(message)
                    if suggested:
                        print(f"did you mean: {escape_terminal(', '.join(suggested))}", file=sys.stderr)
                    if available:
                        print(f"available sections: {escape_terminal(', '.join(available))}", file=sys.stderr)
                return 1
            extracted.append(sec)
        if len(extracted) == 1:
            section = extracted[0]
            if args.json:
                payload = {k: v for k, v in opened.items() if k != "content"}
                payload["section"] = {
                    "level": section["level"],
                    "title": section["title"],
                    "line": section["line"],
                }
                payload["content"] = section["content"]
                _print_json(payload)
                return 0
            if not args.raw:
                categories = ", ".join(opened["categories"])
                _out(f"[poneglyph] {opened['key']} · section: {section['title']} · {categories} · {opened['path']}")
                if opened["changed_since_index"]:
                    _out("[poneglyph] note: file changed since the last index build; run 'poneglyph update'")
                _out()
            _out(section["content"].rstrip("\n"))
            return 0
        combined = "\n\n".join(sec["content"].rstrip("\n") for sec in extracted)
        if args.json:
            payload = {k: v for k, v in opened.items() if k != "content"}
            payload["sections"] = [
                {
                    "level": sec["level"],
                    "title": sec["title"],
                    "line": sec["line"],
                    "content": sec["content"],
                }
                for sec in extracted
            ]
            payload["content"] = combined + "\n"
            _print_json(payload)
            return 0
        if not args.raw:
            categories = ", ".join(opened["categories"])
            titles = ", ".join(sec["title"] for sec in extracted)
            _out(f"[poneglyph] {opened['key']} · sections: {titles} · {categories} · {opened['path']}")
            if opened["changed_since_index"]:
                _out("[poneglyph] note: file changed since the last index build; run 'poneglyph update'")
            _out()
        _out(combined)
        return 0
    if args.json:
        _print_json(opened)
        return 0
    if not args.raw:
        categories = ", ".join(opened["categories"])
        text, left_out = opened["content"], ""
        if opened["kind"] == "skill":
            metadata, text = skill_parts(text)
            left_out = not_covered(metadata)
        _out(f"[poneglyph] {opened['key']} · {opened['kind']} · {categories} · {opened['path']}")
        if opened["trust"]:
            _out(f"[poneglyph] {opened['trust']['text']}" + (f"; not covered: {left_out}" if left_out else ""))
        files = index.files(opened["key"])
        if files:
            more = f" and {len(files) - 8} more" if len(files) > 8 else ""
            _out(f"[poneglyph] more files, for when the text points to them: {', '.join(files[:8])}{more} "
                 f"(add --file {files[0]})")
        if opened["changed_since_index"]:
            _out("[poneglyph] note: file changed since the last index build; run 'poneglyph update'")
        _out()
        _out(text.rstrip("\n"))
        return 0
    _out(opened["content"].rstrip("\n"))
    return 0


def _run_categories(args: argparse.Namespace) -> int:
    if args.min_entries is not None and args.min_entries < 1:
        return _fail(args, "--min-entries must be a positive integer")
    if args.limit is not None and args.limit < 1:
        return _fail(args, "--limit must be a positive integer")
    index = _index(args)
    if args.tags and args.topics:
        return _fail(args, "--tags cannot be combined with --topics")
    if not args.json:
        _warn_unknown_filters(index, argparse.Namespace(source=args.source_filter))
    if args.tags:
        tags = index.tag_counts(
            min_entries=args.min_entries,
            limit=args.limit,
            source=args.source_filter,
        )
        if args.json:
            _print_json(tags)
        else:
            for item in tags:
                _out(f"{item['entries']:4}  {item['tag']}")
        return 0
    if args.topics:
        topics = index.topic_counts(min_entries=args.min_entries, limit=args.limit, source=args.source_filter)
        if args.json:
            _print_json(topics)
            return 0
        width = max((len(t["topic"]) for t in topics), default=5)
        for item in topics:
            _out(f"{item['entries']:4}  {item['topic']:<{width}}  {_short(item['about'], 90)}")
        if topics:
            _out(f"Show one with: {_program()} list --category {topics[0]['topic']}")
        return 0
    categories = index.category_counts(
        min_entries=args.min_entries,
        limit=args.limit,
        source=args.source_filter,
    )
    if args.json:
        _print_json(categories)
        return 0
    width = max((len(c["category"]) for c in categories), default=8)
    _out(f"{'category':<{width}}  entries  sources")
    for item in categories:
        _out(f"{item['category']:<{width}}  {item['entries']:7}  {', '.join(item['sources'])}")
    entry_total = sum(1 for e in index.entries if args.source_filter is None or e["source"] == args.source_filter)
    _out(f"{len(categories)} categories, {entry_total} entries")
    return 0


def _run_tags(args: argparse.Namespace) -> int:
    if args.min_entries is not None and args.min_entries < 1:
        return _fail(args, "--min-entries must be a positive integer")
    if args.limit is not None and args.limit < 1:
        return _fail(args, "--limit must be a positive integer")
    index = _index(args)
    if not args.json:
        _warn_unknown_filters(index, args)
    items = index.tag_counts(
        min_entries=args.min_entries,
        limit=args.limit,
        source=args.source_filter,
        category=args.category,
    )
    if args.json:
        _print_json(items)
    else:
        for item in items:
            _out(f"{item['entries']:4}  {item['tag']}")
    return 0


def _git_pull() -> tuple[bool, str]:
    from poneglyph.sources import INSTALL_ROOT
    if not (INSTALL_ROOT / ".git").exists():
        return False, f"not a git checkout: {INSTALL_ROOT}"
    try:
        upstream = subprocess.run(["git", "-C", str(INSTALL_ROOT), "rev-parse", "--abbrev-ref", "@{upstream}"],
                                  capture_output=True, text=True, timeout=30)
    except FileNotFoundError:
        return False, "git executable not found on PATH"
    except subprocess.TimeoutExpired:
        return False, "git upstream check timed out"
    if upstream.returncode != 0:
        return False, "no upstream branch configured; pull skipped"
    try:
        result = subprocess.run(["git", "-C", str(INSTALL_ROOT), "pull", "--ff-only"],
                                capture_output=True, text=True, timeout=60)
    except FileNotFoundError:
        return False, "git executable not found on PATH"
    except subprocess.TimeoutExpired:
        return False, "git pull timed out"
    text = (result.stdout + result.stderr).strip()
    return result.returncode == 0, text or "git pull done"


def _run_update(args: argparse.Namespace) -> int:
    from poneglyph.github_actions import format_github_annotation
    from poneglyph.index import build_index, check_index, diff, index_path, read_stored
    from poneglyph.sources import expand_path, load_sources
    fmt_arg = getattr(args, "format", None)
    if not args.check and fmt_arg is not None:
        return _fail(args, "--format requires --check")
    if args.check:
        if args.pull:
            return _fail(args, "--check cannot be combined with --pull")
        if args.json and fmt_arg is not None and fmt_arg != "json":
            return _fail(args, f"--json cannot be combined with --format {fmt_arg}")
        fmt = fmt_arg or ("json" if args.json else "text")
        sources = load_sources(args.extra_sources)
        report = check_index(sources)
        if fmt == "json":
            _print_json(report)
            return 0 if report["up_to_date"] else 1
        counts = report["counts"]
        if fmt == "github":
            lines: list[str] = []
            if not report["up_to_date"]:
                if report["status"] in ("missing", "corrupt"):
                    msg = f"index: {report['status']} ({report['entries']} entries in sources; run 'poneglyph update')"
                else:
                    drift = f", metadata drift: {', '.join(report['metadata_drift'])}" if report["metadata_drift"] else ""
                    msg = (
                        f"index: stale (+{counts['added']} ~{counts['modified']} -{counts['removed']}"
                        f"{drift}; run 'poneglyph update')"
                    )
                lines.append(
                    format_github_annotation(
                        "error",
                        msg,
                        title="index-check",
                        file=str(report["index"]) if report.get("index") else None,
                    )
                )
            for problem in report["problems"]:
                lines.append(
                    format_github_annotation(
                        "warning",
                        f"{problem['source']}: {problem['error']}",
                        title="source-problem",
                    )
                )
            if lines:
                _out("\n".join(lines))
            return 0 if report["up_to_date"] else 1
        if report["up_to_date"]:
            _out(f"index: up to date ({report['entries']} entries, {report['index']})")
        elif report["status"] in ("missing", "corrupt"):
            _out(f"index: {report['status']} ({report['entries']} entries in sources, {report['index']})")
        else:
            _out(f"index: stale ({report['stored_entries']} stored -> {report['entries']} current, {report['index']})")
        _out(f"changes: +{counts['added']} ~{counts['modified']} -{counts['removed']}")
        if report["metadata_drift"]:
            _out(f"metadata drift: {', '.join(report['metadata_drift'])}")
        for label, sign in (("added", "+"), ("modified", "~"), ("removed", "-")):
            for key in report[label][:20]:
                _out(f"  {sign} {key}")
        for problem in report["problems"]:
            _out(f"note: {problem['source']}: {problem['error']}")
        return 0 if report["up_to_date"] else 1
    pull = None
    if args.pull:
        ok, message = _git_pull()
        pull = {"ok": ok, "message": message}
        if not ok and "skipped" not in message and "not a git" not in message:
            return _fail(args, f"git pull failed: {message}")
    old = read_stored()
    sources = load_sources(args.extra_sources)
    written = not any(s.origin == "adhoc" for s in sources)  # --source / PONEGLYPH_EXTRA_SOURCES
    new = build_index(sources, write=written)
    changes = diff(old, new)
    if args.json:
        _print_json({"index": str(index_path()), "written": written, "entries": len(new["entries"]), "sources": [
            dict({k: s[k] for k in ("name", "entries", "exists")}, path=str(expand_path(s["path"])))
            for s in new["sources"]],
            "problems": new["problems"], "changes": changes, "pull": pull})
        return 0
    if pull:
        _out(f"pull: {pull['message']}")
    for source in new["sources"]:
        state = f"{source['entries']:4} entries" if source["exists"] else "   missing"
        _out(f"{source['name']:<18} {state}  {expand_path(source['path'])}")
    _out(f"index: {len(new['entries'])} entries -> {index_path() if written else '(not written: ad-hoc sources)'}")
    _out(f"changes: +{len(changes['added'])} -{len(changes['removed'])} ~{len(changes['changed'])}")
    for label, sign in (("added", "+"), ("removed", "-"), ("changed", "~")):
        for key in changes[label][:20]:
            _out(f"  {sign} {key}")
    for problem in new["problems"]:
        _out(f"note: {problem['source']}: {problem['error']}")
    return 0


def _run_sources(args: argparse.Namespace) -> int:
    from poneglyph.sources import SourceError, add_local_source, check_sources, load_sources, remove_local_source
    use_json = args.json = bool(args.json or getattr(args, "check_json", False))  # before or after the subcommand
    try:
        if args.sources_command == "add":
            source = add_local_source(args.path, name=args.name, kind=args.kind,
                                      category=args.category, patterns=args.patterns)
            if use_json:
                _print_json({"added": source.to_dict()})
            else:
                _out(f"added source {source.name} -> {source.path}; run 'poneglyph update' to index it")
            return 0
        if args.sources_command == "remove":
            source = remove_local_source(args.name)
            if use_json:
                _print_json({"removed": source.to_dict()})
            else:
                _out(f"removed source {source.name}; run 'poneglyph update' to drop its entries")
            return 0
        if args.sources_command == "check":
            from poneglyph.github_actions import format_github_annotation
            fmt_arg = getattr(args, "check_format", None)
            if use_json and fmt_arg is not None and fmt_arg != "json":
                return _fail(args, f"--json cannot be combined with --format {fmt_arg}")
            fmt = fmt_arg or ("json" if use_json else "text")
            report = check_sources()
            if fmt == "json":
                _print_json(report)
            elif fmt == "github":
                lines = [
                    format_github_annotation(
                        "error",
                        f"{issue['source']}: {issue['message']}",
                        title=str(issue["code"]),
                        file=str(issue["path"]) if issue.get("path") else None,
                    )
                    for issue in report["issues"]
                ]
                if lines:
                    _out("\n".join(lines))
            elif report["ok"]:
                _out(f"ok: {report['sources_checked']} source(s) healthy, 0 issues")
            else:
                for issue in report["issues"]:
                    _out(f"[{issue['code']}] {issue['source']}: {issue['message']}")
                _out(f"{len(report['issues'])} issue(s) across {report['sources_checked']} source(s)")
            return 0 if report["ok"] else 1
        sources = load_sources()
    except SourceError as error:
        return _fail(args, error)
    if use_json:
        _print_json([dict(s.to_dict(), exists=s.root.is_dir()) for s in sources])
        return 0
    for s in sources:
        _out(f"{s.name:<18} {s.kind:<9} {s.category:<17} {s.origin:<7} "
             f"{'ok     ' if s.root.is_dir() else 'missing'} {s.root}  ({', '.join(s.patterns)})")
    return 0


# -- strict library / integrations ----------------------------------------

def _run_new(args: argparse.Namespace) -> int:
    from poneglyph.scaffold import ScaffoldError, create_skill
    try:
        path = create_skill(args.id, directory=args.dir, description=args.description, force=args.force)
    except ScaffoldError as error:
        _error(str(error))
        return 2
    _out(str(path))
    return 0


def _run_validate(roots: Any) -> int:
    from poneglyph.library import SkillError, validate_skill_roots
    try:
        report = validate_skill_roots(roots)
    except SkillError as error:
        _error(str(error))
        return 2
    if not report["valid"]:
        for problem in report["errors"]:
            where = f"{problem['skill']}: " if "skill" in problem else ""
            _error(f"{where}{problem['error']}")
        count = len(report["errors"])
        _error(f"{count} problem{'s' if count != 1 else ''} found; "
               f"{report['skills']} valid skill{'s' if report['skills'] != 1 else ''}")
        return 2
    _print_json(report)
    return 0


def _run_lock(args: argparse.Namespace) -> int:
    from poneglyph import lockfile
    from poneglyph.sources import SourceError
    path = args.out.expanduser() if args.out else lockfile.default_path()
    try:
        current = lockfile.build_lock()
        if not args.check:
            lockfile.write_lock(path, current)
            if args.json:
                _print_json({"lockfile": str(path), "entries": len(current["entries"]), **current})
            else:
                _out(f"wrote {escape_terminal(str(path))}: {len(current['entries'])} entries "
                     f"from {len(current['sources'])} sources")
            return 0
        report = lockfile.compare(lockfile.load_lock(path), current)
    except (lockfile.LockError, SourceError, OSError) as error:
        return _fail(args, error)
    if args.json:
        _print_json({"lockfile": str(path), **report})
    else:
        _out(lockfile.render_check_text(report, path, len(current["entries"]), escape_terminal))
    return 0 if report["in_sync"] else 1


def _run_doctor(args: argparse.Namespace) -> int:
    from poneglyph import doctor
    fmt_arg = getattr(args, "format", None)
    if args.json and fmt_arg is not None and fmt_arg != "json":
        return _fail(args, f"--json cannot be combined with --format {fmt_arg}")
    fmt = fmt_arg or ("json" if args.json else "text")
    try:
        report = doctor.run_doctor(checks=args.checks)
    except doctor.DoctorError as error:
        return _fail(args, error)
    if fmt == "json":
        _print_json(report)
    elif fmt == "github":
        rendered = doctor.render_github_annotations(report)
        if rendered:
            _out(rendered)
    else:
        _out(doctor.render_text(report, escape_terminal))
    return doctor.exit_code(report, strict=bool(getattr(args, "strict", False)))


def _run_lint(args: argparse.Namespace) -> int:
    from poneglyph import lint
    from poneglyph.sources import SourceError
    fmt_arg = getattr(args, "format", None)
    if args.json and fmt_arg is not None and fmt_arg != "json":
        return _fail(args, f"--json cannot be combined with --format {fmt_arg}")
    fmt = fmt_arg or ("json" if args.json else "text")
    if args.list_rules:
        if fmt in ("sarif", "github"):
            return _fail(args, f"--list-rules cannot be combined with --format {fmt}")
        try:
            if fmt == "json":
                _print_json({"rules": lint.list_rules(include_rules=args.rules, ignore_rules=args.ignore_rules, categories=args.categories)})
            else:
                _out(lint.render_rules_text(include_rules=args.rules, ignore_rules=args.ignore_rules, categories=args.categories))
        except lint.LintError as error:
            return _fail(args, error)
        return 0
    if args.summary_only and fmt == "github":
        return _fail(args, "--summary-only cannot be combined with --format github")
    if args.min_score is not None and not 0 <= args.min_score <= 100:
        return _fail(args, "--min-score must be from 0 to 100")
    try:
        results = lint.lint_paths(args.paths, include_rules=args.rules, ignore_rules=args.ignore_rules,
                                  categories=args.categories, discovery=bool(args.discovery))
    except (lint.LintError, SourceError, OSError) as error:
        return _fail(args, error)
    summary = lint.summarize(results, min_score=args.min_score)
    if fmt == "sarif":
        _print_json(lint.render_sarif(results))
    elif fmt == "github":
        rendered = lint.render_github_annotations(results)
        if rendered:
            _out(rendered)
    elif fmt == "json":
        payload = {"summary": summary} if args.summary_only else {"skills": results, "summary": summary}
        _print_json(payload)
    else:
        _out(lint.render_text(results, escape_terminal, summary_only=args.summary_only, min_score=args.min_score))
    return lint.exit_code(results, args.strict, min_score=args.min_score)


def _run_skills(args: argparse.Namespace) -> int:
    from poneglyph import library
    if args.skill_command == "validate":
        return _run_validate(args.root)
    if args.skill_command == "index":
        from poneglyph.skill_index import build_skill_index
        try:
            payload = build_skill_index(library.SkillService(lambda: library.load_skill_catalog(args.root)))
        except library.SkillError as error:
            _error(str(error))
            return 2
        _print_json(payload)
        return 0
    if args.skill_command == "open":
        values = {"id": args.id, "fingerprint": args.fingerprint, "resource": args.resource}
    elif args.skill_command == "find":
        values = {"query": args.query, "limit": args.limit}
    else:
        values = {"tags": args.tags, "limit": args.limit, "offset": args.offset}
        if args.skill_command == "search":
            values["query"] = args.query
            values["context"] = _context(args) or None
    arguments = {k: v for k, v in values.items() if v is not None}
    try:
        payload = library.call(args.skill_command, arguments, lambda: library.load_skill_catalog(args.root))
        if args.skill_command == "open" and args.format == "markdown":
            if payload["encoding"] != "utf-8":
                raise library.SkillError("binary resources require --format json")
            _out(payload["content"])
            return 0
    except library.SkillError as error:
        _error(str(error))
        return 2
    _print_json(payload)
    return 0


def _stdout_closed(error: OSError) -> bool:
    """True if error comes from writing to a stdout whose reader went away.

    POSIX reports that as EPIPE (BrokenPipeError), Windows as EINVAL; an EINVAL from
    anything else leaves stdout writable, which the probe below tells apart."""
    import errno
    if isinstance(error, BrokenPipeError):
        return True
    if error.errno not in (errno.EPIPE, errno.EINVAL):
        return False
    try:
        sys.stdout.flush()
    except OSError:
        return True
    return False


def _run_uninstall() -> int:
    """Run the uninstaller kept in the program folder of an install made by tools/install.py."""
    # absolute(), not resolve(): keep the path as installed, even if HOME is reached
    # through a symbolic link (macOS /var -> /private/var), so it matches the manifest.
    package = Path(__file__).absolute().parent
    # <program>/versions/<version>/poneglyph
    root = package.parent.parent.parent
    if sys.platform == "win32":
        # Use the long name, as the installer records it in the manifest.
        from poneglyph.installer import long_path
        root = long_path(root)
    if not (root / ".poneglyph-install").is_file():
        print("This poneglyph was not installed by tools/install.py, so there is nothing for 'uninstall' to remove.",
              file=sys.stderr)
        print("If it was installed with pipx, uv or pip, remove it with that tool "
              "(pipx uninstall poneglyph, uv tool uninstall poneglyph, or pip uninstall poneglyph).",
              file=sys.stderr)
        return 1
    from poneglyph import installer as installer_module
    namespace = vars(installer_module)
    args = namespace["build_parser"]().parse_args(["--uninstall"])
    try:
        return namespace["do_uninstall"](args, root=root)
    except namespace["InstallError"] as error:
        print(f"poneglyph uninstall: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        if _stdout_closed(error):
            raise  # handled in main()
        print(f"poneglyph uninstall: {installer_module.file_problem(error)}", file=sys.stderr)
        return 1


def main(argv: Sequence[str] | None = None) -> int:
    try:
        code = _main(argv)
        sys.stdout.flush()
        return code
    except OSError as error:
        if not _stdout_closed(error):
            raise
        # The reader closed the pipe early (for example "| head"): stop quietly.
        try:
            import os
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, sys.stdout.fileno())
        except (OSError, ValueError, AttributeError):
            pass
        return 1


def _main(argv: Sequence[str] | None = None) -> int:
    _utf8_stdout()
    try:
        return _run(argv)
    except _UsageError as error:
        _report_usage_error(error, sys.argv[1:] if argv is None else list(argv))


def _run(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    command = args.command
    index_commands = {"find": _run_find, "search": _run_search, "list": _run_list, "open": _run_open,
             "categories": _run_categories, "tags": _run_tags, "update": _run_update, "sources": _run_sources}
    if command in index_commands:
        from poneglyph.index import IndexError_
        from poneglyph.sources import SourceError
        try:
            return index_commands[command](args)
        except (SourceError, IndexError_, OSError) as error:  # bad configuration, unreadable files
            if isinstance(error, OSError) and _stdout_closed(error):
                raise  # handled in main()
            return _fail(args, error)
    if command == "serve":
        from poneglyph.web import serve
        try:
            return serve(args.host, args.port)
        except (ValueError, OSError) as error:
            _error(str(error))
            return 2
    if command == "new":
        return _run_new(args)
    if command == "validate":
        return _run_validate(args.root)
    if command == "lint":
        return _run_lint(args)
    if command == "lock":
        return _run_lock(args)
    if command == "doctor":
        return _run_doctor(args)
    if command == "skills":
        return _run_skills(args)
    if command == "mcp":
        from poneglyph.mcp.__main__ import main as mcp_main
        return mcp_main([])
    if command == "tools":
        from poneglyph.tool_export import export_tools
        _print_json(export_tools(args.format))
        return 0
    if command == "uninstall":
        return _run_uninstall()
    if command == "setup" and args.status:
        if args.dry_run or args.print_config is not None:
            parser.error("--status cannot be combined with --dry-run or --print-config")
        from poneglyph.setup.config import run_setup_status
        return run_setup_status(args.client or ["auto"], as_json=args.json)
    if command == "setup" and args.json:
        parser.error("--json is only supported with --status")
    if command == "setup" and args.print_config is not None:
        if args.client or args.dry_run:
            parser.error("--print-config cannot be combined with --client or --dry-run")
        from poneglyph.setup.print_config import print_config_payload
        _print_json(print_config_payload(args.print_config))
        return 0
    from poneglyph.setup.config import run_setup
    return run_setup(args.client or ["auto"], dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
