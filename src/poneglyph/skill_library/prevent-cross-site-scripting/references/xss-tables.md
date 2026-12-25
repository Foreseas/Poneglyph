# Cross-site scripting tables

Measured or quoted values behind the skill. Local results are from
Google Chrome 154.0.8037.57 headless (`--dump-dom`, each payload appends a
marker to `document.title`), Python 3.13 with Jinja 3.1.6, MarkupSafe
3.0.4, Markdown 3.11, nh3 0.3.7, bleach 6.4.0, and Node 20.19.2 with
DOMPurify 3.4.16 and 2.0.0, marked 18.1.0, sanitize-html 2.18, jsdom 24
(October 2026, single run on a shared VM). Pass/fail results are the
finding; they say nothing about other versions.

Repeated on 2026-12-25 with Chrome 159.0.8154 on Windows, same results: the
template rows (with Python's `html.escape` in place of Jinja), DOM sinks, URL
checks, all CSP rows and Trusted Types. The Markdown, sanitizer and mutation
rows were not repeated.

## Server templates with auto-escaping on (Jinja 3.1.6)

| Insertion point | Payload | Result in Chrome |
| --- | --- | --- |
| `alt="{{x}}"` (quoted) | `" onerror="..."` | blocked (quote encoded) |
| `alt={{x}}` (unquoted) | `a onerror=...` | ran |
| `href="{{u}}"` | `javascript:...` | ran on click |
| `onclick="go('{{x}}')"` | `');...;('` | ran (`&#39;` decoded before JS) |
| `<script>var c={{d\|safe}}</script>` with `json.dumps` | `</script><img onerror=...>` in a string | ran |
| `<script>var c={{d\|tojson}}</script>` | same | blocked (`<` written as `\u003c`) |

## Markdown and sanitizers

| Library | Input | Output / result |
| --- | --- | --- |
| python-markdown 3.11 | raw `<img src=x onerror="...">` | passed through, ran |
| python-markdown 3.11 | `[c](javascript:...)` | live link, ran on click |
| marked 18.1.0 | raw `<img src="x" onerror="...">` (quoted) | passed through |
| marked 18.1.0 | raw `<img src=x onerror=a+=/b/>` (unquoted, contains `=`) | escaped as text (not valid CommonMark inline HTML) |
| marked 18.1.0 | `[x](javascript:...)` | `href="javascript:..."` kept |
| nh3 0.3.7 | `<img onerror>` + `<a href="javascript:">` | `onerror` and `href` removed, no script |
| nh3 0.3.7 then `html.unescape()` | `&lt;img src=x onerror=...&gt;` | sanitized text became a live tag, ran |
| DOMPurify 3.4.16 | `<a href="javascript:alert(1)">` | `<a>x</a>` |
| bleach 6.4.0 | package metadata | `Development Status :: 7 - Inactive` |

## Mutation XSS in Chrome 154

| Sanitizer | Payload | Result after `innerHTML = sanitize(p)` |
| --- | --- | --- |
| DOMPurify 2.0.0 | `<form><math><mtext></form><form><mglyph><style></math><img src onerror=...>` | ran |
| DOMPurify 3.4.16 | same | blocked |
| DOMPurify 2.0.0 | `<svg></p><style><a title="</style><img src onerror=...>">` (CVE-2019-16728) | blocked in Chrome 154 (browser parser changed since Chrome 77) |

jsdom 24 did not reproduce either mutation and does not fire image
`onerror`, so DOM-emulator tests under-report.

## DOM sinks and URL checks (Chrome 154)

| Code | Result |
| --- | --- |
| `el.innerHTML = '<script>...</script>'` | did not run |
| `el.innerHTML = '<img src=x onerror=...>'` | ran |
| `el.textContent = '<img src=x onerror=...>'` | inert text |
| `/^javascript:/i` vs `JavaScript:...` | rejected |
| `/^javascript:/i` vs `" javascript:..."` | passed, `a.protocol` = `javascript:` |
| `/^javascript:/i` vs `"java\tscript:..."` | passed, `a.protocol` = `javascript:` |
| `new URL(u, base).protocol` in `{http:, https:}` | rejected both variants |

## CSP behaviour (Chrome 154, header-delivered)

| Policy | Injected | Result |
| --- | --- | --- |
| none | inline `<script>` + `<img onerror>` | both ran |
| `script-src 'self'; object-src 'none'` | inline + same-origin JSONP `<script src>` | inline blocked, JSONP ran |
| `script-src 'self' 'unsafe-inline'` | inline + `onerror` | both ran |
| `script-src 'nonce-R' 'unsafe-inline'; ...` | inline + `onerror` | both blocked (`unsafe-inline` ignored with nonce) |
| strict: `'nonce-R' 'strict-dynamic'; object-src 'none'; base-uri 'none'` | inline + `onerror` + JSONP, plus nonced loader | injections blocked; nonced loader and its `createElement` child ran |
| strict without `base-uri` | `<base href=other-origin>` before nonced `<script src="app.js">` | app.js loaded from the other origin and ran |
| strict with `base-uri 'none'` | same | app.js loaded from own origin |
| `Content-Security-Policy-Report-Only` (strict) | inline + `onerror` | both ran |
| strict + `require-trusted-types-for 'script'; trusted-types app` | string to `innerHTML`; policy `app`; policy `evil` | string threw `TypeError`; `app` accepted; creating `evil` threw `TypeError` |

## Field data

| Source | Number |
| --- | --- |
| Weichselbaum et al., CCS 2016 | 26,011 unique CSPs analysed; 94.72% bypassable |
| same | 75.81% of all policies (19,719) have an insecure host in their allowlist |
| same | 14 of the 15 most common allowlisted domains had unsafe endpoints (JSONP, AngularJS) |
| same | 99.34% of hosts with CSP gained no XSS protection |
| Niemczura, Kokatsu, Kotowicz (W3C, Trusted Types rollouts) | Google: 0 DOM XSS in TT-enforcing apps; XSS reports halved in 2020 and 2021 |
| same | 83% of apps already compliant in report-only; 31 code changes for 880 app migrations on the most common stack; 0 production breakages |
| web.dev strict CSP | nonce: 128+ bits, new per response, base64 |
