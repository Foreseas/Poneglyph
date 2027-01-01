"""A small read-only web UI for the skill index, bound to loopback only.

    poneglyph serve [--port 8765]

Pages: / (search box, categories, sources, kinds, top tags, results for ?q=, ?category=,
?source=, ?kind=, ?tag=, ?sort=, ?limit=, ?offset=, ?explain=1), /skill/<key>[?section=<heading>...] (full or section text), /categories (read-only category explorer), /tags (read-only tag explorer), /doctor (read-only health status).
JSON: /api/health, /api/list, /api/search?q=..., /api/explain?q=..., /api/entry/<key>[?metadata=1|toc=1|section=<heading>],
/api/categories, /api/tags, /api/sources, /api/stats, /api/doctor. Standard library only
(http.server); every value is HTML escaped; nothing on disk is written by a
request.
"""

from __future__ import annotations

import base64
import errno
import hashlib
import html
import ipaddress
import json
import os
import re
import shlex
import socket
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable
from urllib.parse import parse_qs, quote, unquote, urlencode, urlsplit

from poneglyph import __version__
from poneglyph.doctor import CHECK_NAMES, exit_code as doctor_exit_code, run_doctor
from poneglyph.frontmatter import body_start, extract_headings, extract_section, skill_parts, suggest_sections
from poneglyph.index import (
    INDEX_SCHEMA,
    NO_MATCH_HINT,
    NO_MATCH_MESSAGE,
    Ambiguous,
    Index,
    IndexError_,
    NotFound,
    lexicon,
    load_index,
    read_stored,
)
from poneglyph.sources import load_sources, signature
from poneglyph.search import QueryError
from poneglyph.trust import LEVELS, not_covered

__all__ = ["make_server", "serve", "LOOPBACK_HOSTS"]


def _load_index() -> Index:
    """Index for one request: read the stored file, or build it in memory, and never write it."""
    return load_index(write=False)


def _index_freshness(index: Index) -> dict[str, bool]:
    """Compute read-only index freshness metadata without mutating disk state."""
    sources = load_sources()
    current_sig = signature(sources)
    current_lex = lexicon().fingerprint
    stored = read_stored()
    stored_fresh = (
        stored is not None
        and stored.get("schema") == INDEX_SCHEMA
        and stored.get("signature") == current_sig
        and stored.get("lexicon") == current_lex
    )
    served_fresh = (
        index.data.get("schema") == INDEX_SCHEMA
        and index.data.get("signature") == current_sig
        and index.data.get("lexicon") == current_lex
    )
    index_fresh = stored_fresh and served_fresh
    return {"index_fresh": index_fresh, "stale": not index_fresh}


LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")

_STYLE = """
body{font:15px/1.5 system-ui,sans-serif;margin:0;background:#f6f5f1;color:#222}
header{display:flex;align-items:center;gap:12px;background:#1d3557;color:#fff;padding:12px 20px}header a{color:#fff;text-decoration:none;font-weight:600}header .hdr-nav{margin-left:auto;display:flex;gap:14px;font-size:13px}header .hdr-nav a{font-weight:500;opacity:.92}header .hdr-nav a:hover{opacity:1;text-decoration:underline}
main{display:flex;gap:24px;padding:20px;max-width:1200px;margin:auto}
main>nav{order:-1;min-width:220px}nav a{display:block;color:#1d3557;text-decoration:none;padding:2px 6px;border-radius:4px}
nav a.active{background:#e7ecf3;font-weight:600}
nav .n{color:#888;font-size:12px}section{flex:1;min-width:0;overflow-wrap:anywhere}
form input[type=text]{width:70%;padding:8px;font-size:16px}form button{padding:8px 14px}
.filters{margin:8px 0 4px;display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.filter-chip{display:inline-block;background:#dce6f2;color:#1d3557;border-radius:12px;padding:2px 10px;font-size:12px;text-decoration:none}
.filter-clear{font-size:12px;color:#555;margin-left:4px}
.hit{background:#fff;border:1px solid #ddd;border-radius:6px;padding:10px 14px;margin:10px 0}
.hit a{font-weight:600;color:#1d3557}.meta{color:#777;font-size:12px}.snip{color:#444;font-size:13px}
.badge{display:inline-block;border-radius:10px;padding:0 7px;font-size:11px;font-weight:600;margin-left:4px}
.badge-weak{background:#fff3cd;color:#856404;border:1px solid #f0d78c}
.back{margin:0 0 10px;font-size:13px}.back a{color:#1d3557;text-decoration:none}
pre{white-space:pre-wrap;word-wrap:break-word;background:#fff;border:1px solid #ddd;padding:16px;border-radius:6px}
.chip{display:inline-block;background:#e7ecf3;color:#1d3557;border-radius:10px;padding:0 8px;margin-right:4px;font-size:12px;text-decoration:none}
.chip-tag{background:#f0ece2;color:#4a3f2d}
a:focus-visible,button:focus-visible,input:focus-visible{outline:2px solid #1d3557;outline-offset:2px}
.copy-bar{display:flex;align-items:center;gap:8px;margin:10px 0;background:#eef2f7;border:1px solid #d5dee9;border-radius:6px;padding:6px 10px;font-size:13px}
.copy-bar code{flex:1;overflow-x:auto;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.copy-btn{padding:4px 10px;font-size:12px;border:1px solid #1d3557;border-radius:4px;background:#fff;color:#1d3557;cursor:pointer}
mark{background:#fff0a6;color:inherit;padding:0 2px;border-radius:2px}
.explain-toggle{margin-left:8px;font-size:13px;color:#1d3557;white-space:nowrap}
.explain{background:#f0f4f8;border:1px solid #cdd8e4;border-radius:6px;padding:12px 14px;margin:12px 0;font-size:13px}
.explain h4{margin:0 0 6px;font-size:14px;color:#1d3557}
.explain ul{margin:4px 0 10px;padding-left:18px}
.explain code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px}
.badge-pass{background:#d4edda;color:#155724;border:1px solid #b1dfbb}
.badge-reject{background:#f8d7da;color:#721c24;border:1px solid #f5c6cb}
.badge-ok{background:#d4edda;color:#155724;border:1px solid #b1dfbb}
.badge-info{background:#e7ecf3;color:#1d3557;border:1px solid #cdd8e4}
.badge-warn{background:#fff3cd;color:#856404;border:1px solid #f0d78c}
.badge-fail{background:#f8d7da;color:#721c24;border:1px solid #f5c6cb}
.badge-muted{background:#eee;color:#555;border:1px solid #ddd}
.doc-card{background:#fff;border:1px solid #ddd;border-radius:6px;padding:12px 14px;margin:10px 0}
.doc-head{display:flex;align-items:center;gap:8px;margin-bottom:4px}
.doc-details{margin:6px 0 0;padding-left:18px;font-size:13px;color:#444}
.doc-details code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px}
.sort-bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:6px 0 10px;font-size:13px;color:#555}
.sort-link{display:inline-block;padding:2px 8px;border-radius:10px;border:1px solid #cdd8e4;background:#fff;color:#1d3557;text-decoration:none}
.sort-link.active{background:#1d3557;color:#fff;border-color:#1d3557;font-weight:600}
.meta-summary{display:grid;grid-template-columns:max-content 1fr;gap:4px 14px;background:#fff;border:1px solid #ddd;border-radius:6px;padding:10px 14px;margin:10px 0;font-size:13px}
.meta-summary dt{font-weight:600;color:#1d3557}
.meta-summary dd{margin:0;color:#333;word-break:break-word}
.pager{display:flex;gap:10px;align-items:center;margin:14px 0;font-size:13px}
.pager-link{display:inline-block;padding:4px 10px;border-radius:4px;border:1px solid #cdd8e4;background:#fff;color:#1d3557;text-decoration:none;font-weight:600}
.pager-info{color:#555}
.toc{display:flex;flex-wrap:wrap;gap:6px;align-items:center;background:#eef2f7;border:1px solid #d5dee9;border-radius:6px;padding:8px 10px;margin:10px 0;font-size:13px}
.toc-label{font-weight:600;color:#1d3557;margin-right:4px}
.toc-link{display:inline-block;padding:2px 8px;border-radius:10px;background:#fff;border:1px solid #cdd8e4;color:#1d3557;text-decoration:none}
.toc-link:hover{background:#e7ecf3}
.toc-target:target{background:#fff0a6;border-radius:2px}
.toc-link.active{background:#1d3557;color:#fff;border-color:#1d3557;font-weight:600}
.toc-item{display:inline-flex;align-items:center;gap:2px}
.toc-focus{display:inline-block;padding:2px 5px;border-radius:10px;background:#fff;border:1px solid #cdd8e4;color:#4a607a;text-decoration:none;font-size:11px;line-height:1.2}
.toc-focus:hover{background:#1d3557;color:#fff;border-color:#1d3557}
.section-banner{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;background:#fff8e1;border:1px solid #f0d78c;border-radius:6px;padding:8px 12px;margin:10px 0;font-size:13px}
.section-banner a{color:#1d3557;font-weight:600}
.tag-filter{display:flex;flex-wrap:wrap;gap:8px;align-items:center;background:#fff;border:1px solid #ddd;border-radius:6px;padding:10px 12px;margin:10px 0;font-size:13px}
.tag-filter label{display:inline-flex;align-items:center;gap:4px;color:#444}
.tag-filter select,.tag-filter input[type=number]{padding:4px 6px;border:1px solid #cdd8e4;border-radius:4px;font-size:13px;background:#fff}
.tag-filter input[type=number]{width:72px}
.tag-filter button{padding:5px 12px;background:#1d3557;color:#fff;border:0;border-radius:4px;cursor:pointer;font-size:13px}
.tag-cloud{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
.tag-pill{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border-radius:14px;border:1px solid #cdd8e4;background:#fff;color:#1d3557;text-decoration:none;font-size:13px}
.tag-pill:hover{background:#e7ecf3}
.tag-pill .n{color:#666;font-size:12px}
@media (max-width:760px){
header{flex-wrap:wrap}header .hdr-nav{margin-left:0;flex-basis:100%}
main{flex-direction:column;padding:12px}main>nav{order:0}main>section{width:100%}
pre{padding:10px}.meta-summary{grid-template-columns:1fr}.meta-summary dd{margin-bottom:6px}
.copy-bar{flex-wrap:wrap}.copy-bar code{flex-basis:100%}
}
@media (prefers-color-scheme:dark){
:root{color-scheme:dark}
body{background:#15181d;color:#dfe3e8}header{background:#16283f}
nav a,.hit a,.back a,.explain-toggle,.explain h4,.meta-summary dt,.toc-label{color:#9cc3ee}section a{color:#9cc3ee}
nav a.active,.chip,.filter-chip,.badge-info{background:#25364a;color:#bcd6f2;border-color:#3a506a}
.chip-tag{background:#37322a;color:#ddd0b6}
.hit,pre,.doc-card,.meta-summary,.tag-filter{background:#1d2127;border-color:#363d47}
.meta,nav .n,.tag-pill .n,.filter-clear,.sort-bar,.pager-info{color:#a0a8b3}
.snip,.doc-details,.meta-summary dd,.tag-filter label{color:#c6ccd4}
.copy-bar,.toc,.explain{background:#20272f;border-color:#38434f}
.copy-btn,.sort-link,.pager-link,.toc-link,.toc-focus,.tag-pill,.tag-filter select,.tag-filter input[type=number]{background:#1d2127;color:#bcd6f2;border-color:#4a5868}
.toc-link:hover,.toc-focus:hover,.tag-pill:hover{background:#2c3e54;color:#fff}
.sort-link.active,.toc-link.active,.tag-filter button{background:#3b6ea5;color:#fff;border-color:#3b6ea5}
.section-banner{background:#332d1a;border-color:#6b5a24}
mark,.toc-target:target{background:#6b5900;color:#fff}
a:focus-visible,button:focus-visible,input:focus-visible{outline-color:#9cc3ee}
}
"""


