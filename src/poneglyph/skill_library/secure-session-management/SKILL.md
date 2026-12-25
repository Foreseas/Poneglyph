---
name: secure-session-management
description: "Lifecycle of a server-side authenticated session: mint an opaque session ID with a CSPRNG at >=64 bits of entropy (prefer >=128), regenerate and destroy the prior ID on every privilege change to stop session fixation (CWE-384), put only that opaque ID in a cookie with Secure, HttpOnly, SameSite=Strict|Lax and a __Host- name (RFC 6265bis / layered-cookies), enforce idle and absolute timeouts plus reauthentication per NIST SP 800-63B-4 AAL bands, revoke on logout and risk events in the server store (hashed verifier, not the raw bearer), decide concurrent-session policy, and never accept session IDs from URLs or localStorage. Cross-links CSRF, JWT verify, OAuth, and password hashing. Python lab 19/19."
metadata:
  version: "1.0.2"
  tags: "session-management, session, session-id, session-token, session-cookie, session-fixation, session-hijacking, session-regeneration, regenerate-session, privilege-change, cookie-secure, httponly, samesite, __host-prefix, __secure-prefix, cookie-prefix, idle-timeout, absolute-timeout, inactivity-timeout, overall-timeout, reauthentication, logout, session-revocation, session-store, concurrent-sessions, simultaneous-logons, csprng-session, session-entropy, owasp-session, nist-800-63b, sp-800-63b-4, asvs-v3, cwe-384, cwe-613, cwe-614, cwe-1004, clear-site-data, remember-me, sticky-session, session-binding"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our Express app keeps the same connect.sid across login, sets the cookie without Secure or HttpOnly, stores raw session rows in Redis, and relies on Max-Age alone for logout. Design regeneration on privilege change, cookie attributes with __Host-, idle vs absolute timeouts for AAL2, server-side revoke, concurrent device policy, and the tests."
  resources: "references/session-management-tables.md"
---

# Secure session management

Use when designing or reviewing how an app keeps a user authenticated across
HTTP requests after login: minting and rotating session IDs, cookie flags,
timeouts, logout, concurrent devices, and the server session store. Also use
for pen-test findings about session fixation, missing cookie attributes,
insufficient expiration (CWE-613), or "logout only clears the cookie". Inputs
are the exchange mechanism (cookie vs bearer), whether state lives server-side
or in a self-contained token, the AAL / risk level, idle and absolute timeout
budgets, concurrent-session policy, store technology, and which privilege
transitions exist (login, step-up, role change, password change). Produce the
ID generation and regeneration rules, cookie attribute set, timeout and
reauthentication policy, revoke/logout behaviour, store layout, concurrent
session rules, and tests.

**Cross-skill ownership.** Stopping cross-site state changes with
Sec-Fetch-Site / Origin / synchronizer tokens is
`prevent-cross-site-request-forgery` — SameSite on the session cookie is
defense in depth there, not a substitute. Verifying a JWT once held
(algorithm pinning, `aud`, JWKS) is `verify-jwt-tokens`. Getting a code or
token safely through an OAuth/OIDC browser flow is
`secure-oauth-authorization-flows`. Hashing the human-chosen password at
login is `store-and-verify-passwords`. Stopping XSS that steals non-HttpOnly
cookies is `prevent-cross-site-scripting`. **This skill owns the lifecycle of
the server-side (or opaque) session secret after authentication succeeds:**
entropy, fixation-safe regeneration, cookie binding attributes, idle vs
absolute timeouts, server revoke, and concurrent sessions.

## Knowledge that changes decisions

- **The session secret is as strong as the login for its lifetime.** After
  authentication, whoever presents the session ID is the user. OWASP Session
  Management Cheat Sheet and NIST SP 800-63B-4 §5 require a host-issued
  secret from an approved RNG with **at least 64 bits of entropy** (OWASP;
  NIST §5.1); prefer **≥128 bits** for generated credentials (OWASP / OAuth
  guidance). The value must be opaque — no user id, role, or timestamp in
  the clear (lab 1–2). Framework default names (`PHPSESSID`, `JSESSIONID`,
  `connect.sid`) fingerprint the stack; rename to a generic id when exposure
  matters.
