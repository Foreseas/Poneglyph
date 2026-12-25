# HTTP request smuggling tables

## Framing preference vs leftover (lab)

Toy parsers choose either Content-Length (CL) or Transfer-Encoding chunked (TE)
on the same bytes. Leftover bytes are what a reused back-end connection would
prepend to the next request.

| Variant | Front-end rule | Back-end rule | Lab leftover on back-end | Notes |
| --- | --- | --- | --- | --- |
| CL.TE | CL=13 | TE (stop at `0` chunk) | `SMUGGLED` | Academy basic CL.TE shape |
| TE.CL | TE (full chunked message) | CL=3 | starts with `SMUGGLED` | Academy basic TE.CL shape |
| TE.TE (dual header) | any TE line contains `chunked` | last TE must equal `chunked` else CL | disagreeing leftovers (`GET /admin...` vs `\r\n0\r\n...`) | Obfuscation / duplicate TE |
| Reject both + close | dual CL+TE → 400 semantics | n/a | empty; connection marked closed | RFC 9112 §6.1 MUST close |

Lab: the author's own script (Python 3.13.5, not part of this library) — `all_checks=5 passed`.

## RFC 9112 anchors

| Clause | Requirement (paraphrase) | Defensive takeaway |
| --- | --- | --- |
| §6.2 | Sender MUST NOT send Content-Length when Transfer-Encoding is present | Dual-header requests are malformed from honest clients |
| §6.3 (3) | If both TE and CL present, TE overrides CL; message ought to be handled as an error; intermediaries that forward MUST remove CL and process TE first | Prefer reject; if process via TE, still treat as hostile |
| §6.1 | Server MAY reject dual-header or process via TE alone; **MUST close** the connection afterward | Keep-alive after dual-header handling is non-compliant and unsafe |
| §11.2 | Request smuggling exploits parser differences among recipients | Spec explicitly calls out the class |

## HTTP/2 downgrade (H2.CL / H2.TE)

| Risk | What goes wrong | Control |
| --- | --- | --- |
| H2.CL | Edge trusts H2 DATA length; upstream trusts attacker-influenced `Content-Length` from downgrade | Regenerate CL from DATA length; reject mismatch |
| H2.TE | Edge forwards or injects `Transfer-Encoding: chunked` into H1 upstream | Strip connection-specific headers; never forward TE from H2 clients |
| Header injection on rewrite | CRLF / colon-in-name / space-in-method survive into H1 start-line or fields | Validate against H1 syntax before rewrite |
| End-to-end H2 | Single length mechanism in frames | Prefer this; no classic CL/TE desync |

PortSwigger: *HTTP/2: The Sequel is Always Worse*; Academy "Advanced request smuggling".

## Obfuscation examples (TE.TE)

Illustrative mutations that cause one hop to ignore TE (non-exhaustive):

| Mutation | Idea |
| --- | --- |
| `Transfer-Encoding: xchunked` | Value not exactly `chunked` |
| `Transfer-Encoding: chunked` + second `Transfer-Encoding: x` | Duplicate / last-wins vs any-wins |
| `Transfer-Encoding: chunked` with unusual whitespace / obs-fold | Lenient line parsers |
| `Transfer-Encoding: chunked, identity` style lists | List vs single-token parsers |

Treat every mutation as hostile: normalize or reject at the edge; never rely on "our back-end is strict" alone.

## Control sketch

| Situation | Prefer | Also |
| --- | --- | --- |
| Single reverse proxy + app, both H1 | Front-end rejects dual CL+TE and obfuscated TE; back-end rejects+closes anything ambiguous | Limit upstream keep-alive until proven |
| HTTP/2 clients, H1 app servers | HTTP/2 end-to-end if possible; else regenerate length on downgrade | Strip TE / connection headers |
| CDN + origin | Confirm CDN normalizes ambiguous requests; origin still closes on ambiguity | Re-test after CDN config changes |
| Mesh / multiple proxies | Every pooled hop pair needs agreement; map each reuse pool | Prefer one framing policy fleet-wide |
| WAF in front | Do not assume WAF sees the same request the app sees once desynced | Fix framing; do not only add WAF signatures |

## Impact classes (why framing fixes beat gadget patches)

| Impact | How desync enables it |
| --- | --- |
| Front-end ACL / WAF bypass | Smuggled request never inspected as its own message |
| Cache poisoning | Smuggled response captured into shared cache key of victim URL |
| Credential / page capture | Victim request appended to attacker prefix; response returned to attacker |
| Internal route reachability | Absolute-form or weird target only accepted on back-end |

## Primary sources

- RFC 9112: HTTP/1.1 Messaging — https://www.rfc-editor.org/rfc/rfc9112.html (§6.1, §6.2, §6.3, §11.2)
- PortSwigger Web Security Academy: HTTP request smuggling — https://portswigger.net/web-security/request-smuggling
- PortSwigger Research: HTTP Desync Attacks: Request Smuggling Reborn — https://portswigger.net/research/http-desync-attacks-request-smuggling-reborn
- PortSwigger Research: HTTP/2: The Sequel is Always Worse — https://portswigger.net/research/http2
- PortSwigger Research: Browser-Powered Desync Attacks — https://portswigger.net/research/browser-powered-desync-attacks
- CWE-444: Inconsistent Interpretation of HTTP Requests ('HTTP Request/Response Smuggling') — https://cwe.mitre.org/data/definitions/444.html
- Watchfire / Linhart et al. (2005): HTTP Request Smuggling (historical root)
