---
name: prevent-open-redirect
description: "Stop untrusted input from choosing where the browser goes next (CWE-601 / open redirect / unvalidated redirect): never put a request URL into Location, meta refresh, or JS location APIs; prefer opaque destination IDs mapped server-side; for local return URLs require absolute-path-only (no scheme, no authority — ASP.NET Core IsLocalUrl / LocalRedirect shape) and reject //, \\\\, and ///; for external partners parse with a maintained URL library, dual-check raw and backslash-normalized forms (Django url_has_allowed_host_and_scheme), refuse userinfo (@), non-http(s), and protocol-relative URLs, match exact host allowlist (never startsWith/contains/suffix), then redirect a reconstructed URL not the raw string; cover login?next= / returnUrl phishing chains; prove with a Python lab (26/26) covering naive echo, //evil, userinfo, startsWith/contains bypasses, backslash host flip, javascript:, ///, opaque ID, local-only, and allowlist accept/reject."
metadata:
  version: "1.0.4"
  tags: "open-redirect, open-redirector, unvalidated-redirect, unvalidated-redirects-and-forwards, cwe-601, url-redirection, location-header, returnurl, return-url, next-parameter, login-redirect, phishing-redirect, protocol-relative-url, userinfo, url-validation, islocalurl, localredirect, url-has-allowed-host-and-scheme, is-safe-url, allowlist-redirect, opaque-redirect-id, meta-refresh, location.assign, javascript-url, url-parsing-differential, portswigger-url-bypass, owasp-unvalidated-redirects"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our login posts to /Account/LogOn?returnUrl= and a legacy /redirect?url= echoes Location. A pen test phished users with returnUrl=https://app.example.com@evil.example/ and //evil.example/, and startsWith('https://app.example.com') accepted app.example.com.evil.example. Inventory every redirect sink, replace with opaque IDs or local-only / host-allowlist validators, dual-check backslash forms, reconstruct Location from validated parts, and add regression probes."
  resources: "references/open-redirect-tables.md"
---

# Prevent Open Redirect

Use when designing, reviewing, or fixing any code that sends the browser to a
URL influenced by the request: login `returnUrl` / `next` / `continue` /
`redirect_uri` *application* callbacks (not the OAuth authorization-server
registration surface), `/redirect?url=`, short-link expanders, post-logout
landing, multi-step wizards, email "click to continue" bridges, CDN or
gateway rules that set `Location`, `meta http-equiv=refresh`, and client-side
`location =`, `location.assign`, `location.replace`, or `window.open` fed from
query/hash/DOM. Also when a scanner, bounty, or CWE-601 finding cites open
redirect, unvalidated redirect/forward, or phishing via trusted-host links.
Inputs are every sink that emits a redirect, whether destinations should be
same-site only or a fixed partner list, and which frameworks already expose
local-URL helpers. Produce an inventory of sinks, an opaque-ID map or
local-only / host-allowlist policy per sink, reconstructed `Location` values,
and probes that prove attacker destinations never win.

OAuth / OIDC *authorization-server* `redirect_uri` exact matching, open
redirectors on AS hosts, and PKCE/state binding are
`secure-oauth-authorization-flows`. This skill owns general application
redirects and forwards (including the phishing chain that tricks users into
re-entering credentials on a lookalike after a trusted login). CORS Origin
reflection is `secure-cors-configuration`; SSRF when the *server* fetches the
URL is `prevent-server-side-request-forgery`. XSS via `javascript:` in a DOM
sink overlaps `prevent-cross-site-scripting` — reject non-http(s) schemes here
anyway.

## Knowledge that changes decisions

- **CWE-601 is user-controlled redirect destination.** The link the victim
  clicks starts on a trusted host; the server then sends them elsewhere.
  Phishing, drive-by download, and credential theft follow because the first
  hop looks legitimate (CWE-601; Microsoft ASP.NET Core open-redirect docs —
  login `returnUrl` double-login scam). OWASP Unvalidated Redirects and
  Forwards and OWASP Open Redirect catalog the same class. Lab cases 1–2:
  naive `Location` echo accepts absolute and protocol-relative evil URLs.