- **Session fixation (CWE-384) is stopped by regeneration, not by HTTPS
  alone.** An attacker who plants a known pre-auth ID into the victim's
  browser rides it into an authenticated session unless the app **issues a
  new ID and destroys the old one** on every privilege change: login,
  password change, role elevation, step-up MFA (OWASP; WSTG-SESS-03; ASVS
  V3). Strict mode never accepts an ID the server never minted (PHP's
  permissive default is a classic failure). Prefer distinct pre-auth and
  post-auth cookie names so anonymous cart state cannot bind to the
  authenticated principal (lab 3–5).
- **Cookie attributes are the browser half of the binding.** NIST §5.1.1 and
  ASVS 3.4 / RFC 6265bis (and draft layered-cookies) for session cookies:
  `Secure` (mandatory), `HttpOnly` (mandatory against DOM XSS theft),
  explicit `SameSite=Strict` (preferred) or `Lax` (never rely on browser
  default; never `None` without `Secure`), and the **`__Host-` prefix**
  (`Secure`, `Path=/`, no `Domain`) so a sibling subdomain cannot set or
  override the cookie. `__Secure-` only when subdomain sharing is required.
  Omit `Domain`; keep `Path` as narrow as practical. Do not put session IDs
  in URLs (logs, Referer, history) and do not accept a session ID from a
  query/body as a fallback (lab 6–7).
- **Idle vs absolute timeout are different clocks.** NIST SP 800-63B-4:
  activity resets the **inactivity (idle)** timer; successful
  reauthentication resets **both** idle and **overall (absolute)** timers;
  either expiry terminates the session server-side. Recommended bands:
  AAL1 overall ≤30 days (idle optional); AAL2 overall ≤24 h, idle ≤1 h
  (single-factor reauth MAY suffice after idle if overall not expired);
  AAL3 overall ≤12 h, idle ≤15 min (full AAL3 reauth). Cookie `Max-Age` /
  `Expires` MUST NOT be the enforcement mechanism — browsers with session
  restore keep "session" cookies, and an attacker with a stolen ID ignores
  client timers (lab 8–10). OWASP ballpark for non-NIST apps: idle 2–5 min
  (high value) or 15–30 min (low risk); absolute often 4–8 h for a workday.
- **Logout and risk events revoke server-side.** Clearing or overwriting the
  cookie is necessary but not sufficient: delete or mark the store row so a
  stolen copy dies (ASVS 3.3.1). On logout return
  `Clear-Site-Data: "cookies"` (and optionally cache/storage) and
  `Cache-Control: no-store` on sensitive responses. Require reauthentication
  after password/email change, recovery flows, and new-device anomalies
  (OWASP Authentication Cheat Sheet). Optional renewal timeout mid-session
  shrinks the reuse window of a leaked ID without forcing a full login.
- **Store a verifier, not a reusable bearer, when the store can leak.**
  Anyone who reads a raw session row can replay it. Prefer cookie =
  `id || secret` (or equivalent), store `id` + SHA-256(secret), compare
  constant-time; never accept `id` alone (OWASP; RFC 6819 pattern for token
  DBs). Fast hashes suffice for CSPRNG secrets — password KDFs are the wrong
  tool. Encrypt backups; never log raw session IDs (log a salted hash for
  correlation).
- **Concurrent sessions are a product decision with security consequences.**
  Allow many devices, cap them, or terminate older ones on new login. Expose
  an active-session list with remote revoke. Binding to IP or User-Agent can
  detect hijacks but breaks NAT/mobile and is bypassable — treat as a signal,
  not the sole control (lab 11–12).
- **Bearer JWTs are not this lifecycle.** A self-contained access token with
  no server revoke list cannot be logged out early without short TTL +
  rotation or a denylist — that design lives with `verify-jwt-tokens` and
  OAuth refresh rotation. Prefer opaque server sessions (or BFF-held tokens)
  for browser apps; never put session secrets in `localStorage` /
  `sessionStorage` (OWASP; NIST §5.1).

## Method

1. Choose **opaque server-side sessions** for browser apps (HttpOnly cookie)
   unless an explicit API/mobile constraint forces bearer tokens; if bearers,
   plan short TTL + revoke/denylist and cross-link JWT/OAuth skills.
2. Mint IDs with a **CSPRNG ≥128 bits** (floor 64). Reject client-supplied
   IDs the server never created.
