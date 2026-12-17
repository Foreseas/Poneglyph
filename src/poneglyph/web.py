"""A small read-only web UI for the skill index, bound to loopback only.

    poneglyph serve [--port 8765]

Pages: / (search box, categories, results for ?q=, ?category=, ?source=),
/skill/<key> (full text). JSON: /api/search?q=..., /api/entry/<key>,
/api/categories. Standard library only (http.server); every value is HTML
escaped; nothing on disk is written by a request.
"""

from __future__ import annotations

import html
import ipaddress
import json
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable
from urllib.parse import parse_qs, quote, unquote, urlsplit

from poneglyph import __version__
from poneglyph.index import NO_MATCH_HINT, NO_MATCH_MESSAGE, Ambiguous, Index, IndexError_, NotFound, load_index
from poneglyph.search import QueryError

__all__ = ["make_server", "serve", "LOOPBACK_HOSTS"]


def _load_index() -> Index:
    """Index for one request: read the stored file, or build it in memory, and never write it."""
    return load_index(write=False)

LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")

_STYLE = """
body{font:15px/1.5 system-ui,sans-serif;margin:0;background:#f6f5f1;color:#222}
header{background:#1d3557;color:#fff;padding:12px 20px}header a{color:#fff;text-decoration:none;font-weight:600}
main{display:flex;gap:24px;padding:20px;max-width:1200px;margin:auto}
nav{min-width:220px}nav a{display:block;color:#1d3557;text-decoration:none;padding:2px 0}
nav .n{color:#888;font-size:12px}section{flex:1;min-width:0}
form input[type=text]{width:70%;padding:8px;font-size:16px}form button{padding:8px 14px}
.hit{background:#fff;border:1px solid #ddd;border-radius:6px;padding:10px 14px;margin:10px 0}
.hit a{font-weight:600;color:#1d3557}.meta{color:#777;font-size:12px}.snip{color:#444;font-size:13px}
pre{white-space:pre-wrap;word-wrap:break-word;background:#fff;border:1px solid #ddd;padding:16px;border-radius:6px}
.chip{display:inline-block;background:#e7ecf3;border-radius:10px;padding:0 8px;margin-right:4px;font-size:12px}
"""


def _e(value: Any) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _page(title: str, body: str, nav: str = "") -> bytes:
    return (
        "<!doctype html><html lang=en><head><meta charset=utf-8>"
        f"<meta name=viewport content='width=device-width,initial-scale=1'><title>{_e(title)}</title>"
        f"<style>{_STYLE}</style></head><body><header><a href='/'>Poneglyph</a> "
        f"<span class=meta style='color:#cfd8e3'>skill browser {_e(__version__)}</span></header>"
        f"<main><nav>{nav}</nav><section>{body}</section></main></body></html>"
    ).encode("utf-8", errors="backslashreplace")


def _entry_link(entry: dict) -> str:
    return f"/skill/{quote(entry['key'], safe='/')}"


def _hit_html(entry: dict) -> str:
    chips = "".join(f"<span class=chip>{_e(c)}</span>" for c in entry["categories"])
    score = f" · score {entry['score']}" if "score" in entry else ""
    if entry.get("low_confidence"):
        score += " · weak match"
    snippet = f"<div class=snip>{_e(entry['snippet'])}</div>" if entry.get("snippet") else ""
    return (f"<div class=hit><a href='{_e(_entry_link(entry))}'>{_e(entry['id'])}</a> "
            f"<span class=meta>{_e(entry['source'])} · {_e(entry['kind'])}{score}</span><br>"
            f"{chips}<div>{_e(entry['description'])}</div>{snippet}</div>")