- **Opaque ID / token map beats parsing.** CWE-601 and OWASP: client sends
  `dest=dash`; server looks up `dash → /dashboard` (or a fixed partner URL).
  A traversal- or phishing-shaped string is just an unknown key. Highest
  assurance when the set of destinations is small. Lab 13–14.
- **Local return URLs: absolute path only, no authority.** ASP.NET Core
  `IsLocalUrl` / `LocalRedirect` / `RedirectHttpResult.IsLocalUrl`: no host
  or authority; absolute path (or `~/`). Reject `//evil`, `\\\\evil`, and
  `///` (Chrome treats three-or-more leading slashes as absolute; Django
  `url_has_allowed_host_and_scheme` refuses `///`). Relative path without a
  leading `/` is ambiguous — prefer requiring `/…`. Lab 12, 15–18.
- **Protocol-relative `//evil.example` is absolute to browsers.** Empty
  scheme + netloc; the browser keeps the current scheme and navigates to
  evil. Validators that only strip or require `http://` / `https://` prefixes
  treat `//evil` as "relative" (lab 8). Always parse; if netloc is set without
  an allowlisted host, reject.
- **Userinfo `@` defeats string prefix checks.** `https://app.example.com@evil.example/`
  — `startswith("https://app.example.com")` is true, but the authority host is
  `evil.example` (RFC 3986 userinfo; OWASP Open Redirect table; PortSwigger
  URL validation bypass research). Lab 4–5. GitLab and OWASP cheat sheet:
  never raw prefix/suffix matching.
- **Backslash parser differentials.** WHATWG / Chrome treat `\` like `/` in
  authority parsing; RFC 3986 / some server parsers keep `\` in userinfo.
  Sonar (mod_auth_openidc): `https://evil\@host/` can pass a server allowlist
  that sees `host` while the browser goes to `evil`. Django checks *both* the
  raw URL and `url.replace("\\", "/")` and requires both to pass. Lab 9–10,
  24. PortSwigger URL Validation Bypass Cheat Sheet (2024) catalogs domain
  allowlist, fake-relative, and encoding payloads for regression wordlists.
- **Allowlist exact hosts after parse; reconstruct Location.** Compare
  scheme, canonical hostname, and effective port to an explicit set; reject
  userinfo; constrain path when only specific endpoints are allowed; emit a
  URL built from validated components, not the raw query string (OWASP cheat
  sheet "Validating URLs"). `contains("app.example.com")` and suffix hosts
  (`app.example.com.evil.example`) fail this (lab 6–7, 26). Prefer https-only
  for external partners (`require_https`).
- **Every sink counts — not only `Location`.** Server-side forwards
  (`RequestDispatcher`, internal rewrite to `admin.jsp`) are the OWASP
  "forward" half: they can skip access control (authorization — also see
  `enforce-object-level-authorization`). DOM redirects escalate to script
  execution with `javascript:` when the attacker controls the start of the
  string (PortSwigger DOM-based open redirection). Meta refresh and
  `window.location*` need the same policy as HTTP redirects.
- **Chain redirects and trusted-host phishing.** An open redirect on your
  domain is often more valuable as a stepping stone (OAuth token/code leaks
  via open redirectors — owned by the OAuth skill; phishing emails that show
  `https://yoursite/...`) than as a solo bug. Fail closed to a safe default
  (`/`, home action); optional interstitial with a long timeout for rare
  true external exits (CWE-601 mitigations) — still avoid XSS on that page.