def _e(value: Any) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _url(**params: str | None) -> str:
    clean = [(k, v) for k, v in params.items() if v]
    return "/?" + urlencode(clean) if clean else "/"


_SCRIPT = (
    "document.addEventListener('keydown',function(e){"
    "var inp=document.getElementById('q');"
    "var t=document.activeElement;var tag=t&&t.tagName;"
    "var inInput=tag==='INPUT'||tag==='TEXTAREA'||tag==='SELECT';"
    "if(e.key==='/'&&inp&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!inInput){"
    "e.preventDefault();inp.focus();inp.select();}"
    "else if(e.key==='Escape'&&inp&&t===inp){"
    "if(inp.value){inp.value='';}else{inp.blur();}}"
    "else if((e.key==='j'||e.key==='k')&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!inInput){"
    "var links=Array.prototype.slice.call(document.querySelectorAll('.hit>a'));"
    "if(!links.length)return;"
    "var idx=links.indexOf(t);"
    "var next=e.key==='j'?(idx<links.length-1?idx+1:0):(idx>0?idx-1:links.length-1);"
    "e.preventDefault();links[next].focus();links[next].scrollIntoView({block:'nearest'});}"
    "});"
    "document.addEventListener('click',function(e){"
    "var btn=e.target&&e.target.closest&&e.target.closest('[data-copy]');"
    "if(!btn||!navigator.clipboard)return;"
    "navigator.clipboard.writeText(btn.getAttribute('data-copy')).then(function(){"
    "var prev=btn.textContent;btn.textContent='Copied';setTimeout(function(){btn.textContent=prev;},1200);"
    "});"
    "});"
)
_SCRIPT_HASH = base64.b64encode(hashlib.sha256(_SCRIPT.encode("utf-8")).digest()).decode("ascii")
_CSP = f"default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{_SCRIPT_HASH}'"


def _page(title: str, body: str, nav: str = "") -> bytes:
    return (
        "<!doctype html><html lang=en><head><meta charset=utf-8>"
        f"<meta name=viewport content='width=device-width,initial-scale=1'><title>{_e(title)}</title>"
        f"<style>{_STYLE}</style></head><body><header><a href='/'>Poneglyph</a> "
        f"<span class=meta style='color:#cfd8e3'>skill browser {_e(__version__)}</span>"
        f"<span class=hdr-nav><a href='/'>Browse</a><a href='/categories'>Categories</a><a href='/tags'>Tags</a><a href='/doctor'>Doctor</a></span></header>"
        f"<main><section>{body}</section><nav aria-label='Browse filters'>{nav}</nav></main><script>{_SCRIPT}</script></body></html>"
    ).encode("utf-8", errors="backslashreplace")


def _entry_link(entry: dict) -> str:
    return f"/skill/{quote(entry['key'], safe='/')}"


def _highlight(text: Any, terms: list[str] | None) -> str:
    raw = str(text if text is not None else "")
    if not raw or not terms:
        return _e(raw)
    clean = sorted({t for t in terms if len(t) >= 2}, key=len, reverse=True)
    if not clean:
        return _e(raw)
    pattern = re.compile("(" + "|".join(re.escape(t) for t in clean) + ")", re.IGNORECASE)
    parts = pattern.split(raw)
    return "".join(f"<mark>{_e(part)}</mark>" if idx % 2 == 1 else _e(part) for idx, part in enumerate(parts))


_CHECK_BADGES = {"sources": "ok", "sources-partly": "info", "helped": "ok", "no-gain": "info"}


def _check_html(trust: dict[str, str] | None) -> str:
    """The badge that says how a skill was checked (poneglyph.trust), if it was; the details are its tooltip."""
    if not trust:
        return ""
    return (f"<span class='badge badge-{_CHECK_BADGES[trust['level']]}' title='{_e(trust['text'])}'>"
            f"{_e(LEVELS[trust['level']])}</span>")


