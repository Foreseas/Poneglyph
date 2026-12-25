# Security review tables

Mappings: OWASP Top 10:2025 category and CWE Top 25 2026 rank where the CWE
is on that list (rank in brackets). Access control is summarized only; the
full matrix lives in `enforce-object-level-authorization`.

## Weakness class → code signal → fix → regression test

| Class (OWASP 2025 / CWE) | Code signal in review | Fix | Regression test |
|---|---|---|---|
| SQL injection (A05 / CWE-89 [3]) | query built with f-strings, `+`, template literals; `raw`, `$queryRawUnsafe`, `literal`, `extra`; user value in `ORDER BY` or column name | bound parameters; identifiers via allowlist map | input with `'`, `"`, `--`, `;` returns literal match or none, no SQL error; unknown sort key rejected |
| OS command injection (A05 / CWE-78 [2], CWE-77 [24]) | `shell=True`, `exec`, `system`, backticks, command string with user data | argument array without shell, or a library instead of a binary; allowlist arguments | filename `a; touch /tmp/pwn` or `$(id)` creates no file and runs nothing extra |
| Code injection (A05 / CWE-94 [6]) | `eval`, `Function()`, `exec` on input; user-supplied templates rendered server side | no evaluation of input; sandboxed, logic-less templates for user content | expression input like `{{7*7}}` or `__import__` is rendered literally or rejected |
| XSS (A05 / CWE-79 [1]) | `innerHTML`, `dangerouslySetInnerHTML`, `v-html`, `\|safe`, `mark_safe`, `Html.Raw`; input in `href`/`src`, inline scripts; uploaded HTML/SVG on app origin | auto-escaping on; context-specific encoding; maintained HTML sanitizer; `http(s)` scheme allowlist; separate origin for user files; CSP as second layer | rendered output for `<script>`, `"><img onerror>`, `javascript:` is escaped or removed |
| Missing / incorrect authorization (A01 / CWE-862 [10], CWE-863 [22], CWE-639) | lookup by ID after login check only; role check at route but not on object; tenant from header or body | object-level decision and scoped queries, see `enforce-object-level-authorization` | two-tenant negative matrix from that skill |
| Path traversal (A01 / CWE-22 [7]) | client file name into `open`, `send_file`, `path.join`, `os.path.join`; archive extraction without entry checks | server-generated names; canonical path must stay inside base dir; check every archive entry | `../`, `..\`, `%2e%2e%2f`, absolute path, zip entry `../x` → rejected, nothing read or written outside base |
| Dangerous upload (A06 / CWE-434 [15]) | trust in extension or `Content-Type`; stored in web root; served inline from app origin; no size limit | content sniffing, size limit, storage outside web root, `Content-Disposition: attachment`, `nosniff`, separate origin | HTML or SVG renamed `.png` is not served inline; oversize file → 413 |
| CSRF (A01 / CWE-352) | cookie-auth state change without token; `csrf_exempt`; state change on `GET`; CORS reflecting origin with credentials | framework CSRF tokens, `SameSite` cookies as extra layer, no state change on `GET`, explicit CORS allowlist | POST without token or with foreign `Origin` → rejected, no change |
| SSRF (A01 / CWE-918 [13]) | user URL into HTTP client, renderer or importer; redirects followed | scheme and host allowlist; resolve and reject internal ranges; connect to the checked address; re-check redirects; egress restrictions | `127.0.0.1`, `[::1]`, `169.254.169.254`, decimal IP, name resolving to private IP (stub resolver), redirect to internal → refused |
| Deserialization (A08 / CWE-502 [8]) | `pickle`, unsafe `yaml.load`, Java native serialization, `BinaryFormatter`, PHP `unserialize` on request, cookie, cache or queue data | JSON plus schema; `yaml.safe_load`; signed payloads when objects must travel | crafted object or `!!python/object` tag → rejected without side effect |
| XXE (A02 / CWE-611) | XML parser with DTDs or external entities enabled | disable DTDs and external entity resolution | document with external entity → rejected or entity unresolved |
| Missing authentication (A07 / CWE-306 [4], CWE-287 [14]) | admin, debug, metrics or job-trigger route without auth; opt-in auth decorators | auth required by default at router, explicit public list; session rotation on login | route inventory test: every non-public route → 401 without session; session ID changes after login |
| Hard-coded credentials (A07 / CWE-798) | keys, passwords, tokens in source, tests, Dockerfiles, example configs; fallback defaults | environment or secret manager; rotate anything ever committed; fail at startup when missing | app refuses to start without required secret; secret scanner in CI |
| Cryptographic failures (A04 / CWE-327, CWE-328, CWE-330, CWE-319) | MD5/SHA-1 for passwords or signatures; `Math.random`/`random` for tokens; ECB; static IV; `verify=False`; `==` on secrets | platform crypto with current defaults; CSPRNG; authenticated encryption; TLS verification on; constant-time compare; see `store-and-verify-passwords` | tampered ciphertext or MAC fails; client rejects invalid certificate; token source is the CSPRNG |
| Misconfiguration (A02) | debug on in prod settings; verbose errors; default creds; wildcard CORS; missing cookie flags and headers; sample routes | secure prod defaults, dev loosens explicitly; config validated at startup | prod config loads with debug off; error body has no stack trace; foreign `Origin` not reflected; cookies have `Secure`, `HttpOnly`, `SameSite` |
| Vulnerable components (A03) | no lockfile; unpinned images; abandoned or vendored packages | lockfiles, CI dependency audit with severity gate, scheduled updates | the CI audit job; a test exercising a previously vulnerable call you depended on |
| Logging and exposure (A09; CWE-200 [21] under A01; failing open CWE-636 under A10) | no audit event for login, role change, refund, delete; secrets or personal data in logs; unescaped input in logs; `except: pass` around checks | structured audit events, redaction, encoded fields, fail closed | captured logs contain the event and no password or token; check that throws → request denied |
| Resource consumption (CWE-400) | unbounded body, upload, page size, batch, recursion, decompression, nested-quantifier regex | limits per layer, timeouts, rate limits; see `prevent-regex-denial-of-service`, `design-rate-limits` | oversize body → 413; `limit=1000000` capped; pathological regex input under time budget |
| Input validation (A05 / CWE-20 [11]) | no schema at boundary; validation only in the frontend | schema validation server side; not a substitute for sink handling | invalid types, lengths, ranges rejected with 400 |
| Memory safety (CWE-416 [9], CWE-787 [12], CWE-122 [16], CWE-121 [19], CWE-125 [20], CWE-476, CWE-190, CWE-119) | C/C++, `unsafe`, native extensions: length arithmetic, indexing, lifetimes | bounds-checked APIs, safer languages for parsers | sanitizer builds in CI, fuzzing of parsers, crash inputs kept as test cases |
| Privilege management (A06 / CWE-269 [18]) | processes, jobs or DB roles with more rights than needed; role changes without checks | least privilege per component; separate admin roles | job and app DB roles cannot run DDL or read other schemas |

## Prioritization grid

Rank = impact row combined with reachability column; review and fix from
top left.

| Impact \ Reachability | Anonymous, internet | Any registered user (open sign-up) | Privileged user | Internal only |
|---|---|---|---|---|
| Code execution, all data, secrets | first | first | high | high (SSRF, lateral movement) |
| Cross-user or cross-tenant data, account takeover, money movement | first | high | medium | medium |
| Integrity of single records, own-account abuse | high | medium | low | low |
| Availability, low-value information leak | medium | medium | low | low |

Adjust down only for real preconditions (victim interaction, rare
configuration, narrow race window); do not count object IDs as secrets.

## STRIDE prompts per entry-point type

| Entry point | S | T | R | I | D | E |
|---|---|---|---|---|---|---|
| HTTP route | session, token, trusted headers | body fields, mass assignment, client prices | audit of state changes | over-wide responses, errors | body size, page size, expensive queries | object and function authorization |
| Webhook | signature verified on raw body | replay, reordering | delivery log | error details to sender | retries storm, large payloads | handler runs privileged actions |
| Upload / import | uploader identity | content vs. extension, path | who uploaded what | files readable by others | size, zip bombs, row counts | parser or converter execution |
| Background job / consumer | who enqueued it | job arguments from requests | job audit | logs with data | unbounded batches | runs as service account without principal |
| Admin / support | staff auth, MFA | bulk edits | admin audit trail | data exports | bulk operations | impersonation scope |
| Outbound fetch | target authenticity (TLS) | response content trusted | fetch log | internal responses returned to user | slow targets, huge responses | SSRF into internal services |

## Finding record

| Field | Content |
|---|---|
| ID, title | short, names the weakness and the place |
| Class | OWASP category with its edition, CWE ID |
| Location | file, function, entry point |
| Reachability, impact | from the grid above |
| Reproduction | test name that fails on the vulnerable code |
| Fix | commit, root cause addressed |
| Variants | other places checked and their result |
| Status | confirmed, fixed, accepted risk (owner, reason), dismissed (reason) |
