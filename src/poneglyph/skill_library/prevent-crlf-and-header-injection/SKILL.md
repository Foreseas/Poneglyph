---
name: prevent-crlf-and-header-injection
description: "Prevent CRLF injection, HTTP response header injection and response splitting (CWE-93, CWE-113), log injection / log forging (CWE-117) and SMTP / email header injection: inventory sinks (response headers, Set-Cookie, Location redirects, status lines, outbound client headers and URLs, log lines, mail headers); know which layers reject CR/LF (Node ERR_INVALID_CHAR, Django BadHeaderError, Werkzeug, Python http.client / urllib / email, Go clients, Ruby Net::HTTP), which rewrite to spaces (Go server, Tomcat) and which pass raw (Python http.server, cookie attributes in older Python, nginx $uri and regex captures, hand-built mail, plain loggers); validate the final decoded value against %0d%0a, double decoding, obs-fold and U+2028 / U+0085; encode logs structurally."
metadata:
  version: "1.0.1"
  tags: "crlf-injection, http-response-splitting, header-injection, response-header-injection, newline-injection, log-injection, log-forging, email-header-injection, smtp-header-injection, set-cookie-injection, location-header-injection, redirect-header-injection, cwe-93, cwe-113, cwe-117, percent-encoded-crlf, double-decoding, obs-fold, unicode-line-separators, nginx-uri-variable, err-invalid-char, django-badheadererror, python-headerwriteerror, log4j2-encode-crlf, wstg-inpv-15, cve-2019-9740, cve-2024-6923, cve-2016-2216, cve-2023-23936, cve-2026-0672"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "A pentest shows GET /lang?next=%0d%0aSet-Cookie:%20session=attacker sets a cookie on our users, audit logs contain forged 'login ok user=admin' lines, and the contact form lets a Subject field add a Bcc header. Inventory every sink where request data reaches a response header, redirect Location, Set-Cookie, outbound HTTP header or URL, log line or mail header across the Python, Node and nginx tiers; fix each with framework APIs plus control-character rejection on the final decoded value; encode logs structurally; and add regression tests for CRLF, bare LF, percent-encoded and double-encoded payloads."
  resources: "references/crlf-header-injection-tables.md"
  status: "verified"
  verified-by: "compared mechanism, impact, version numbers, framework behaviour and configuration advice against the OWASP, CWE, PortSwigger, Detectify, Gixy, nginx, Log4j, PHP, Node.js and Python pages, RFC 9110, RFC 9112 and RFC 9113, the CVE records and the source code of Go net/http, Tomcat, Django, Werkzeug, Ruby net-http, Express and Spring Security; ran the Python rows on CPython 3.10.20 and 3.14.5 and the Node rows on Node 26.2.0"
  sources-checked: "2026-12-25"
  not-checked: "nginx, Go, Ruby, Tomcat, Django, Werkzeug, Express and Spring Security were read, not run; the scripts of the earlier lab are not part of the library"
---

# Prevent CRLF and header injection

Use when request-derived text (query or path parameters, form fields,
headers, cookies, JSON values, filenames, usernames, upstream API data)
is written into an HTTP response header, a `Set-Cookie`, a redirect
`Location`, a status line or reason phrase, an outbound HTTP client
header / method / URL, a log line, an SMTP command or a mail header;
when a pentest or scanner reports `%0d%0a`, "HTTP response splitting",
"header injection", "log forging" or "email header injection"; when
nginx / Apache / CDN config interpolates decoded URI variables into
`return`, `rewrite` or `add_header`; or when a framework upgrade changes
how invalid header characters are handled. Inputs are the sink inventory,
framework and runtime versions, proxy configs and the log / mail
pipeline. Output is a per-sink verdict (rejects, rewrites, passes raw),
fixes that validate the *final decoded* value at the sink, structured
log encoding, and regression tests built from the payloads below.