def _hit_html(entry: dict, highlight_terms: list[str] | None = None) -> str:
    chips = "".join(
        f"<a class=chip href='{_e(_url(category=c))}'>{_e(c)}</a>" for c in [*entry["categories"], *entry.get("topics", ())]
    ) + "".join(
        f"<a class='chip chip-tag' href='{_e(_url(tag=t))}'>{_e(t)}</a>" for t in (entry.get("tags") or ())
    )
    score = f" · score {entry['score']}" if "score" in entry else ""
    weak = "<span class='badge badge-weak'>weak match</span>" if entry.get("low_confidence") else ""
    terms = highlight_terms or entry.get("matched_terms") or None
    snippet = f"<div class=snip>{_highlight(entry['snippet'], terms)}</div>" if entry.get("snippet") else ""
    return (f"<div class=hit><a href='{_e(_entry_link(entry))}'>{_highlight(entry['id'], terms)}</a> "
            f"<span class=meta>{_e(entry['source'])} · {_e(entry['kind'])}{score}</span>{_check_html(entry.get('trust'))}{weak}<br>"
            f"{chips}<div>{_highlight(entry['description'], terms)}</div>{snippet}</div>")


def _explain_html(explanation: dict[str, Any]) -> str:
    summary = (f"docs={explanation['total_docs']}, considered={explanation['candidates_considered']}, "
               f"scale={explanation['score_scale']}")
    term_items = []
    for item in explanation["terms"]:
        flags = ["topic" if item["is_topic"] else "generic"]
        if item["is_foreign"]:
            flags.append("foreign")
        if item["weight"] < 1.0:
            flags.append(f"compound:{item['weight']}")
        alts = [f"{a['kind']}:{a['token']}" for a in item["alternatives"] if a["kind"] != "query"]
        alt_text = f" → {_e(', '.join(alts[:6]))}" if alts else ""
        term_items.append(
            f"<li><code>{_e(item['term'])}</code> "
            f"<span class=meta>(stem={_e(item['stem'])}, {_e(', '.join(flags))})</span>{alt_text}</li>"
        )
    cand_items = []
    for cand in explanation["top_candidates"]:
        gate_cls = "badge-pass" if cand["confident"] else "badge-reject"
        gate_label = "pass" if cand["confident"] else "reject"
        weak = "<span class='badge badge-weak'>weak</span>" if cand["weak"] else ""
        field_parts = []
        for tm in cand.get("term_matches") or ():
            fields = ",".join(tm.get("fields") or ())
            via = f" via {tm['via']}" if tm.get("via") and tm["via"] != tm.get("term") else ""
            field_parts.append(f"{tm['term']}{via} [{fields}]")
        fields_html = (f"<div class=meta>matches: {_e('; '.join(field_parts))}</div>" if field_parts else "")
        cand_items.append(
            f"<li><a href='/skill/{_e(quote(cand['key'], safe='/'))}'>{_e(cand['key'])}</a> "
            f"<span class=meta>score={_e(cand['score'])} (scaled={_e(cand['scaled_score'])}) · "
            f"fields={_e(cand['distinct_field_count'])} (evidence={_e(cand['field_evidence'])}) · "
            f"topics={_e(cand['specific_hits'])}/{_e(cand['specific_terms'])}</span> "
            f"<span class='badge {gate_cls}'>{gate_label}: {_e(cand['confidence_reason'])}</span>{weak}"
            f"{fields_html}</li>"
        )
    cands_block = f"<ul>{''.join(cand_items)}</ul>" if cand_items else "<p class=meta>No candidates matched any query term.</p>"
    return (
        f"<div class=explain aria-label='Search explanation'>"
        f"<h4>Search explanation <span class=meta>({_e(summary)})</span></h4>"
        f"<div><b>Terms</b><ul>{''.join(term_items)}</ul></div>"
        f"<div><b>Top candidates</b>{cands_block}</div>"
        f"</div>"
    )


def _pager(offset: int, limit: int, shown: int, total: int, href: Callable[[int], str]) -> str:
    """Links to the previous and next page, or "" when everything is on this one."""
    has_prev, has_next = offset > 0, offset + limit < total
    if not has_prev and not has_next:
        return ""
    parts: list[str] = []
    if has_prev:
        parts.append(f"<a class=pager-link rel=prev href='{_e(href(max(0, offset - limit)))}'>← Previous</a>")
    here = f"Showing {offset + 1}–{offset + shown} of {total}" if shown else f"0 of {total}"
    parts.append(f"<span class=pager-info>{here}</span>")
    if has_next:
        parts.append(f"<a class=pager-link rel=next href='{_e(href(offset + limit))}'>Next →</a>")
    return "<nav class=pager aria-label='Pagination'>" + "".join(parts) + "</nav>"


def _kinds(index: Index) -> list[dict[str, Any]]:
    counts: dict[str, int] = {}
    for entry in index.entries:
        kind = entry.get("kind") or ""
        if kind:
            counts[kind] = counts.get(kind, 0) + 1
    return [{"kind": k, "entries": n} for k, n in sorted(counts.items(), key=lambda i: (-i[1], i[0]))]


_SORT_OPTIONS: tuple[str, ...] = ("key", "title", "source", "kind")


BROWSE_PAGE_SIZE = 100  # default page size of the browse list on / (an explicit ?limit= overrides it)
SEARCH_PAGE_SIZE = 50  # the same for search results


def _parse_limit(raw: str | None, default: int = 20) -> int:
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except ValueError as error:
        raise ValueError(f"invalid limit {raw!r}: must be an integer") from error
    return max(1, min(100, value))


def _parse_nonneg_int(raw: str | None, *, name: str) -> int:
    if raw is None or raw == "":
        return 0
    try:
        value = int(raw)
    except ValueError as error:
        raise ValueError(f"invalid {name} {raw!r}: must be a non-negative integer") from error
    if value < 0:
        raise ValueError(f"invalid {name} {raw!r}: must be a non-negative integer")
    return value


def _parse_bool_flag(raw: str | None, *, name: str) -> bool:
    if raw is None or raw == "":
        return False
    norm = raw.strip().lower()
    if norm in ("1", "true", "on", "yes"):
        return True
    if norm in ("0", "false", "off", "no"):
        return False
    raise ValueError(f"invalid {name} {raw!r}: must be a boolean flag")


def _parse_doctor_query(raw_query: str, params: dict[str, str]) -> tuple[list[str] | None, bool]:
    raw_qs = parse_qs(raw_query, keep_blank_values=True)
    checks: list[str] | None = None
    if "check" in raw_qs:
        checks = []
        for raw_check in raw_qs["check"]:
            cleaned = raw_check.strip()
            if not cleaned:
                raise ValueError("check must not be empty")
            if "," in cleaned:
                raise ValueError(
                    f"invalid check {raw_check!r}: repeat ?check=<name> instead of comma-separated values"
                )
            checks.append(cleaned)
    strict = _parse_bool_flag(params.get("strict"), name="strict")
    return checks, strict


def _doctor_url(base: str, checks: list[str] | None, strict: bool) -> str:
    pairs: list[tuple[str, str]] = []
    if checks:
        for name in checks:
            pairs.append(("check", name))
    if strict:
        pairs.append(("strict", "1"))
    return f"{base}?{urlencode(pairs)}" if pairs else base


def _doctor_badge(status: str) -> str:
    mapping = {
        "ok": ("ok", "badge-ok"),
        "info": ("info", "badge-info"),
        "warn": ("warn", "badge-warn"),
        "error": ("fail", "badge-fail"),
    }
    label, cls = mapping.get(status, (status, "badge-info"))
    return f"<span class='badge {cls}'>{_e(label)}</span>"


