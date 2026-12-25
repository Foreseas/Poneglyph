# CRLF and header injection tables

Reference data for prevent-crlf-and-header-injection. The IDs come from an
earlier lab with CPython 3.13.5, Django 6.1.2 and Werkzeug 3.1.9 (P), Node
20.19.2 and Express 5.3.0 (N), Go 1.27.3 `net/http` (G), Ruby 3.3.8 (R) and
nginx 1.26.3 (X). Its scripts are not part of the library. On 2026-12-25
every row was checked again; the column "Basis" says how:

- **run**: repeated on CPython 3.10.20 and 3.14.5 or on Node 26.2.0;
- **source**: read in the source code of the project, not run;
- **docs**: stated by a page listed under "Primary sources", not run;
- **earlier lab**: only the earlier lab, not repeated.

Behavior changes between versions; re-run after upgrades.

## Primary sources

| Source | What it contributes |
| --- | --- |
| OWASP - HTTP Response Splitting | CR/LF in headers lets an attacker end the header block and control a second response; cache poisoning and XSS impact |
| OWASP WSTG-INPV-15 (v4.2) | `%0d%0a` in a redirect parameter splits the response; `Location` and `Set-Cookie` are the most likely headers; a second response can poison a cache |
| OWASP - Log Injection | Log forging example: a newline in a logged value creates a fake "User logged out" entry |
| OWASP Logging Cheat Sheet | Use structured formats such as JSON; parameterized logging alone does not prevent CR/LF log injection |
| CWE-93 / CWE-113 / CWE-117 | CRLF injection (parent), HTTP response splitting, improper output neutralization for logs |
| PortSwigger KB 00200200 - HTTP response header injection | New headers, an empty line to reach the body, cache poisoning; keep user data out of headers, allow short alphanumeric strings only, at least reject everything below 0x20 |
| RFC 9110 §5.5 | CR, LF and NUL in a field value are invalid and dangerous; a recipient rejects the message or replaces them with a space |
| RFC 9112 §2.2, §5.2 | A recipient may accept a lone LF as a line end; a bare CR is invalid or replaced; obs-fold is deprecated |
| RFC 9113 §8.2.1 | NUL, LF and CR are forbidden in HTTP/2 field values because they split once the message becomes HTTP/1.1 |
| python-security "urllib HTTP header injection" + CVE records | CVE-2019-9740 (query) and CVE-2019-9947 (path); fixed 2.7.17, 3.5.8, 3.6.9, 3.7.4, 3.8.0; `http.client.InvalidURL`; bpo-30458 note on percent-encoded CRLF in the host |
| CVE-2019-18348 | Same bug in the host part; fixed 2.7.18, 3.5.10, 3.6.11, 3.7.8, 3.8.3 |
| bpo-39603 / CVE-2020-26116 | `http.client` method injection; fixed 3.5.10, 3.6.12, 3.7.9, 3.8.5; `ValueError` |
| CVE-2024-6923 / gh-121650 | `email` module did not quote newlines on serialization; fixed 3.8.20, 3.9.20, 3.10.15, 3.11.10, 3.12.5, 3.13.0rc2; `Policy.verify_generated_headers` (default True) raises `HeaderWriteError` |
| CVE-2026-0672, CVE-2026-0865, CVE-2025-15282, CVE-2026-1299 | Line breaks in `http.cookies.Morsel`, `wsgiref.headers.Headers`, `data:` URL media types and `BytesGenerator` with `LiteralHeader`; fixed 3.10.20, 3.11.15, 3.12.13, 3.13.12, 3.14.3 |
| CVE-2026-1502 / gh-146211 | Host and headers of a proxy tunnel (`set_tunnel`); fixed 3.10.21, 3.11.16, 3.12.14, 3.13.14, 3.14.5 |
| CVE-2023-23936, Node.js February 2023 releases | undici before 5.19.1 CRLF via `host` header; Node 16.19.1, 18.14.1, 19.6.1 fixed |
| Node.js February 2016 security releases | CVE-2016-2216 response splitting via Unicode truncation; strict header character validation in 0.10.42, 0.12.10, 4.3.0, 5.6.0 |
| PHP 5.1.2 and 4.4.2 release notes, `mail()` manual | `header()` can no longer send multiple headers in one call; additional mail headers from outside data must be cleaned by the caller |
| Spring Security `FirewalledResponse` (SEC-1790) | Rejects CR/LF in header names / values, cookies and `sendRedirect` ("Invalid characters (CR/LF) in header ...") |
| Apache Tomcat `Http11OutputBuffer` source | Replaces control characters 0x00-0x1F except TAB, and 0x7F, with a space when writing headers |
| Detectify - Common nginx misconfigurations | `$uri` / `$document_uri` are decoded; `return 302 https://example.com$uri;` allows CRLF injection; use `$request_uri` |
| Gixy `http_splitting` plugin docs | Flags decoded variables and exclusive-range captures (`[^.]*`) in `rewrite`, `return`, `add_header`, `proxy_set_header`, `proxy_pass` |
| Apache Log4j 2 Pattern Layout | `%enc{pattern}{CRLF}` writes CR and LF as the literal strings `\r` and `\n`; for structured logs it points to JSON Template Layout |