**Cross-skill ownership.** Request desync from conflicting
`Content-Length` / `Transfer-Encoding`, CRLF or colons inside *request*
header names forwarded between proxy hops, and HTTP/2 downgrade header
smuggling belong to `prevent-http-request-smuggling`. Poisoned `Host` /
`X-Forwarded-Host` values belong to `prevent-host-header-attacks`.
Turning an injected header into a stored cache entry or a deceptive
cache key is `prevent-web-cache-poisoning-and-deception`. Where a
redirect *goes* (open redirect, scheme allowlists) is
`prevent-open-redirect`; script that runs once an injected body renders
is `prevent-cross-site-scripting`; session-fixation impact of an
injected cookie is `secure-session-management`; sender address,
display-name encoding and SMTP smuggling for contact forms are
`prevent-email-header-injection`; line-separator and
normalization details are in `handle-text-and-unicode`;
`review-code-for-security-flaws` only flags the sink class. This skill
owns *how untrusted text becomes extra header lines, extra log records
or extra mail headers*, and which runtime layer does or does not stop it.

## Knowledge that changes decisions

- **One mechanism, several protocols.** HTTP/1.x headers, SMTP commands,
  MIME / RFC 5322 headers and most line-oriented logs all use a line
  break as a record separator. If attacker text containing CR (`\r`,
  `%0d`) and / or LF (`\n`, `%0a`) is written without neutralization,
  the receiver sees an extra header, an extra command or an extra record
  (CWE-93). A double `CRLF` ends the HTTP header block, so everything after
  it is a body the attacker controls (CWE-113, OWASP HTTP Response
  Splitting). Lab P9/P10: CPython `http.server` `send_header` writes the
  decoded value raw, producing an injected `Set-Cookie` line and an
  attacker-started body.