def _render_doctor_details(check: dict[str, Any]) -> str:
    name = check.get("name", "")
    details = check.get("details") or {}
    items: list[str] = []
    if name == "index":
        if "added" in details or "modified" in details or "removed" in details:
            added = int(details.get("added", 0))
            modified = int(details.get("modified", 0))
            removed = int(details.get("removed", 0))
            fresh_label = "fresh" if details.get("fresh") else "stale"
            items.append(f"Index drift: <code>+{added} ~{modified} -{removed}</code> ({_e(fresh_label)})")
        if details.get("metadata_drift"):
            drift_fields = ", ".join(str(x) for x in details["metadata_drift"])
            items.append(f"Metadata drift: <code>{_e(drift_fields)}</code>")
        if "entries" in details:
            items.append(f"Entries: {_e(details['entries'])} (schema {_e(details.get('schema'))})")
        if details.get("path"):
            items.append(f"Path: <code>{_e(details['path'])}</code>")
    elif name == "integrity":
        broken = details.get("broken_symlinks") or []
        unreadable = details.get("unreadable_skills") or []
        dups = details.get("duplicate_keys") or []
        items.append(
            f"Broken symlinks: {len(broken)} · Unreadable SKILL.md: {len(unreadable)} · Duplicate keys: {len(dups)}"
        )
        for entry in broken[:10]:
            items.append(f"Broken symlink: <code>{_e(entry)}</code>")
        for entry in unreadable[:10]:
            items.append(f"Unreadable: <code>{_e(entry)}</code>")
        for entry in dups[:10]:
            items.append(f"Duplicate key: <code>{_e(entry)}</code>")
    elif name == "sources":
        for src in details.get("sources") or []:
            state = "ok" if src.get("exists") else "missing"
            items.append(
                f"<strong>{_e(src.get('name'))}</strong> ({_e(src.get('kind'))}, {_e(src.get('origin'))}) "
                f"— <code>{_e(src.get('path'))}</code> [{_e(state)}]"
            )
    elif name == "lockfile":
        if details.get("path"):
            items.append(f"Path: <code>{_e(details['path'])}</code>")
        if details.get("exists") and details.get("in_sync") is False:
            items.append(
                f"Lockfile drift: <code>+{int(details.get('added', 0))} "
                f"-{int(details.get('removed', 0))} ~{int(details.get('changed', 0))}</code>"
            )
    elif name == "runtime":
        if details.get("config_dir"):
            items.append(f"Config dir: <code>{_e(details['config_dir'])}</code>")
        if details.get("var_dir"):
            items.append(f"Var dir: <code>{_e(details['var_dir'])}</code>")
    elif name == "mcp":
        if details.get("binary"):
            items.append(f"Binary: <code>{_e(details['binary'])}</code>")
    elif name == "clients":
        for client in details.get("clients") or []:
            items.append(f"<strong>{_e(client.get('name'))}</strong>: {_e(client.get('status'))}")
    if not items:
        return ""
    return "<ul class=doc-details>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>"


