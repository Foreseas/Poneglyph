---
name: set-up-content-security-policy-with-hashes-or-nonces
description: "use this when hardening a web app's HTTP Content-Security-Policy (CSP) header to remove unsafe-inline and unsafe-eval while keeping legitimate scripts, styles and assets working. Not for replacing input escaping, CSRF tokens or backend authorization checks."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-22"
  resources: "references/background.md"
  tags: "dev, security, csp, web, headers"
  example-task: "Replace unsafe-inline in a web app's Content-Security-Policy header with SHA-256 script/style hashes and roll it out safely via Report-Only mode first."
---
# Set up Content Security Policy with hashes or nonces

## When to use / not
- Use for server-rendered web apps, static dashboards and SPAs that want strong XSS defense-in-depth.
- Not a substitute for proper HTML escaping, parameterized queries or CORS configuration.

## Steps
1. Start in `Content-Security-Policy-Report-Only` mode with a strict baseline including explicit `script-src` and `style-src` directives (`default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; report-to csp-endpoint`) paired with a `Reporting-Endpoints` response header.
2. Inventory every inline script and inline style block; prefer moving them to external same-origin files first, which simplifies CSP drastically.
3. For remaining static inline blocks, compute exact SHA-256 base64 hashes (matching exact byte content inside tags, including whitespace/newlines) and list them as 'sha256-...'; for dynamic per-request server-rendered HTML, generate a fresh cryptographically random nonce per HTTP response, place `'nonce-...'` in `script-src`/`style-src` AND matching `nonce="..."` attributes ONLY on trusted tags (and ensure nonce-bearing HTML is never cached/shared across responses via CDN/proxy!).
4. Keep `report-to` with `Reporting-Endpoints` (and optional legacy `report-uri`) active during testing, and verify both legitimate flows AND intentional inline-script blocking plus caching headers.
5. Once zero legitimate violations remain, switch the header from Report-Only to enforced Content-Security-Policy and add an automated test checking the header excludes unsafe-inline and unsafe-eval.

## Pitfalls
- Including a trailing newline mismatch when hashing an inline script: hash silently fails to match and blocks execution.
- Reusing the same static nonce across responses: breaks the security property completely—attackers can guess it.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