- **Impact ranges from cookie fixation to stored XSS.** Injected
  `Set-Cookie` gives session fixation or CSRF-token overwrite; injected
  `Location` / `Refresh` gives redirects; `CRLFCRLF` + HTML gives
  reflected XSS that bypasses output encoding of the page; an injected
  `Content-Length` or a second response can poison shared caches when a
  proxy reuses the connection (PortSwigger "HTTP response header
  injection"; WSTG-INPV-15).

- **Modern runtimes mostly reject, but differently.** RFC 9110 §5.5 calls
  CR, LF and NUL in a field value invalid and dangerous; a recipient must
  reject the message or replace each of them with a space, so both
  behaviors are common. Rejecting: Node `res.setHeader` / `writeHead`
  reason phrase throw `ERR_INVALID_CHAR` for CR, LF and NUL, and header
  names throw `ERR_INVALID_HTTP_TOKEN` (N1–N7); Django `HttpResponse`
  raises `BadHeaderError` (P11); Werkzeug `Headers.set` raises `ValueError`
  for LF and bare CR (P15/P16); Ruby `Net::HTTP` header assignment raises
  `ArgumentError` (R1); Spring Security's `FirewalledResponse` rejects
  CR/LF in header names, values, cookies and `sendRedirect`. A rejection is
  an *exception*: unhandled, it becomes a 500 and possibly a stack trace.
  Catch it at the boundary and return 400 (lab N10).

- **Some layers rewrite instead of rejecting.** Go `net/http` servers
  replace CR/LF in header values with spaces on the wire
  (`X-Lang: en  X-Injected: 1`, lab G1/G2) and drop headers with invalid
  names (G3). Tomcat's `Http11OutputBuffer` replaces control characters
  (0x00–0x1F except TAB, and 0x7F) with a space. No header line is
  injected, but the stored value is corrupted, `http.Redirect` builds a
  `Location` with spaces and copies the raw CRLF into its HTML body link
  (G4/G4b), and the same value may still poison logs or mail. Treat
  rewriting as defense in depth, not validation.

- **Redirect and cookie helpers encode the value, not always the
  attributes.** Express 5 `res.redirect` percent-encodes CR/LF in
  `Location` (`%0D%0A`, N8); `res.cookie` URI-encodes the value and throws
  for an invalid path or domain (N9). Django `HttpResponseRedirect`
  percent-encodes via `iri_to_uri` (P13). Go `http.SetCookie` drops
  invalid bytes and logs a warning (G5). Python's `http.cookies`, which
  also writes the cookies of Django's `set_cookie`, escaped the value but
  wrote `Path`, `Domain`, `SameSite` and `Expires` raw until
  CVE-2026-0672 was fixed in 3.10.20, 3.11.15, 3.12.13, 3.13.12 and
  3.14.3; since then every control character raises
  `http.cookies.CookieError` (P14). Django's `BadHeaderError` check does
  not see cookies. Distributions backport such fixes, so test the
  behavior instead of comparing version numbers, and never build cookie
  attributes from input. Writing `Location` or `Set-Cookie` by hand with
  the generic header API skips these encoders.

- **The decode step decides.** Raw `\r\n` rarely arrives in a URL; `%0d%0a`
  does, and it is harmless until something decodes it. Python `urlopen`
  keeps `%0d%0a` encoded and only rejects *raw* control characters
  (P5/P6/P8), while nginx `$uri` / `$document_uri` and regex captures from
  `location ~` are *decoded*: `return 302 https://example.com$uri;` and
  `add_header X-Path $1;` with a `([^.]*)` capture inject a real
  `Set-Cookie` header (lab X1/X3). `$request_uri` stays encoded (X2; it
  also carries the query string) and a capture class like `[^/\s]*` cannot
  match CR/LF (X4). Gixy's `http_splitting` check flags these patterns.

- **Validate the final value, after the last decode.** A filter that
  decodes once and checks for control characters passes
  `%250d%250a`; a later second decode (framework, proxy, template, or a
  helper that "normalizes" input) produces real CRLF (lab P27/P28).
  Martin Panter noted on bpo-30458 that percent-encoded CRLF in a host
  becomes dangerous once decoded. Order is: decode fully, normalize,
  validate, then encode for the sink, with no decode afterwards.

- **Bare LF and bare CR are enough.** RFC 9112 §2.2 lets a recipient
  accept a lone `\n` as a line end, and a bare `\r` must be treated as
  invalid or replaced, which not every parser does. Frameworks reject each
  one individually (P2/N2/P16); your own validators must too.
  Reject all C0 controls except TAB, plus DEL (P29). TAB is legal in
  header values; obs-fold (`CRLF` followed by space or TAB) is obsolete in
  RFC 9110 / 9112 but CPython `http.client.putheader` still accepts it
  (P4), so a value containing `\r\n ` can still reach the wire as a
  continuation line that some peers unfold.

- **Unicode line separators are a second layer.** U+2028, U+2029, U+0085
  (NEL), VT, FF and FS/GS/RS are not HTTP line breaks: Django accepts
  U+2028 in a header value and MIME-encodes it (P12), and byte-level
  readers do not split on it (P23). But Python `str.splitlines()` splits on
  all of them (P22), JSON with `ensure_ascii=False` keeps U+2028 raw (P25),
  and log viewers or JavaScript consumers may render a new line. Historical
  Node CVE-2016-2216: `%c4%8d%c4%8a` (U+010D U+010A) was cut to the bytes
  `0D 0A` on write, as U+560D U+560A would be; modern Node rejects such
  characters (N3) but custom Latin-1 truncation code can repeat the bug.

- **Outbound clients are sinks too.** CVE-2019-9740 / CVE-2019-9947:
  CPython `urllib` let CRLF in the query / path inject request headers
  (for example toward Redis or Memcached behind SSRF); fixed in 2.7.17,
  3.5.8, 3.6.9, 3.7.4 and 3.8.0, raising `http.client.InvalidURL`.
  CVE-2019-18348 was the same bug in the host part (fixed in 2.7.18,
  3.5.10, 3.6.11, 3.7.8, 3.8.3) and CVE-2020-26116 in the HTTP method
  (`ValueError`, P7). More places followed in 2026: `data:` URLs in
  `urllib.request` (CVE-2025-15282, fixed with the cookie bug above) and
  the host and headers of a proxy tunnel (`set_tunnel`, CVE-2026-1502,
  fixed in 3.10.21, 3.11.16, 3.12.14, 3.13.14, 3.14.5).
  CVE-2023-23936: undici before 5.19.1 (Node 16.19.1 / 18.14.1 / 19.6.1
  fixed) allowed CRLF via the `host` header. Current Node `http.request`,
  `fetch`, Go clients and Python `http.client` reject CRLF in values,
  names and paths (N11–N13, G6/G7, P1–P3).

- **Mail headers are their own parser.** Concatenating user input into a
  raw RFC 5322 string lets `Subject: Hello\nBcc: victim@example.net` add a
  recipient that `email.message_from_string` parses as real (P19).
  CPython's modern `EmailMessage` (`policy.default`) rejects CR/LF in
  header values (P17). The legacy `compat32` `Message` raises
  `HeaderParseError` when the next line looks like a header (P18) and,
  since the CVE-2024-6923 fix (3.8.20, 3.9.20, 3.10.15, 3.11.10, 3.12.5,
  3.13.0rc2), `HeaderWriteError` for other unfolded newlines through
  `verify_generated_headers` (P18b); `BytesGenerator` with a
  `LiteralHeader` got the same check only with CVE-2026-1299. A newline
  followed by a space is a valid fold and is serialized (P18c).
  `smtplib.putcmd` rejects CR/LF in command arguments (P20, bpo-43124). For
  PHP `mail()` the manual leaves cleaning a string of additional headers to
  you, and hand-built SMTP clients have no guard at all.

- **Parameterized logging does not stop log forging.** `log.info("user=%s",
  value)` still writes an embedded LF as a new record (Python P21, Ruby
  `Logger` R2). The OWASP Logging Cheat Sheet notes that parameterized
  logging alone does not prevent CR/LF log injection. Controls: a
  structured encoder (JSON lines escape `\r` / `\n`, P24 / R3), Log4j 2
  `%enc{%m}{CRLF}` which escapes CR and LF, or replacing controls with
  visible escapes before formatting. Use `ensure_ascii` or explicit
  escaping if downstream tools split on U+2028 (P26).

## What to do

1. **Inventory sinks.** Grep for `setHeader`, `writeHead`, `res.set`,
   `res.header`, `res.append`, servlet `addHeader`, `Header().Set`,
   `send_header`, `response[...] =`, `headers[...]`, `header(` (PHP),
   `sendRedirect`, `redirect(`, `Location`, `Set-Cookie`, `Refresh`,
   `Content-Disposition`, reason-phrase arguments, nginx `return`,
   `rewrite`, `add_header`, `proxy_set_header`, Apache `Header` /
   `RewriteRule`, logger calls with interpolated input, `mail(`, SMTP
   libraries, and raw socket writers. Mark which values are
   request-derived or come from stored user data.

2. **Prefer typed helpers.** Use the framework's redirect, cookie and
   content-disposition helpers rather than raw header writes; they
   encode (lab N8, N9, P13). Build redirect targets from allowlisted
   paths, not raw input (see `prevent-open-redirect`).

3. **Reject controls at the sink.** Wrap the remaining raw header writes
   in a helper that rejects C0 controls except TAB, plus DEL, on the
   *final* string, and returns 400 on violation. Do not strip silently
   unless the field's meaning survives (stripping can join words into a
   valid but different value).