3. On every **privilege change**, generate a new ID, bind the session data to
   it, **destroy the old ID**, and set the new cookie. Cover login, logout,
   password change, role change, and step-up.
4. Set cookie: `__Host-<name>=…; Secure; HttpOnly; Path=/; SameSite=Strict`
   (or `Lax` if top-level GET cross-site landing must carry the cookie). No
   `Domain`. Prefer non-persistent cookies; still enforce timeouts server-side.
5. Record `created_at` and `last_seen_at`. On each request: reject if
   now − created > absolute, or now − last_seen > idle; else update
   `last_seen_at`. Document AAL-aligned limits.
6. Implement **logout** as store delete/invalidate + cookie clear +
   `Clear-Site-Data`. Add "revoke all sessions" on password change.
7. Decide **concurrent session** policy (unlimited / capped / replace) and
   ship a session list + remote terminate.
8. Store **hashed verifiers** if store disclosure is in scope; restrict store
   ACL; encrypt at rest for replicas/backups.
9. Prove with tests: fixation (pre/post-auth IDs differ, old rejected),
   cookie attribute matrix, idle vs absolute clocks, logout revoke, URL-ID
   rejection, store-hash round-trip (lab 19 checks).

## Failure modes

- **No regeneration on login** — classical fixation; attacker-chosen pre-auth
  ID becomes authenticated (lab 3).
- **Regenerate but leave old ID valid** — attacker keeps the old cookie
  (lab 4).
- **Missing `Secure` / `HttpOnly` / `__Host-`** — cleartext leak, XSS theft,
  or subdomain cookie tossing (lab 6).
- **Timeouts only in cookie `Max-Age`** — stolen ID works until absolute
  wall-clock on the server would have fired; session restore revives
  "session" cookies (lab 9–10).
- **Logout deletes cookie only** — server row still accepts the stolen copy
  (lab 10).
- **Raw session secrets in the store** — read-only DB/backup dump equals
  mass hijack (lab 13).
- **Accepting session ID from query string** — fixation and Referer/log
  leakage (lab 7).
- **Tokens in `localStorage`** — any XSS exfiltrates the session (OWASP).
- **SameSite as the only CSRF control** — owned by
  `prevent-cross-site-request-forgery`; Lax still sends cookies on top-level
  GET navigations.
- **Treating access-token presence as user presence** — NIST: OAuth access
  tokens outlive the interactive session; do not equate them with a live
  subscriber session.

## Application rules

- Prefer **secure-session-management** when the bug is *how the logged-in
  browser session is created, rotated, timed out, stored, or revoked*.
- Prefer **prevent-cross-site-request-forgery** when the bug is *another site
  triggering a state change with the victim's cookies*.
- Prefer **verify-jwt-tokens** when the bug is *validating a self-contained
  bearer* (alg, signature, `aud`, `iss`, `exp`).
- Prefer **secure-oauth-authorization-flows** when the bug is *the
  authorization-code / redirect / PKCE / refresh path*.
- Prefer **store-and-verify-passwords** when the bug is *hashing or checking
  the password at the credential verifier*.

## References

Decision tables, AAL timeout bands, cookie attribute matrix, and ownership
map: `references/session-management-tables.md`.

## Sources

- OWASP Session Management Cheat Sheet —
  https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html
- NIST SP 800-63B-4 Session Management —
  https://pages.nist.gov/800-63-4/sp800-63b/session/
- NIST SP 800-63B-4 AAL reauthentication bands —
  https://pages.nist.gov/800-63-4/sp800-63b/aal/
- OWASP ASVS V3 Session Management —
  https://github.com/OWASP/ASVS/blob/master/4.0/en/0x12-V3-Session-management.md
- OWASP WSTG Testing for Session Fixation —
  https://owasp.org/www-project-web-security-testing-guide/stable/4-Web_Application_Security_Testing/06-Session_Management_Testing/03-Testing_for_Session_Fixation
- RFC 6265bis / HTTP layered cookies (`__Host-`, SameSite) —
  https://httpwg.org/http-extensions/draft-ietf-httpbis-rfc6265bis.html
  https://datatracker.ietf.org/doc/draft-ietf-httpbis-layered-cookies/
- MDN `Set-Cookie` —
  https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie
