# Serve local script and text files with explicit text/plain MIME types: background

## Notes
In Python 3, updating `extensions_map` with `{'.pine': 'text/plain; charset=utf-8', '.jsonl': 'text/plain; charset=utf-8', '.example': 'text/plain; charset=utf-8'}` (or overriding `guess_type` for exact filenames like `.env.example`) and emitting `X-Content-Type-Options: nosniff` in `end_headers()` fixes unknown text extensions cleanly.

## Result format
Loopback-only local server returning `Content-Type: text/plain; charset=utf-8` + `X-Content-Type-Options: nosniff`, verified via `curl -sI`.

## Failure cases
- Browser still downloads the file: clear cached response headers (hard reload) and confirm no `Content-Disposition: attachment` header is injected by a proxy.
- File has no extension at all: map `''` (empty extension key) in `extensions_map` to `'text/plain; charset=utf-8'`.

## Sources (checked 2026-12-23)
- MDN Web Docs, MIME Types & `X-Content-Type-Options` (https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-Content-Type-Options)
- Python Official Documentation, `http.server` (https://docs.python.org/3.11/library/http.server.html)