4. **Fix proxy configs.** Replace `$uri` / `$document_uri` and broad
   regex captures in `return`, `rewrite` and `add_header` with
   `$request_uri` or captures that exclude whitespace and controls
   (`[^/\s]+`); run Gixy in CI.

5. **Encode logs structurally.** Emit JSON lines (or another format with
   escaping), or use the logging framework's CRLF encoder; never rely on
   `%s` parameterization.

6. **Use modern mail APIs.** Construct messages with `EmailMessage` /
   equivalent APIs that validate headers; never concatenate header
   blocks; put user text only in the body or in validated single-line
   fields; validate addresses with a parser.

7. **Patch runtimes and clients.** Confirm Python, Node / undici and
   other clients are past the CVEs above, including the Python fixes of
   2026 for cookies, `wsgiref` headers (CVE-2026-0865), `data:` URLs and
   proxy tunnels; for legacy runtimes that lack header validation add the
   sink helper everywhere.

8. **Regression tests.** For every sink, send `%0d%0a`, `%0a`, `%0d`,
   `%250d%250a`, `\r\n ` (obs-fold), U+2028, U+0085 and U+560A, and assert
   that no extra header / record / mail header appears and that rejected
   input gives a controlled 4xx, never a 500.

## Method

1. Map every layer that writes header bytes: CDN, reverse proxy, app
   framework, app code, outbound clients, log shippers, mail relays.