class _Handler(BaseHTTPRequestHandler):
    server_version = f"Poneglyph/{__version__}"
    index_loader: Callable[[], Index] = staticmethod(_load_index)

    def log_message(self, format: str, *args: Any) -> None:  # quiet by default
        pass

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload: Any, status: int = 200) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8", errors="backslashreplace"), "application/json; charset=utf-8")

    def _html(self, title: str, body: str, status: int = 200, index: Index | None = None) -> None:
        nav = ""
        if index is not None:
            nav = "<b>Categories</b>" + "".join(
                f"<a href='/?category={quote(c['category'])}'>{_e(c['category'])} <span class=n>{c['entries']}</span></a>"
                for c in index.categories())
            nav += "<br><b>Sources</b>" + "".join(
                f"<a href='/?source={quote(s['name'])}'>{_e(s['name'])} <span class=n>{s['entries']}</span></a>"
                for s in index.data["sources"])
        self._send(status, _page(title, body, nav), "text/html; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        parts = urlsplit(self.path)
        params = {k: v[0] for k, v in parse_qs(parts.query).items()}
        path = unquote(parts.path)
        try:
            index = type(self).index_loader()
        except Exception as error:  # pragma: no cover - surfaced to the browser
            self._send(500, f"index error: {error}".encode(), "text/plain; charset=utf-8")
            return
        try:
            if path == "/":
                self._home(index, params)
            elif path.startswith("/skill/"):
                self._entry(index, path[len("/skill/"):])
            elif path == "/api/search":
                limit = max(1, min(100, int(params.get("limit", "20"))))
                results = index.search(params.get("q", ""), limit=limit, category=params.get("category"),
                                       source=params.get("source"), kind=params.get("kind"))
                payload = {"query": params.get("q", ""), "results": results}
                if not results:
                    payload["message"] = NO_MATCH_MESSAGE
                guide = index.guidance(params.get("q", ""), results, category=params.get("category"),
                                       source=params.get("source"), kind=params.get("kind"))
                if guide is not None:
                    payload["guidance"] = guide
                self._json(payload)
            elif path.startswith("/api/entry/"):
                self._json(index.open(path[len("/api/entry/"):]))
            elif path == "/api/categories":
                self._json(index.categories())
            else:
                self._html("Not found", "<p>Not found.</p>", 404, index)
        except Ambiguous as error:
            if path.startswith("/api/"):
                self._json({"error": str(error), "ambiguous": True, "candidates": error.candidates}, 409)
            else:
                items = "".join(f"<li><a href='/skill/{_e(c['key'])}'>{_e(c['key'])}</a> "
                                f"<span class=meta>{_e(c['path'])}</span></li>" for c in error.candidates)
                self._html("Ambiguous", f"<p>{_e(str(error).splitlines()[0])}</p><ul>{items}</ul>", 409, index)
        except IndexError_ as error:
            if path.startswith("/api/"):
                self._json({"error": str(error)}, 503)
            else:
                self._html("Read failed", f"<p>{_e(str(error))}</p>", 503, index)
        except NotFound as error:
            if path.startswith("/api/"):
                self._json({"error": str(error)}, 404)
            else:
                self._html("Not found", f"<p>{_e(error)}</p>", 404, index)
        except (QueryError, ValueError) as error:
            if path.startswith("/api/"):
                self._json({"error": str(error)}, 400)
            else:
                self._html("Bad request", f"<p>{_e(error)}</p>", 400, index)

    def _home(self, index: Index, params: dict) -> None:
        query = params.get("q", "").strip()
        filters = {k: params.get(k) or None for k in ("category", "source", "kind")}
        form = (f"<form action='/' method=get><input type=text name=q value='{_e(query)}' "
                "placeholder='Search skills, guides, knowledge' autofocus> <button>Search</button></form>")
        if query:
            try:
                hits = index.search(query, limit=50, **filters)
                heading = (f"<h3>{len(hits)} results for “{_e(query)}”</h3>" if hits else
                           f"<h3>{_e(NO_MATCH_MESSAGE)} for “{_e(query)}”</h3><p>{_e(NO_MATCH_HINT)}</p>")
            except QueryError as error:
                hits, heading = [], f"<p>{_e(error)}</p>"
        else:
            hits = index.list(**filters)
            label = ", ".join(f"{k}={v}" for k, v in filters.items() if v) or "all entries"
            heading = f"<h3>{len(hits)} entries ({_e(label)})</h3>"
        guide_html = ""
        if query:
            try:
                guide = index.guidance(query, hits, **filters)
            except QueryError:
                guide = None
            if guide is not None:
                guide_html = "<h3>Query guide</h3>" + "".join(
                    f"<p>{_e(line)}</p>" for line in guide["text"].splitlines())
        body = form + heading + "".join(_hit_html(hit) for hit in hits) + guide_html
        self._html("Poneglyph", body, index=index)

    def _entry(self, index: Index, key: str) -> None:
        opened = index.open(key)
        chips = "".join(f"<span class=chip>{_e(c)}</span>" for c in opened["categories"] + opened["tags"])
        note = "<p class=meta>File changed since the last index build.</p>" if opened["changed_since_index"] else ""
        body = (f"<h2>{_e(opened['title'])}</h2><p class=meta>{_e(opened['key'])} · {_e(opened['kind'])} · "
                f"{_e(opened['path'])}</p>{chips}{note}<pre>{_e(opened['content'])}</pre>")
        self._html(opened["id"], body, index=index)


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
    server_class = ThreadingHTTPServer
    if ":" in host:
        import socket
        server_class = type("V6Server", (ThreadingHTTPServer,), {"address_family": socket.AF_INET6})
    return server_class((host, port), handler)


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