## Payload matrix

| Payload | Purpose |
| --- | --- |
| `%0d%0aSet-Cookie:%20x=1` | Classic header injection after URL decoding |
| `%0aSet-Cookie:%20x=1`, `%0dSet-Cookie:%20x=1` | Bare LF / bare CR acceptance |
| `%0d%0a%0d%0a<script>...</script>` | Response splitting, attacker-controlled body |
| `%250d%250a...` | Double decoding downstream |
| `%0d%0a%20X:1` / `\r\n ` | obs-fold continuation |
| `%c4%8d%c4%8a` (U+010D U+010A), `%E5%98%8D%E5%98%8A` (U+560D U+560A) | Unicode-truncation class (CVE-2016-2216) |
| `%E2%80%A8`, `%C2%85` | U+2028 / NEL for log and viewer splitting |
| `bob%0aINFO login ok user=admin` | Log forging |
| `Hello%0aBcc:%20victim@example.net` | Mail header injection via Subject / From / Reply-To |

## Results by layer

| ID | Layer and input | Observed | Basis |
| --- | --- | --- | --- |
| P1-P3 | `http.client.putheader` CRLF / LF in value, CRLF in name | `ValueError` | run |
| P4 | `putheader` value with `\r\n ` (obs-fold) | Accepted | run |
| P5/P6 | `urlopen` raw CRLF in query / path | `InvalidURL` | run |
| P7 | `http.client` method with control characters | `ValueError` | run |
| P8 | `urlopen` with `%0d%0a` in path | Not `InvalidURL`; stays encoded | run |
| P9/P10 | `http.server` `send_header` with decoded CRLF | Raw: injected `Set-Cookie`, attacker body | run |
| P11 | Django `HttpResponse` header with CRLF | `BadHeaderError` | source |
| P12 | Django header with U+2028 | Accepted, MIME-encoded | source |
| P13 | Django `HttpResponseRedirect` with CRLF | Percent-encoded in `Location` | source |
| P14 | Python `http.cookies` (used by Django `set_cookie`) with CRLF, code of 3.13.11 | Value escaped as `\015\012`; `Path`, `Domain`, `SameSite`, `Expires` raw: injected `Set-Cookie` | run |
| P14b | Same with 3.10.20 and 3.14.5 (CVE-2026-0672 fixed) | `http.cookies.CookieError` for value and attributes | run |
| P14c | `wsgiref` `Headers` and `data:` URL media type with CRLF on 3.14.5 | `ValueError` | run |
| P15/P16 | Werkzeug `Headers.set` with LF / CR | `ValueError` | source |
| P17 | `EmailMessage` (`policy.default`) header with CR/LF | Rejected | run |
| P18 | compat32 `Message`, value with `\nBcc: ...` | `HeaderParseError` on serialize | run |
| P18b | compat32, other bare newline | `HeaderWriteError` | run |
| P18c | compat32, newline + space | Serialized as a fold | run |
| P19 | Hand-built message string with injected `Bcc` | Parsed as a real header | run |
| P20 | `smtplib.putcmd` with CRLF argument | `ValueError` | run |
| P21 | `logging` with `%s` and embedded LF | Forged second line | run |
| P22/P23 | `str.splitlines` vs bytes / file iteration | str splits on U+2028, U+2029, U+0085, VT, FF, FS/GS/RS; bytes and `newline=''` streams do not | run |
| P24-P26 | `json.dumps` | Escapes CR/LF; U+2028 raw with `ensure_ascii=False`, escaped by default | run |
| P27/P28 | Validate after one decode of `%250d%250a` | Passes; second decode yields CRLF | run |
| P29 | Control-character validator | Rejects CR, LF, NUL, DEL; allows TAB, and also U+0085 and U+2028 | run |
| N1/N2/N6 | `res.setHeader` CRLF / LF / NUL | `ERR_INVALID_CHAR` | run |
| N3 | `res.setHeader` with U+560A | `ERR_INVALID_CHAR` | run |
| N4 | U+00E9 | Accepted | run |
| N5 | CRLF in header name | `ERR_INVALID_HTTP_TOKEN` | run |
| N7 | `writeHead` reason phrase with CRLF | `ERR_INVALID_CHAR` | run |
| N8 | Express 5 `res.redirect` with decoded CRLF | `%0D%0A` in `Location` | source |
| N9 | Express `res.cookie` with CRLF | URI-encoded value; `TypeError` for an invalid path or domain | source |
| N10 | Express `res.set` with decoded CRLF | Throws; mapped to 400 by handler | source |
| N11/N12 | `http.request` / `fetch` header with CRLF | `ERR_INVALID_CHAR` / `TypeError` before connect | run |
| N13 | `http.request` path with CRLF | `ERR_UNESCAPED_CHARACTERS` | run |
| G1/G2 | Go server `Header().Set` with decoded CRLF | No injection; CR/LF replaced with spaces | source |
| G3 | Go invalid header name | Header dropped | source |
| G4/G4b | `http.Redirect` with decoded CRLF | `Location` gets spaces; HTML body link keeps raw CRLF | source |
| G5 | `http.SetCookie` with CRLF | Invalid bytes dropped, warning logged | source |
| G6 | Go client header with CRLF | `invalid header field value` | source |
| G7 | `http.NewRequest` URL with raw CRLF | `invalid control character in URL` | source |
| R1 | Ruby `Net::HTTP` header with CRLF | `ArgumentError` | source |
| R2 | Ruby `Logger` with embedded LF | Forged second line | source |
| R3 | Ruby `Logger` with JSON formatter | One record | earlier lab |
| X1 | nginx `return 302 ...$uri` | Injected `Set-Cookie` | docs |
| X2 | nginx `return 302 ...$request_uri` | Stays encoded | docs |
| X3 | nginx `add_header X-Path $1` with `([^.]*)` | Injected `Set-Cookie` | docs |
| X4 | nginx capture `([^/\s]*)` | No match, no injection | docs |

## Sink checklist

| Sink | Usual safe API | Residual risk |
| --- | --- | --- |
| Redirect `Location` | Framework redirect helper + allowlisted target | Raw header writes; Go keeps raw CRLF in body link |
| `Set-Cookie` | Cookie helper with fixed attributes | Hand-built cookie strings; `path` / `domain` from input on older Python |
| Custom response headers | Header API that rejects CR/LF | Unhandled exception becomes 500; rewriting layers corrupt values |
| Status reason phrase | Default phrases | Custom phrases from input |
| `Content-Disposition` | Helper with RFC 6266 / 5987 encoding | Hand-built `filename=` |
| Outbound HTTP client | Patched client | Old runtimes, raw sockets, SSRF toward line-based protocols |
| Proxy config | `$request_uri`, strict captures | `$uri`, `$document_uri`, `[^.]*` captures |
| Logs | Structured encoder / `%enc{}{CRLF}` | `%s` formatting, U+2028 in non-ASCII JSON |
| Mail | `EmailMessage` / validating builder | String-built headers, PHP `mail()` additional headers |