2. For each layer, record version and behavior (reject, rewrite, raw) from
   [crlf-header-injection-tables](references/crlf-header-injection-tables.md);
   re-test, do not assume.
3. Trace each sink back to its source and note every decode step
   (URL decoding, form parsing, base64, JSON unescape, template rendering).
4. Fix at the sink with validation on the final value plus a typed helper;
   fix proxy variables; switch logs to structured encoding.
5. Add the payload matrix as unit and integration tests; include a raw
   socket test that reads response bytes, since HTTP client libraries may
   hide malformed headers.
6. For hunts, probe parameters reflected into headers with `%0d%0a`
   variants and inspect raw responses; avoid cache-poisoning tests on
   shared production caches.

## Concrete checks

```python
# Python: sink helper for any raw header / log / mail field
def single_line(value: str) -> str:
    if any((ord(c) < 0x20 and c != "\t") or ord(c) == 0x7F for c in value):
        raise ValueError("control character in header-bound value")
    return value
```

```js
// Node / Express: helpers encode; raw writes throw -> map to 400
app.get('/r', (req, res) => res.redirect('/home?lang=' + encodeURIComponent(req.query.lang ?? '')));
app.get('/h', (req, res) => {
  try { res.set('X-Lang', String(req.query.lang ?? '')); }
  catch (e) { if (e.code === 'ERR_INVALID_CHAR') return res.status(400).end(); throw e; }
  res.send('ok');
});
```

```nginx
# Vulnerable: $uri and $1 are decoded, %0d%0a becomes CRLF
location /old/ { return 302 https://example.com$uri; }
location ~ ^/v/([^.]*)$ { add_header X-Path $1; }
# Safer
location /old/ { return 302 https://example.com$request_uri; }
location ~ ^/v/([^/\s]+)$ { add_header X-Path $1; }
```

```xml
<!-- Log4j 2: escape CR/LF in the message -->
<PatternLayout pattern="%d %p %c - %enc{%m}{CRLF}%n"/>
```

```bash
# Probes (authorized targets only); read raw bytes
curl -s -i 'https://app.example/lang?next=%0d%0aSet-Cookie:%20crlftest=1'
curl -s -i 'https://app.example/lang?next=%250d%250aSet-Cookie:%20crlftest=1'
curl -s -i 'https://app.example/old/x%0d%0aSet-Cookie:%20crlftest=1'
```

## Failure modes

| Failure | Why it breaks | What to do instead |
| --- | --- | --- |
| Validate before the last decode | `%250d%250a` survives, a later decode yields CRLF (P27/P28) | Validate the final value at the sink |
| Check only `\r\n` | Bare `\n` or `\r` is a line end for many parsers | Reject every C0 control except TAB, and DEL |
| Trust "the framework rejects it" | Rejection is a 500; Go / Tomcat rewrite instead; `http.server`, nginx, PHP legacy paths pass raw | Know each layer's behavior; catch and map to 400 |
| nginx `$uri` or `[^.]*` captures in headers | Decoded variables inject lines (X1/X3) | `$request_uri`, whitespace-excluding captures, Gixy |
| Parameterized logging as the fix | `%s` keeps raw LF (P21, R2) | JSON lines or CRLF encoder |
| `ensure_ascii=False` logs | U+2028 stays raw and splits in some viewers (P25) | Escape U+2028 / U+2029 / U+0085 too |
| Hand-built mail headers | Injected `Bcc` parses as real (P19) | `EmailMessage`, single-line validators |
| User input in cookie `path` / `domain` | Python before the CVE-2026-0672 fix writes the attribute raw (P14) | Fixed attributes, patched runtime |
| Strip controls silently | Changes meaning, hides attacks | Reject with 400 and log the event (encoded) |
| Allow obs-fold | `\r\n ` still reaches the wire (P4) | Reject CR and LF regardless of the next byte |
| Fix only response headers | Outbound client headers and URLs inject toward internal services | Patch clients; validate before building requests |

## Limits