- **Measured lab (Python 3.13.5, the author's own, files not included):
  26/26** — naive echo, `//evil`, userinfo, startsWith/contains bypasses,
  strip-scheme miss, backslash host flip, `javascript:`, `///`, opaque ID
  hit/miss, local-only accept/reject, allowlist accept/reject/userinfo,
  protocol-relative, javascript, backslash and suffix. All probes, a control
  sketch and the bypass list to test are in
  [the tables](references/open-redirect-tables.md).

## Method

1. Inventory every redirect/forward sink: framework `Redirect`,
   `sendRedirect`, `header("Location")`, gateway/`add_header`, meta refresh,
   and JS location APIs. Note parameter names (`url`, `next`, `returnUrl`,
   `continue`, `dest`, `r`).
2. Classify each sink: (A) same-app return after login/wizard → local-only
   path policy or opaque ID; (B) fixed external partners → exact host (or
   full-URL) allowlist; (C) intentional open redirector (link shortener,
   search) → out of CWE-601 scope only if product intent is arbitrary
   destinations *and* users are warned — still isolate from auth cookies and
   OAuth hosts.
3. Eliminate raw URLs where possible: replace with opaque IDs / enum tokens
   mapped server-side (watch enumeration of IDs if destinations are
   sensitive).
4. Implement local-only: allow only paths matching `^/[^\r\n\\]*$` without
   `//` authority; use framework helpers (`LocalRedirect`, `IsLocalUrl`) when
   available; on failure redirect to a safe default and log.
5. Implement external allowlist: `urlsplit` / `URI` / `URL`; dual-check
   backslash-normalized form; require http(s) (prefer https); reject userinfo
   and empty-scheme netloc; hostname ∈ allowlist (case-normalized); rebuild
   `Location` from parts; never `startsWith` / regex / contains on the raw
   string.
6. Cover DOM and meta sinks with the same validator; block `javascript:`,
   `data:`, and `vbscript:` schemes.
7. Prove in CI: payloads from the tables above (`https://evil`, `//evil`,
   `https://trusted@evil`, `https://trusted.evil`, backslash forms,
   `javascript:`, `///`, encoded `//`) must land on the safe default; happy
   paths (`/dashboard`, allowlisted partner) still succeed.

## Boundaries and failure modes

- `startsWith("https://trusted")` / `contains(trusted)` / unanchored regex as
  the only check (userinfo, suffix host, path embed).
- Treating `//evil` as relative; forgetting `///` and backslash dual-check.
- Echoing the raw query string into `Location` after a fuzzy match.
- Validating then decoding again (double encoding) so a second pass sees
  `//evil`.
- Fixing only HTTP `Location` while leaving meta refresh or
  `location.assign(searchParams.get('next'))` open.
- Trusting client-side-only checks (attacker navigates directly to the
  server redirect endpoint).
- Allowed host list built from request `Host` / `X-Forwarded-Host` without
  authenticating the host (pairs with host-header issues).
- Out of scope: OAuth AS `redirect_uri` registration policy (OAuth skill),
  SSRF server-side fetch, general XSS except scheme rejection at redirect
  sinks, and intentional public open redirect products with clear warnings.

Done when: no request string reaches a redirect sink except through an opaque
map, a local-only path gate, or a parse+exact-host allowlist that reconstructs
the URL; dual-check covers `\\`; CI probes show the bypass catalog fails while
legitimate local/partner targets succeed.

## Sources

- CWE-601 URL Redirection to Untrusted Site ('Open Redirect') —
  https://cwe.mitre.org/data/definitions/601.html
- OWASP Cheat Sheet: Unvalidated Redirects and Forwards —
  https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html
- OWASP: Open Redirect —
  https://owasp.org/www-community/attacks/open_redirect
- PortSwigger: DOM-based open redirection —
  https://portswigger.net/kb/issues/00500110_open-redirection-dom-based
- PortSwigger Research: URL Validation Bypass Cheat Sheet (2024) —
  https://portswigger.net/research/introducing-the-url-validation-bypass-cheat-sheet
- Microsoft Learn: Prevent open redirect attacks in ASP.NET Core —
  https://learn.microsoft.com/en-us/aspnet/core/security/preventing-open-redirects
- Django `url_has_allowed_host_and_scheme` (backslash dual-check; `///`) —
  https://github.com/django/django/blob/main/django/utils/http.py
- Sonar: Security Implications of URL Parsing Differentials —
  https://www.sonarsource.com/blog/security-implications-of-url-parsing-differentials/
- RFC 3986 Uniform Resource Identifier (URI): Generic Syntax —
  https://www.rfc-editor.org/rfc/rfc3986
- Local measurements, October 2026: the author's Python 3.13.5 lab
  (26/26, files not included); details in references.
