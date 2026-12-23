---
name: serve-local-text-files-with-explicit-mime-types
description: "use this when serving custom-extension text files (such as `.pine`, `.toml`, `.log`, `.yaml`, `.jsonl`) from a local Python or dev HTTP server and browsers force a file download instead of displaying readable text inline. Not for production CDN static hosting."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, http, mime-types, python, local-dev, web"
  example-task: "Python's `http.server` serves `indicator.pine` as `application/octet-stream`, triggering a browser download instead of letting you view or copy the script."
---
# Serve local script and text files with explicit text/plain MIME types

## When to use / not
- Use when sharing or inspecting local text/script artifacts over `127.0.0.1` in a browser or local tool.
- Not for exposing local files on `0.0.0.0` public interfaces or serving untrusted user uploads as `text/html` (XSS risk).

## Steps
1. **Diagnose the header:** run `curl -sSI http://127.0.0.1:8000/sample.pine` and check `Content-Type`—standard `python3 -m http.server` falls back to `application/octet-stream` for unknown extensions like `.pine`, `.example` (e.g., `.env.example`), or `.jsonl`, which forces browsers to download.
2. **Serve only a dedicated loopback (`127.0.0.1`) directory** containing no symlinks to parent directories and no secrets/keys so local dev files are never exposed on your LAN or accidentally leaked.
3. Create a small Python `SimpleHTTPRequestHandler` subclass that maps custom extensions in `extensions_map` (e.g., `.pine`, `.jsonl`, `.example`—or an exact filename check for `.env.example`) to **`text/plain; charset=utf-8`**, and explicitly sends `self.send_header('X-Content-Type-Options', 'nosniff')` inside `end_headers()` before `super().end_headers()`.
4. Alternatively, if you only need to paste a local script into a browser editor (such as an IDE or chart script editor), copy directly to the clipboard (`xclip -selection clipboard < file`, `wl-copy < file`, or `pbcopy < file`) instead of running an HTTP server at all.
5. Always specify **`charset=utf-8`** on `text/plain` so non-ASCII characters (umlauts, symbols, box-drawing chars) render cleanly without mojibake.
6. Verify with `curl -sSI http://127.0.0.1:8000/sample.pine` that `Content-Type: text/plain; charset=utf-8` and `X-Content-Type-Options: nosniff` are present and `Content-Disposition` is absent (or `inline`).

## Pitfalls
- Serving arbitrary local files as `text/html` instead of `text/plain; charset=utf-8`, which causes browsers to execute embedded `<script>` tags.
- Starting `python3 -m http.server` without `--bind 127.0.0.1`, inadvertently exposing the working directory to the local network.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