class _Handler(BaseHTTPRequestHandler):
    server_version = f"Poneglyph/{__version__}"
    index_loader: Callable[[], Index] = staticmethod(_load_index)

    def log_message(self, format: str, *args: Any) -> None:  # quiet by default
        pass

    def _etag_matches(self, etag: str) -> bool:
        header = self.headers.get("If-None-Match")
        if not header:
            return False
        for token in header.split(","):
            candidate = token.strip()
            if candidate == "*" or candidate == etag or candidate == f"W/{etag}":
                return True
        return False

    def _send(self, status: int, body: bytes, content_type: str, *, head_only: bool = False) -> None:
        etag = f'"{hashlib.sha256(body).hexdigest()[:32]}"' if status == 200 else None
        if etag is not None and self._etag_matches(etag):
            self.send_response(304)
            self.send_header("ETag", etag)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", _CSP)
            self.end_headers()
            return
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if etag is not None:
            self.send_header("ETag", etag)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", _CSP)
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def _json(self, payload: Any, status: int = 200, *, head_only: bool = False) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8", errors="backslashreplace")
        self._send(status, body, "application/json; charset=utf-8", head_only=head_only)

    def _html(self, title: str, body: str, status: int = 200, index: Index | None = None,
              active: dict[str, str | None] | None = None, *, head_only: bool = False) -> None:
        nav = ""
        if index is not None:
            act = active or {}
            q = act.get("q")
            cat_active = act.get("category")
            src_active = act.get("source")
            kind_active = act.get("kind")
            tag_active = act.get("tag")
            explain_active = act.get("explain")
            sort_active = act.get("sort")

            def _nav_link(href: str, label: str, count: int, is_active: bool) -> str:
                cls = " class=active aria-current=page" if is_active else ""
                return f"<a{cls} href='{_e(href)}'>{_e(label)} <span class=n>{count}</span></a>"

            nav = "<b>Categories</b>" + "".join(
                _nav_link(_url(q=q, category=c["category"], source=src_active, kind=kind_active, tag=tag_active, explain=explain_active, sort=sort_active),
                          c["category"], c["entries"], cat_active == c["category"])
                for c in index.categories()
            )
            topics = index.topic_counts()
            if topics:
                nav += "<br><b>Topics</b>" + "".join(
                    _nav_link(_url(q=q, category=t["topic"], source=src_active, kind=kind_active, tag=tag_active, explain=explain_active, sort=sort_active),
                              t["topic"], t["entries"], cat_active == t["topic"])
                    for t in topics
                )
            nav += "<br><b>Sources</b>" + "".join(
                _nav_link(_url(q=q, category=cat_active, source=s["name"], kind=kind_active, tag=tag_active, explain=explain_active, sort=sort_active),
                          s["name"], s["entries"], src_active == s["name"])
                for s in index.data["sources"]
            )
            kinds = _kinds(index)
            if kinds:
                nav += "<br><b>Kinds</b>" + "".join(
                    _nav_link(_url(q=q, category=cat_active, source=src_active, kind=k["kind"], tag=tag_active, explain=explain_active, sort=sort_active),
                              k["kind"], k["entries"], kind_active == k["kind"])
                    for k in kinds
                )
            top_tags = index.tags()[:15]
            if top_tags:
                nav += "<br><b>Top Tags</b>" + "".join(
                    _nav_link(_url(q=q, category=cat_active, source=src_active, kind=kind_active, tag=t, explain=explain_active, sort=sort_active),
                              t, count, tag_active is not None and tag_active.casefold() == t.casefold())
                    for t, count in top_tags
                )
        self._send(status, _page(title, body, nav), "text/html; charset=utf-8", head_only=head_only)

    def do_HEAD(self) -> None:  # noqa: N802
        self._dispatch(head_only=True)

    def do_GET(self) -> None:  # noqa: N802
        self._dispatch(head_only=False)

    def _dispatch(self, *, head_only: bool) -> None:
        if not _is_local_host(self.headers.get("Host")):
            self._send(403, b"This web UI only answers requests addressed to this computer: open it as "
                            b"http://127.0.0.1:<port>/ or http://localhost:<port>/\n",
                       "text/plain; charset=utf-8", head_only=head_only)
            return
        try:
            parts = urlsplit(self.path)
        except ValueError as error:  # for example an unfinished IPv6 address
            self._send(400, f"bad request address: {error}\n".encode("utf-8", errors="backslashreplace"),
                       "text/plain; charset=utf-8", head_only=head_only)
            return
        params = {k: v[0] for k, v in parse_qs(parts.query).items()}
        path = unquote(parts.path)
        try:
            index = type(self).index_loader()
        except Exception as error:  # pragma: no cover - surfaced to the browser
            if path.startswith("/api/"):
                self._json({"error": f"index error: {error}"}, 500, head_only=head_only)
            else:
                self._send(500, f"index error: {error}".encode("utf-8", errors="backslashreplace"),
                           "text/plain; charset=utf-8", head_only=head_only)
            return
        try:
            if path == "/":
                self._home(index, params, head_only=head_only)
            elif path.startswith("/skill/"):
                raw_qs = parse_qs(parts.query, keep_blank_values=True)
                section_present = "section" in raw_qs
                section_queries = raw_qs["section"] if section_present else []
                self._entry(
                    index,
                    path[len("/skill/"):],
                    section_queries=section_queries,
                    section_present=section_present,
                    head_only=head_only,
                )
            elif path == "/api/health":
                freshness = _index_freshness(index)
                self._json({"status": "ok", "entries": len(index.entries), "version": __version__, **freshness},
                           head_only=head_only)
            elif path == "/api/list":
                raw_sort = params.get("sort", "").strip().lower()
                if raw_sort and raw_sort not in _SORT_OPTIONS:
                    raise ValueError(f"invalid sort {raw_sort!r}: must be one of {', '.join(_SORT_OPTIONS)}")
                sort_by = raw_sort or None
                limit = _parse_limit(params.get("limit")) if params.get("limit") else None
                offset = _parse_nonneg_int(params.get("offset"), name="offset")
                tag = params.get("tag") or None
                api_filters = {"category": params.get("category"), "source": params.get("source"),
                               "kind": params.get("kind"), "tags": [tag] if tag else None}
                all_entries = index.list(**api_filters, sort=sort_by)
                total = len(all_entries)
                sliced = all_entries[offset:]
                shown = sliced[:limit] if limit is not None else sliced
                entries_out = [
                    {k: v for k, v in e.items() if k not in ("body", "synonyms")}
                    for e in shown
                ]
                self._json(
                    {"total": total, "limit": limit, "offset": offset, "entries": entries_out},
                    head_only=head_only,
                )
            elif path == "/api/search":
                q = params.get("q", "")
                limit = _parse_limit(params.get("limit"))
                offset = _parse_nonneg_int(params.get("offset"), name="offset")
                tag = params.get("tag") or None
                api_filters = {"category": params.get("category"), "source": params.get("source"),
                               "kind": params.get("kind"), "tags": [tag] if tag else None}
                all_results = index.search(q, limit=max(len(index.entries), 1), **api_filters)
                total = len(all_results)
                results = all_results[offset : offset + limit]
                payload: dict[str, Any] = {
                    "query": q,
                    "results": results,
                    "total": total,
                    "limit": limit,
                    "offset": offset,
                }
                if total == 0:
                    payload["message"] = NO_MATCH_MESSAGE
                guide = index.guidance(q, all_results, **api_filters)
                if guide is not None:
                    payload["guidance"] = guide
                self._json(payload, head_only=head_only)
            elif path == "/api/explain":
                q = params.get("q", "").strip()
                if not q:
                    self._json({"error": "missing required query parameter: q"}, 400, head_only=head_only)
                    return
                limit = _parse_limit(params.get("limit"), default=5)
                tag = params.get("tag") or None
                api_filters = {"category": params.get("category"), "source": params.get("source"),
                               "kind": params.get("kind"), "tags": [tag] if tag else None}
                self._json(index.explain(q, limit=limit, **api_filters), head_only=head_only)
            elif path.startswith("/api/entry/"):
                entry_key = path[len("/api/entry/"):]
                raw_qs = parse_qs(parts.query, keep_blank_values=True)
                want_metadata = _parse_bool_flag(raw_qs.get("metadata", [None])[0], name="metadata")
                want_toc = _parse_bool_flag(raw_qs.get("toc", [None])[0], name="toc")
                section_present = "section" in raw_qs
                section_queries = raw_qs["section"] if section_present else []
                if want_metadata and want_toc:
                    raise ValueError("metadata cannot be combined with toc")
                if want_metadata and section_present:
                    raise ValueError("metadata cannot be combined with section")
                if want_toc and section_present:
                    raise ValueError("toc cannot be combined with section")
                if section_present and (not section_queries or any(not s.strip() for s in section_queries)):
                    raise ValueError("section must not be empty")
                if want_metadata:
                    self._json(index.metadata(entry_key), head_only=head_only)
                elif want_toc:
                    opened = index.open(entry_key)
                    payload = {k: v for k, v in opened.items() if k != "content"}
                    payload["headings"] = extract_headings(opened["content"])
                    self._json(payload, head_only=head_only)
                elif section_present:
                    opened = index.open(entry_key)
                    extracted: list[dict[str, Any]] = []
                    for query in section_queries:
                        sec = extract_section(opened["content"], query)
                        if sec is None:
                            available = [h["title"] for h in extract_headings(opened["content"])]
                            suggested = suggest_sections(query, available)
                            self._json(
                                {
                                    "error": f"section {query!r} not found in {opened['key']}",
                                    "key": opened["key"],
                                    "available_sections": available,
                                    "suggested_sections": suggested,
                                },
                                404,
                                head_only=head_only,
                            )
                            return
                        extracted.append(sec)
                    payload = {k: v for k, v in opened.items() if k != "content"}
                    if len(extracted) == 1:
                        payload["section"] = extracted[0]
                    else:
                        payload["sections"] = extracted
                        payload["content"] = "\n\n".join(sec["content"].rstrip("\n") for sec in extracted)
                    self._json(payload, head_only=head_only)
                else:
                    self._json(index.open(entry_key), head_only=head_only)
            elif path == "/api/categories":
                min_entries = _parse_nonneg_int(params.get("min_entries"), name="min_entries")
                limit = _parse_limit(params.get("limit")) if params.get("limit") else None
                cats = index.category_counts(
                    min_entries=min_entries or None,
                    limit=limit,
                    source=params.get("source") or None,
                )
                self._json(cats, head_only=head_only)
            elif path == "/api/tags":
                min_entries = _parse_nonneg_int(params.get("min_entries"), name="min_entries")
                limit = _parse_limit(params.get("limit")) if params.get("limit") else None
                tags = index.tag_counts(
                    min_entries=min_entries or None,
                    limit=limit,
                    source=params.get("source") or None,
                    category=params.get("category") or None,
                )
                self._json(tags, head_only=head_only)
            elif path == "/api/sources":
                self._json(index.data["sources"], head_only=head_only)
            elif path == "/api/stats":
                freshness = _index_freshness(index)
                self._json({
                    "version": __version__,
                    "schema": index.data.get("schema"),
                    "built": index.data.get("built"),
                    "entries": len(index.entries),
                    "sources": len(index.data["sources"]),
                    "categories": len(index.categories()),
                    "tags": len(index.tags()),
                    "kinds": _kinds(index),
                    **freshness,
                }, head_only=head_only)
            elif path == "/categories":
                self._categories_page(index, params, head_only=head_only)
            elif path == "/tags":
                self._tags_page(index, params, head_only=head_only)
            elif path == "/doctor":
                self._doctor_page(index, parts.query, params, head_only=head_only)
            elif path == "/api/doctor":
                checks, strict = _parse_doctor_query(parts.query, params)
                report = run_doctor(checks=checks)
                payload = {
                    **report,
                    "strict": strict,
                    "exit_code": doctor_exit_code(report, strict=strict),
                }
                self._json(payload, head_only=head_only)
            else:
                self._html("Not found", "<p>Not found.</p>", 404, index, head_only=head_only)
        except Ambiguous as error:
            if path.startswith("/api/"):
                self._json({"error": str(error), "ambiguous": True, "candidates": error.candidates}, 409,
                           head_only=head_only)
            else:
                items = "".join(f"<li><a href='/skill/{_e(quote(c['key'], safe='/'))}'>{_e(c['key'])}</a> "
                                f"<span class=meta>{_e(c['path'])}</span></li>" for c in error.candidates)
                self._html("Ambiguous", f"<p>{_e(str(error).splitlines()[0])}</p><ul>{items}</ul>", 409, index,
                           head_only=head_only)
        except IndexError_ as error:
            if path.startswith("/api/"):
                self._json({"error": str(error)}, 503, head_only=head_only)
            else:
                self._html("Read failed", f"<p>{_e(str(error))}</p>", 503, index, head_only=head_only)
        except NotFound as error:
            suggested = index.suggest_keys(getattr(error, "query", ""), limit=3)
            if path.startswith("/api/"):
                self._json({"error": str(error), "suggested_keys": suggested}, 404, head_only=head_only)
            else:
                if suggested:
                    sugg_items = "".join(
                        f"<li><a href='/skill/{_e(quote(key, safe='/'))}'>{_e(key)}</a></li>"
                        for key in suggested
                    )
                    sugg_html = f"<h3>Did you mean...</h3><ul>{sugg_items}</ul>"
                else:
                    sugg_html = ""
                self._html("Not found", f"<p>{_e(error)}</p>{sugg_html}", 404, index, head_only=head_only)
        except (QueryError, ValueError) as error:
            if path.startswith("/api/"):
                self._json({"error": str(error)}, 400, head_only=head_only)
            else:
                self._html("Bad request", f"<p>{_e(error)}</p>", 400, index, head_only=head_only)

    def _categories_page(
        self,
        index: Index,
        params: dict[str, str],
        *,
        head_only: bool = False,
    ) -> None:
        source = params.get("source") or None
        min_entries_raw = params.get("min_entries")
        min_entries = _parse_nonneg_int(min_entries_raw, name="min_entries")
        limit_raw = params.get("limit")
        limit = _parse_limit(limit_raw) if limit_raw else None

        cats = index.category_counts(
            min_entries=min_entries or None,
            limit=limit,
            source=source,
        )

        api_params = {
            k: str(v)
            for k, v in (
                ("source", source),
                ("min_entries", min_entries if min_entries_raw else None),
                ("limit", limit),
            )
            if v is not None
        }
        api_href = "/api/categories" + (f"?{urlencode(api_params)}" if api_params else "")

        known_sources = [s["name"] for s in index.data["sources"]]
        source_opts = ["<option value=''>All sources</option>"]
        for name in known_sources:
            sel = " selected" if source == name else ""
            source_opts.append(f"<option value='{_e(name)}'{sel}>{_e(name)}</option>")
        if source and source not in known_sources:
            source_opts.append(f"<option value='{_e(source)}' selected>{_e(source)}</option>")

        min_val = str(min_entries) if min_entries_raw else ""
        lim_val = str(limit) if limit is not None else ""

        form_html = (
            "<form class=tag-filter method=get action=/categories>"
            f"<label>Source <select name=source>{''.join(source_opts)}</select></label>"
            f"<label>Min entries <input type=number name=min_entries min=0 value='{_e(min_val)}'></label>"
            f"<label>Limit <input type=number name=limit min=1 max=100 value='{_e(lim_val)}'></label>"
            "<button type=submit>Filter</button>"
            "<a class=sort-link href='/categories'>Reset</a>"
            f"<a class=sort-link href='{_e(api_href)}'>JSON (/api/categories)</a>"
            "</form>"
        )

        if cats:
            pills_html = "<div class=tag-cloud>" + "".join(
                f"<a class=tag-pill href='{_e(_url(category=item['category'], source=source))}'>"
                f"{_e(item['category'])} <span class=n>{item['entries']}</span></a>"
                for item in cats
            ) + "</div>"
        else:
            pills_html = "<p class=meta>No categories match these filters.</p>"

        noun = "category" if len(cats) == 1 else "categories"
        body = (
            "<p class=back><a href='/'>&larr; Back to browse</a></p>"
            "<h2>Categories</h2>"
            f"<p class=meta>{len(cats)} {noun}</p>"
            + form_html
            + pills_html
        )
        self._html("Categories — Poneglyph", body, 200, index, active={"source": source}, head_only=head_only)

    def _tags_page(
        self,
        index: Index,
        params: dict[str, str],
        *,
        head_only: bool = False,
    ) -> None:
        source = params.get("source") or None
        category = params.get("category") or None
        min_entries_raw = params.get("min_entries")
        min_entries = _parse_nonneg_int(min_entries_raw, name="min_entries")
        limit_raw = params.get("limit")
        limit = _parse_limit(limit_raw) if limit_raw else None

        tags = index.tag_counts(
            min_entries=min_entries or None,
            limit=limit,
            source=source,
            category=category,
        )

        api_params = {
            k: str(v)
            for k, v in (
                ("source", source),
                ("category", category),
                ("min_entries", min_entries if min_entries_raw else None),
                ("limit", limit),
            )
            if v is not None
        }
        api_href = "/api/tags" + (f"?{urlencode(api_params)}" if api_params else "")

        known_sources = [s["name"] for s in index.data["sources"]]
        source_opts = ["<option value=''>All sources</option>"]
        for name in known_sources:
            sel = " selected" if source == name else ""
            source_opts.append(f"<option value='{_e(name)}'{sel}>{_e(name)}</option>")
        if source and source not in known_sources:
            source_opts.append(f"<option value='{_e(source)}' selected>{_e(source)}</option>")

        known_cats = [c["category"] for c in index.categories()]
        cat_opts = ["<option value=''>All categories</option>"]
        for name in known_cats:
            sel = " selected" if category == name else ""
            cat_opts.append(f"<option value='{_e(name)}'{sel}>{_e(name)}</option>")
        if category and category not in known_cats:
            cat_opts.append(f"<option value='{_e(category)}' selected>{_e(category)}</option>")

        min_val = str(min_entries) if min_entries_raw else ""
        lim_val = str(limit) if limit is not None else ""

        form_html = (
            "<form class=tag-filter method=get action=/tags>"
            f"<label>Source <select name=source>{''.join(source_opts)}</select></label>"
            f"<label>Category <select name=category>{''.join(cat_opts)}</select></label>"
            f"<label>Min entries <input type=number name=min_entries min=0 value='{_e(min_val)}'></label>"
            f"<label>Limit <input type=number name=limit min=1 max=100 value='{_e(lim_val)}'></label>"
            "<button type=submit>Filter</button>"
            "<a class=sort-link href='/tags'>Reset</a>"
            f"<a class=sort-link href='{_e(api_href)}'>JSON (/api/tags)</a>"
            "</form>"
        )

        if tags:
            pills_html = "<div class=tag-cloud>" + "".join(
                f"<a class=tag-pill href='{_e(_url(tag=item['tag'], source=source, category=category))}'>"
                f"{_e(item['tag'])} <span class=n>{item['entries']}</span></a>"
                for item in tags
            ) + "</div>"
        else:
            pills_html = "<p class=meta>No tags match these filters.</p>"

        noun = "tag" if len(tags) == 1 else "tags"
        body = (
            "<p class=back><a href='/'>&larr; Back to browse</a></p>"
            "<h2>Tags</h2>"
            f"<p class=meta>{len(tags)} {noun}</p>"
            + form_html
            + pills_html
        )
        self._html("Tags — Poneglyph", body, 200, index, active={"source": source, "category": category}, head_only=head_only)

    def _doctor_page(
        self,
        index: Index,
        raw_query: str,
        params: dict[str, str],
        *,
        head_only: bool = False,
    ) -> None:
        checks, strict = _parse_doctor_query(raw_query, params)
        report = run_doctor(checks=checks)
        code = doctor_exit_code(report, strict=strict)
        summary = report["summary"]
        if code == 0:
            overall_status = "ok"
        elif summary.get("error", 0) > 0 or strict:
            overall_status = "error"
        else:
            overall_status = "warn"

        selected = set(checks) if checks else set()
        pills: list[str] = []
        all_cls = "sort-link active" if not selected else "sort-link"
        pills.append(f"<a class='{all_cls}' href='{_e(_doctor_url('/doctor', None, strict))}'>All</a>")
        for name in CHECK_NAMES:
            cls = "sort-link active" if name in selected else "sort-link"
            pills.append(f"<a class='{cls}' href='{_e(_doctor_url('/doctor', [name], strict))}'>{_e(name)}</a>")
        strict_cls = "sort-link active" if strict else "sort-link"
        strict_href = _doctor_url("/doctor", checks, not strict)
        json_href = _doctor_url("/api/doctor", checks, strict)
        pills.append(f"<a class='{strict_cls}' href='{_e(strict_href)}'>Strict: {'on' if strict else 'off'}</a>")
        pills.append(f"<a class=sort-link href='{_e(json_href)}'>JSON (/api/doctor)</a>")

        cards: list[str] = []
        for check in report["checks"]:
            details_html = _render_doctor_details(check)
            cards.append(
                "<div class=doc-card>"
                f"<div class=doc-head><strong>{_e(check['name'])}</strong> {_doctor_badge(check['status'])}</div>"
                f"<div class=snip>{_e(check['summary'])}</div>"
                f"{details_html}"
                "</div>"
            )

        body = (
            "<p class=back><a href='/'>&larr; Back to browse</a></p>"
            f"<h2>Doctor status {_doctor_badge(overall_status)}</h2>"
            f"<p class=meta>{summary['ok']} ok · {summary['info']} info · "
            f"{summary['warn']} warn · {summary['error']} fail · "
            f"exit code {code}{' (strict)' if strict else ''}</p>"
            f"<div class=sort-bar aria-label='Doctor check filters'><span>Checks:</span> {''.join(pills)}</div>"
            + "".join(cards)
        )
        self._html("Doctor — Poneglyph", body, 200, index, head_only=head_only)

    def _home(self, index: Index, params: dict, *, head_only: bool = False) -> None:
        query = params.get("q", "").strip()
        explain = "1" if params.get("explain", "").strip().lower() in ("1", "true", "on", "yes") else None
        raw_sort = params.get("sort", "").strip().lower()
        current_sort = raw_sort if raw_sort in _SORT_OPTIONS else "key"
        sort_param = current_sort if current_sort != "key" else None
        filters = {k: params.get(k) or None for k in ("category", "source", "kind", "tag")}
        index_filters = {
            "category": filters["category"],
            "source": filters["source"],
            "kind": filters["kind"],
            "tags": [filters["tag"]] if filters["tag"] else None,
        }
        hidden = "".join(
            f"<input type=hidden name={k} value='{_e(v)}'>" for k, v in filters.items() if v
        )
        if sort_param:
            hidden += f"<input type=hidden name=sort value='{_e(sort_param)}'>"
        checked = " checked" if explain else ""
        form = (f"<form action='/' method=get><div role=search><input id=q type=text name=q value='{_e(query)}' "
                f"aria-label='Search skills' placeholder='Search skills, guides, knowledge (press /)' autofocus>"
                f"{hidden} <button type=submit>Search</button>"
                f"<label class=explain-toggle><input type=checkbox name=explain value=1{checked}> Explain</label>"
                f"</div></form>")
        active_chips = []
        for k, v in filters.items():
            if v:
                drop = {**filters, k: None}
                active_chips.append(
                    f"<a class=filter-chip href='{_e(_url(q=query or None, explain=explain, sort=sort_param, **drop))}'>{_e(k)}={_e(v)} ×</a>"
                )
        filter_bar = ""
        if active_chips:
            clear_href = _url(q=query or None, explain=explain, sort=sort_param) if query else _url(explain=explain, sort=sort_param)
            filter_bar = (
                "<div class=filters>" + "".join(active_chips)
                + f"<a class=filter-clear href='{_e(clear_href)}'>Clear filters</a></div>"
            )
        explain_html = ""
        sort_bar = ""
        explicit_limit = bool(params.get("limit"))
        page_limit = _parse_limit(params.get("limit"), default=SEARCH_PAGE_SIZE if query else BROWSE_PAGE_SIZE)
        page_offset = _parse_nonneg_int(params.get("offset"), name="offset")
        limit_param = str(page_limit) if explicit_limit else None
        all_hits: list[dict] = []
        if query:
            toggle_href = _url(q=query, explain=None if explain else "1", sort=sort_param, **filters)
            toggle_label = "Hide explanation" if explain else "Explain ranking"
            toggle_link = f" <a class=explain-toggle href='{_e(toggle_href)}'>{toggle_label}</a>"
            try:
                all_hits = index.search(query, limit=max(len(index.entries), 1), **index_filters)
                heading = (f"<h3>{len(all_hits)} result{'' if len(all_hits) == 1 else 's'} for “{_e(query)}”{toggle_link}</h3>"
                           if all_hits else
                           f"<h3>{_e(NO_MATCH_MESSAGE)} for “{_e(query)}”{toggle_link}</h3><p>{_e(NO_MATCH_HINT)}</p>")
                if explain:
                    explain_html = _explain_html(index.explain(query, limit=10, **index_filters))
            except QueryError as error:
                heading = f"<p>{_e(error)}</p>"
            hits = all_hits[page_offset:page_offset + page_limit]
        else:
            all_hits = index.list(**index_filters, sort=current_sort)
            total = len(all_hits)
            hits = all_hits[page_offset:page_offset + page_limit]
            label = ", ".join(f"{k}={v}" for k, v in filters.items() if v) or "all entries"
            if page_offset > 0 or len(hits) < total:
                if hits:
                    heading = (
                        f"<h3>Showing {page_offset + 1}–{page_offset + len(hits)} of {total} "
                        f"entries ({_e(label)})</h3>"
                    )
                else:
                    heading = f"<h3>0 entries shown of {total} ({_e(label)})</h3>"
            else:
                heading = f"<h3>{total} entries ({_e(label)})</h3>"
            sort_links = "".join(
                (f"<a class='sort-link active' aria-current='true' href='{_e(_url(sort=None if opt == 'key' else opt, limit=limit_param, **filters))}'>{opt}</a>"
                 if opt == current_sort else
                 f"<a class='sort-link' href='{_e(_url(sort=None if opt == 'key' else opt, limit=limit_param, **filters))}'>{opt}</a>")
                for opt in _SORT_OPTIONS
            )
            sort_bar = f"<div class=sort-bar aria-label='Sort entries'>Sort: {sort_links}</div>"
        pager_html = _pager(page_offset, page_limit, len(hits), len(all_hits), lambda offset: _url(
            q=query or None, explain=explain if query else None, sort=sort_param, limit=limit_param,
            offset=str(offset) if offset else None, **filters))
        guide_html = ""
        if query:
            try:
                guide = index.guidance(query, all_hits, **index_filters)
            except QueryError:
                guide = None
            if guide is not None:
                guide_html = "<h3>Query guide</h3>" + "".join(
                    f"<p>{_e(line)}</p>" for line in guide["text"].splitlines())
        query_terms = [t for t in re.findall(r"[A-Za-z0-9]+", query) if len(t) >= 2] if query else None
        body = form + filter_bar + heading + sort_bar + explain_html + "".join(_hit_html(hit, query_terms) for hit in hits) + pager_html + guide_html
        self._html("Poneglyph", body, index=index, active={"q": query or None, "explain": explain, "sort": sort_param, **filters},
                   head_only=head_only)

    def _entry(
        self,
        index: Index,
        key: str,
        *,
        section_queries: list[str] | None = None,
        section_present: bool = False,
        head_only: bool = False,
    ) -> None:
        queries = section_queries or []
        if section_present and (not queries or any(not s.strip() for s in queries)):
            raise ValueError("section must not be empty")
        opened = index.open(key)
        meta = index.metadata(key)
        entry_href = _entry_link(opened)
        headings = extract_headings(opened["content"])

        extracted: list[dict[str, Any]] = []
        if section_present:
            for query in queries:
                sec = extract_section(opened["content"], query)
                if sec is None:
                    available = [h["title"] for h in headings]
                    suggested = suggest_sections(query, available)
                    if suggested:
                        sugg_items = "".join(
                            f"<li><a href='{_e(entry_href)}?{_e(urlencode([('section', title)]))}'>{_e(title)}</a></li>"
                            for title in suggested
                        )
                        sugg_html = f"<h3>Did you mean...</h3><ul>{sugg_items}</ul>"
                    else:
                        sugg_html = ""
                    if headings:
                        avail_items = "".join(
                            f"<li><a href='{_e(entry_href)}?{_e(urlencode([('section', h['title'])]))}'>{_e(h['title'])}</a></li>"
                            for h in headings
                        )
                        avail_html = f"<h3>Available sections</h3><ul>{avail_items}</ul>"
                    else:
                        avail_html = "<p class=meta>This entry has no Markdown headings.</p>"
                    miss_body = (
                        f"<p class=back><a href='/'>← Back to all entries</a> · "
                        f"<a href='{_e(entry_href)}'>Show full entry</a></p>"
                        f"<h2>{_e(opened['title'])}</h2>"
                        f"<p class=meta>{_e(opened['key'])} · {_e(opened['kind'])} · {_e(opened['path'])}</p>"
                        f"<p>Section <code>{_e(query)}</code> was not found in <code>{_e(opened['key'])}</code>.</p>"
                        f"{sugg_html}{avail_html}"
                    )
                    self._html(f"{opened['id']} — Section not found", miss_body, 404, index=index, head_only=head_only)
                    return
                extracted.append(sec)

        cat_chips = "".join(
            f"<a class=chip href='{_e(_url(category=c))}'>{_e(c)}</a>" for c in opened["categories"] + opened["topics"]
        )
        tag_chips = "".join(
            f"<a class='chip chip-tag' href='{_e(_url(tag=t))}'>{_e(t)}</a>" for t in opened["tags"]
        )
        summary_rows: list[tuple[str, str]] = [
            ("Source", str(meta.get("source", opened["source"]))),
            ("Kind", str(meta.get("kind", opened["kind"]))),
            ("Categories", ", ".join(meta.get("categories", opened["categories"])) or "-"),
            ("Tags", ", ".join(meta.get("tags", opened["tags"])) or "-"),
            ("Path", str(meta.get("path", opened["path"]))),
        ]
        first_line, about = 1, ""
        if opened["kind"] == "skill":  # without its metadata header, like `poneglyph open`: the page has rows for that
            left_out = not_covered(skill_parts(opened["content"])[0])
            if left_out:
                summary_rows.insert(0, ("Not covered", left_out))
            first_line, about = body_start(opened["content"]), f"<p>{_e(opened['description'])}</p>"
        if meta.get("trust"):
            summary_rows.insert(0, ("Check", str(meta["trust"]["text"])))
        if meta.get("topics"):
            summary_rows.append(("Topics", ", ".join(meta["topics"])))
        if meta.get("version"):
            summary_rows.append(("Version", str(meta["version"])))
        if meta.get("bytes") is not None:
            summary_rows.append(("Size", f"{meta['bytes']} bytes"))
        if meta.get("modified"):
            summary_rows.append(("Modified", str(meta["modified"])))
        if opened.get("fingerprint"):
            summary_rows.append(("Fingerprint", str(opened["fingerprint"])))
        meta_dl = (
            "<dl class=meta-summary aria-label='Entry metadata'>"
            + "".join(f"<dt>{_e(k)}</dt><dd>{_e(v)}</dd>" for k, v in summary_rows)
            + "</dl>"
        )
        note = "<p class=meta>File changed since the last index build.</p>" if opened["changed_since_index"] else ""
        from poneglyph.cli import _program  # an installed copy is usually not on the PATH
        program = _program()
        if extracted:
            sec_flags = " ".join(f"--section {shlex.quote(sec['title'])}" for sec in extracted)
            cmd = f"{program} open {opened['key']} {sec_flags}"
        else:
            cmd = f"{program} open {opened['key']}"
        copy_bar = (f"<div class=copy-bar><code>{_e(cmd)}</code>"
                    f"<button type=button class=copy-btn data-copy='{_e(cmd)}' aria-label='Copy open command'>Copy</button></div>")

        if extracted:
            if len(extracted) == 1:
                section_banner = (
                    "<div class=section-banner role=region aria-label='Focused section'>"
                    f"<span>Viewing section: <strong>{_e(extracted[0]['title'])}</strong></span>"
                    f"<a href='{_e(entry_href)}'>Show full entry</a>"
                    "</div>"
                )
                content_html = _e(extracted[0]["content"])
                page_title = f"{opened['id']} · {extracted[0]['title']}"
            else:
                titles_html = ", ".join(f"<strong>{_e(sec['title'])}</strong>" for sec in extracted)
                section_banner = (
                    "<div class=section-banner role=region aria-label='Focused sections'>"
                    f"<span>Viewing {len(extracted)} sections: {titles_html}</span>"
                    f"<a href='{_e(entry_href)}'>Show full entry</a>"
                    "</div>"
                )
                content_html = _e("\n\n".join(sec["content"].rstrip("\n") for sec in extracted))
                page_title = f"{opened['id']} · " + " + ".join(sec["title"] for sec in extracted)
            if headings:
                active_lines = {sec["line"] for sec in extracted}
                toc_items: list[str] = []
                for h in headings:
                    is_active = h["line"] in active_lines
                    cls = f"toc-link toc-l{min(h['level'], 6)}" + (" active" if is_active else "")
                    aria = " aria-current='true'" if is_active else ""
                    sec_href = f"{entry_href}?{urlencode([('section', h['title'])])}"
                    toc_items.append(f"<a class='{cls}'{aria} href='{_e(sec_href)}'>{_e(h['title'])}</a>")
                toc_html = (
                    "<div class=toc role=navigation aria-label='Table of contents'>"
                    f"<span class=toc-label>Contents</span>{''.join(toc_items)}</div>"
                )
            else:
                toc_html = ""
        else:
            section_banner = ""
            numbered = list(enumerate(opened["content"].splitlines(keepends=True), start=1))
            shown_lines = numbered[first_line - 1:] or numbered
            if len(headings) >= 2:
                toc_parts: list[str] = []
                for idx, h in enumerate(headings, start=1):
                    sec_href = f"{entry_href}?{urlencode([('section', h['title'])])}"
                    escaped_title = _e(h["title"])
                    toc_parts.append(
                        "<span class=toc-item>"
                        f"<a class='toc-link toc-l{min(h['level'], 6)}' href='#toc-{idx}'>{escaped_title}</a>"
                        f"<a class=toc-focus href='{_e(sec_href)}' title='Focus section: {escaped_title}' "
                        f"aria-label='Focus section: {escaped_title}'>&#8599;</a>"
                        "</span>"
                    )
                toc_html = (
                    "<div class=toc role=navigation aria-label='Table of contents'>"
                    f"<span class=toc-label>Contents</span>{''.join(toc_parts)}</div>"
                )
                line_to_anchor = {h["line"]: f"toc-{idx}" for idx, h in enumerate(headings, start=1)}
                content_parts: list[str] = []
                for line_no, raw_line in shown_lines:
                    anchor = line_to_anchor.get(line_no)
                    if anchor is not None:
                        line_text = raw_line.rstrip("\r\n")
                        line_ending = raw_line[len(line_text):]
                        content_parts.append(f"<span id='{anchor}' class=toc-target>{_e(line_text)}</span>{line_ending}")
                    else:
                        content_parts.append(_e(raw_line))
                content_html = "".join(content_parts)
            else:
                toc_html = ""
                content_html = _e("".join(line for _, line in shown_lines))
            page_title = opened["id"]

        body = (f"<p class=back><a href='/'>← Back to all entries</a></p>"
                f"<h2>{_e(opened['title'])}</h2><p class=meta>{_e(opened['key'])} · {_e(opened['kind'])} · "
                f"{_e(opened['path'])}</p>{about}{cat_chips}{tag_chips}{meta_dl}{copy_bar}{section_banner}{toc_html}{note}"
                f"<pre>{content_html}</pre>")
        self._html(page_title, body, index=index, head_only=head_only)


