---
name: use-curl-for-api-debugging
description: "use this when testing, debugging or reproducing HTTP/REST API calls from the terminal with curl: inspecting status codes, headers, redirects and timing cleanly, sending JSON bodies safely, passing auth tokens without leaking them in shell history, handling TLS/timeouts, and saving repeatable commands for bug reports. Not for load testing or browser automation."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "debugging, curl, http, rest-api, cli, networking"
  example-task: "Debug a failing JSON POST request with curl, inspecting response headers, status codes and timing."
---

# Use curl for API debugging

## Essential flags
- `-i` show response headers + body; `-I` HEAD request only; `-v` full request/response trace (TLS, headers).
- `-sS` silent progress meter while still showing errors; `-f` / `--fail-with-body` exit non-zero on HTTP ≥ 400 (prefer `--fail-with-body` when debugging so you still see the error JSON!).
- `-L` follow 3xx redirects (note: curl does not send auth headers to different hosts on redirect by default).
- `--connect-timeout 5 --max-time 20` prevent hanging scripts.
- `--json '{"a":1}'` (curl ≥ 7.82) sets `POST`, `Content-Type: application/json` and `Accept: application/json` in one flag; on older curl use `-X POST -H 'Content-Type: application/json' --data-raw '...'` or `--data @payload.json`.

## Practical recipes
1. **Pretty-print JSON + status**:
   `curl -sS -w '%{stderr}HTTP %{http_code} (%{time_total}s)\n' https://api.example.com/health | jq .` (`%{stderr}` keeps status/timing off stdout so `jq` receives pure JSON).
2. **Keep secrets out of shell history & `ps`**:
   Put `header = "Authorization: Bearer ..."` in a `chmod 600` file and pass `-K auth.curl` (avoid expanding `$TOKEN` directly on the command line where `ps` can expose arguments).
3. **Inspect timing breakdown**:
   `curl -sS -o /dev/null -w 'dns=%{time_namelookup}s conn=%{time_connect}s tls=%{time_appconnect}s ttfb=%{time_starttransfer}s total=%{time_total}s\n' <url>`
4. **Test a specific IP without editing `/etc/hosts`**:
   `curl --resolve api.example.com:443:203.0.113.10 https://api.example.com/health`

## Pitfalls
- Using `-k` / `--insecure` in scripts instead of fixing the CA bundle (`--cacert`).
- Using `-X POST` with `-L` (forces POST on 302/303 redirects where GET was expected — omit `-X POST` when using `-d`/`--json`).

## Output
Minimal, safe, reproducible curl command(s) with redacted auth and expected diagnostic output.

## Common failure cases
- Older curl lacks `--json` or `--fail-with-body`: check `curl --version` and fall back to `-H 'Content-Type: application/json' -d @file`.
- Binary response garbles terminal: add `-o out.bin`.

See `references/background.md` for background notes, example prompt, and sources.