- The tables name the versions and say for each row whether it was run or
  read; other versions can differ. Older Node (before the
  CVE-2016-2216 fixes in 0.10.42 / 0.12.10 / 4.3.0 / 5.6.0), older Python
  (before the urllib / http.client / email fixes) and PHP before
  5.1.2 / 4.4.2 (which stopped `header()` sending multiple headers in one
  call) behave differently.
- HTTP/2 and HTTP/3 frame headers in binary, so a CRLF in a value does not
  split *there*; the risk returns when a proxy downgrades to HTTP/1.1 (see
  `prevent-http-request-smuggling`).
- CSV / spreadsheet formula injection and `Content-Disposition` filename
  quoting are separate topics.
- Log viewers, SIEMs and terminals differ in which characters they treat
  as line breaks or escape sequences; test the actual pipeline.

## Output

Deliver: a sink inventory with layer and version behavior; patches or
config diffs (helpers, nginx variables, logger encoders, mail APIs); the
payload regression tests with raw-socket assertions; for hunts, raw
request / response evidence for each injected header, log record or mail
header.

## Errors

| Symptom | Likely cause |
| --- | --- |
| 500 with `ERR_INVALID_CHAR` / `BadHeaderError` / `ValueError` | Framework rejected CR/LF but the app did not map it to 400 |
| Header value contains double spaces | Go / Tomcat replaced CR/LF with spaces; input was not validated |
| Probe works only via one route | A proxy decodes (`$uri`, capture) on that route only |
| `HeaderParseError` / `HeaderWriteError` on send | User text with newlines reached a mail header (CPython guard working) |
| Log lines start mid-record | Raw newline from user data; switch to structured encoding |
| `%0d%0a` probe does nothing, `%250d%250a` works | Double decoding somewhere downstream |

## Sources

- OWASP - HTTP Response Splitting - https://community.owasp.org/attacks/HTTP_Response_Splitting
- OWASP WSTG v4.2 - Testing for HTTP Splitting / Smuggling (WSTG-INPV-15) - https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/07-Input_Validation_Testing/15-Testing_for_HTTP_Splitting_Smuggling/
- OWASP - Log Injection - https://community.owasp.org/attacks/Log_Injection
- OWASP Logging Cheat Sheet - https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html
- MITRE CWE-93, CWE-113, CWE-117 - https://cwe.mitre.org/data/definitions/93.html
- PortSwigger - HTTP response header injection - https://portswigger.net/kb/issues/00200200_http-response-header-injection
- RFC 9110 §5.5 (field values), RFC 9112 §2.2 and §5.2 (line ends, obs-fold), RFC 9113 §8.2.1 (HTTP/2) - https://www.rfc-editor.org/rfc/rfc9110
- Python security - urllib HTTP header injection (CVE-2019-9740 / CVE-2019-9947) - https://python-security.readthedocs.io/vuln/http-header-injection2.html
- CVE records - CVE-2019-18348, CVE-2020-26116, CVE-2024-6923, CVE-2025-15282, CVE-2026-0672, CVE-2026-0865, CVE-2026-1299, CVE-2026-1502 (CPython), CVE-2023-23936 (undici) - https://www.cve.org/CVERecord?id=CVE-2026-0672
- Python docs - email policy `verify_generated_headers` - https://docs.python.org/3/library/email.policy.html
- Node.js - February 2016 (CVE-2016-2216) and February 2023 security releases - https://nodejs.org/en/blog/vulnerability/february-2016-security-releases
- Detectify - Common nginx misconfigurations - https://blog.detectify.com/industry-insights/common-nginx-misconfigurations-that-leave-your-web-server-ope-to-attack/
- Gixy - HTTP splitting check - https://github.com/yandex/gixy/blob/master/docs/en/plugins/httpsplitting.md
- Apache Log4j 2 - Pattern Layout (`%enc{}{CRLF}`) - https://logging.apache.org/log4j/2.x/manual/pattern-layout.html
- PHP 5.1.2 and 4.4.2 release notes, `mail()` manual - https://www.php.net/releases/5_1_2.php
- Source code read for the tables: Go `net/http`, Tomcat `Http11OutputBuffer`, Django `http/response.py`, Werkzeug `datastructures/headers.py`, Ruby `net-http` and `logger`, Express `response.js`, Spring Security `FirewalledResponse`, CPython `http/cookies.py`