def _is_local_host(header: str | None) -> bool:
    """Whether a request names this computer in its Host header.

    The address alone does not protect the server: a web page can let its own name point to 127.0.0.1 (DNS
    rebinding) and then read the answers, with the user's own notes in them. Its requests carry its name.
    Programs that send no Host header are not browsers, and the port may differ behind a tunnel."""
    if header is None:
        return True
    name = re.sub(r":\d*\Z", "", header.strip()).lower()
    if name.startswith("[") and name.endswith("]"):
        name = name[1:-1]
    if name == "localhost":
        return True
    try:
        return ipaddress.ip_address(name).is_loopback
    except ValueError:
        return False


class _Server(ThreadingHTTPServer):
    # On Windows the address reuse that is harmless elsewhere lets a second server take the same port: both start,
    # and it is open which of them answers.
    allow_reuse_address = os.name != "nt"

    def server_bind(self) -> None:
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def handle_error(self, request: Any, client_address: Any) -> None:
        if not isinstance(sys.exc_info()[1], ConnectionError):  # the browser went away: nothing to report
            super().handle_error(request, client_address)


def _check_host(host: str) -> str:
    if host == "localhost":
        return "127.0.0.1"
    try:
        if ipaddress.ip_address(host).is_loopback:
            return host
    except ValueError:
        pass
    raise ValueError(f"refusing to bind {host!r}: the web UI only listens on loopback (127.0.0.1 or ::1)")


def make_server(host: str = "127.0.0.1", port: int = 8765,
                index_loader: Callable[[], Index] | None = None) -> ThreadingHTTPServer:
    host = _check_host(host)
    handler = type("PoneglyphHandler", (_Handler,), {})
    if index_loader is not None:
        handler.index_loader = staticmethod(index_loader)
    if not 0 <= port <= 65535:
        raise ValueError(f"invalid port {port}: use a number from 1 to 65535, or 0 for any free port")
    server_class = _Server
    if ":" in host:
        server_class = type("V6Server", (_Server,), {"address_family": socket.AF_INET6})
    try:
        return server_class((host, port), handler)
    except OSError as error:
        if error.errno in (errno.EADDRINUSE, errno.EACCES):
            raise OSError(f"port {port} is in use or not allowed on {host}; choose another one with --port, "
                          "or --port 0 for any free port") from error
        raise


def serve(host: str = "127.0.0.1", port: int = 8765) -> int:
    server = make_server(host, port)
    address, bound = server.server_address[:2]
    print(f"Poneglyph web UI on http://{'[' + address + ']' if ':' in address else address}:{bound}/ (Ctrl+C stops)",
          flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def serve_in_thread(server: ThreadingHTTPServer) -> threading.Thread:
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return thread
