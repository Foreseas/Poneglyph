---
name: prevent-clickjacking
description: "Prevent clickjacking and UI-redress attacks: choose and deploy CSP frame-ancestors and X-Frame-Options correctly, find the pages and responses that still frame, and protect high-risk actions that framing headers cannot cover. Covers the HTML and CSP3 processing model (header only, no meta, no default-src fallback, every ancestor checked, enforced frame-ancestors overrides XFO, Report-Only does not, ALLOW-FROM ignored, conflicting XFO values block), wildcard and scheme-source traps, sandboxed opaque ancestors, nginx add_header inheritance and non-2xx gaps, framework defaults (Django, Spring Security, Rails, Helmet, ASP.NET Core antiforgery), why frame busters fail (sandbox, double framing), SameSite limits for same-site siblings, DoubleClickjacking across windows, Intersection Observer v2 for embeddable widgets, DOM-based extension clickjacking, and Fetch Metadata Sec-Fetch-Dest checks. Chrome lab 31/31."
metadata:
  version: "1.0.2"
  tags: "clickjacking, ui-redressing, frame-ancestors, x-frame-options, csp-frame-ancestors, xfo-deny, xfo-sameorigin, allow-from, framing-protection, iframe-embedding, frame-busting, iframe-sandbox, doubleclickjacking, double-click, oauth-consent-clickjacking, intersection-observer-v2, trackvisibility, extension-clickjacking, password-manager-autofill, samesite-iframe, sec-fetch-dest, fetch-metadata, nginx-add-header, helmet, django-xframeoptionsmiddleware, spring-security-headers, cwe-1021, wstg-clnt-09"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "A pentest says our account settings, OAuth consent and payment confirmation pages can be framed by any site. We set X-Frame-Options ALLOW-FROM for one partner portal and a meta CSP tag, nginx only adds headers on some locations, and our support widget must stay embeddable on customer sites. Decide the right frame-ancestors policy per route, roll it out without breaking the partner and widget, cover error pages, and protect the consent and payment buttons against DoubleClickjacking."
  resources: "references/clickjacking-tables.md"
---

# Prevent clickjacking

Use when a page with state-changing or sensitive UI can be loaded inside
another site's `<iframe>`, `<frame>`, `<object>` or `<embed>`; when a scanner
or bounty reports "missing X-Frame-Options / frame-ancestors"; when a product
needs to be embeddable by partners or customers; or when consent, payment,
delete and security-setting screens must resist UI redress. Inputs are the
response headers per route (including error pages and redirects), the
proxy/CDN/framework that sets them, the list of origins that legitimately
embed each route, and which actions are high risk. Output is a per-route
framing policy, the header configuration that actually reaches browsers, extra
controls for actions framing headers cannot protect, and tests that fail if
framing protection regresses.

**Cross-skill ownership.** Token, Origin and SameSite defenses against forged
requests are `prevent-cross-site-request-forgery` (CSRF tokens do *not* stop
clickjacking: the framed page sends the real token). Script-injection CSP
(`script-src`, nonces) is `prevent-cross-site-scripting`. Cookie attributes
and `__Host-` scoping are `secure-session-management`. Subdomains that an
attacker can claim and then use as an allowed ancestor are
`prevent-subdomain-takeover`. OAuth consent semantics are
`secure-oauth-authorization-flows`. This skill owns *who may render the page
as a subframe* and *how a user's click is protected when it may not be theirs*.

## Knowledge that changes decisions

- **Mechanism.** The attacker loads the target page in a frame, makes it
  transparent or positions it under a decoy (`opacity`, `z-index`, cropping
  with a small frame), and lures the click (CWE-1021, OWASP WSTG-CLNT-09,
  PortSwigger). The browser sends the user's real cookies and the page's
  real CSRF token, so server-side request checks see a legitimate request.
  Variants: prefilled forms via GET parameters, multi-step sequences,
  clickjacking as a carrier for DOM XSS, and drag-and-drop or keystroke
  capture.

- **`frame-ancestors` is the primary control.** CSP3 defines
  `frame-ancestors 'none' | 'self' | <host-source> | <scheme-source>` for
  frame, iframe, object and embed. Facts verified in the spec and the lab:
  it is *ignored in `<meta>`* (header only); it does *not* fall back to
  `default-src` (`default-src 'none'` alone leaves the page frameable); it
  checks *every* ancestor up to the top, so a nested chain
  `evil > yours > yours` is blocked by `'self'`; with several CSP headers
  every enforced policy must allow the load (strictest wins); and when any
  *enforced* policy contains `frame-ancestors`, browsers ignore
  `X-Frame-Options` entirely. `Content-Security-Policy-Report-Only` with
  `frame-ancestors` only reports: it neither blocks nor overrides XFO, so it
  is safe for a rollout alongside an existing XFO.

- **`X-Frame-Options` is the legacy fallback with sharp edges.** Only `DENY`
  and `SAMEORIGIN` are valid (HTML Standard; RFC 7034 is informational).
  `ALLOW-FROM` is ignored by modern browsers and the page becomes frameable
  *from anywhere*: a fail-open, not a partial allowlist. Modern
  `SAMEORIGIN` checks every ancestor's origin, not only the top. Multiple
  values (`SAMEORIGIN, DENY` or two headers) containing any valid token
  block all framing; multiple invalid tokens are treated as absent. A
  `<meta http-equiv="X-Frame-Options">` does nothing. XFO cannot express
  "self plus partner": use `frame-ancestors` for any allowlist.

- **Source-expression traps.** `https:` or `*` as an ancestor allows any
  site. `https://*.example.com` matches subdomains but not the apex, and
  every subdomain becomes a trusted embedder (a taken-over or user-content
  subdomain breaks the policy). Ports and schemes must match the embedder.
  A sandboxed frame without `allow-same-origin` has an opaque origin and
  never matches `'self'`, so your own sandboxed preview frames cannot embed
  a `'self'` page (lab 24-25).

- **Coverage gaps are where real findings live.** Headers set only on the
  HTML route but not on login, settings, OAuth `authorize`, error pages, or
  API-rendered HTML; nginx `add_header` inheritance (a location with any
  `add_header` drops all server-level `add_header` lines unless
  `add_header_inherit merge`, nginx 1.29.3+, is used) and missing `always`
  (without it the header is skipped on 4xx/5xx); CDN or proxy header
  rewriting; SPA hosting that serves `index.html` from a bucket without
  headers; and framework exemptions (`@xframe_options_exempt`,
  `SuppressXFrameOptionsHeader`) copied to sensitive views.

- **Framework defaults differ.** Django `XFrameOptionsMiddleware` sets
  `DENY` (in the default `startproject` settings) and only if no XFO is
  already present. Spring Security adds `X-Frame-Options: DENY` by default.
  Rails default headers include `X-Frame-Options: SAMEORIGIN`. Helmet sets
  `frame-ancestors 'self'` in its default CSP plus `X-Frame-Options:
  SAMEORIGIN`, and does not support `ALLOW-FROM`. ASP.NET Core antiforgery
  emits `SAMEORIGIN` unless `SuppressXFrameOptionsHeader` is true. None of
  these default to an allowlist; embedding requirements are an explicit
  per-route override.

- **Frame busters are not a control.** `if (top != self) top.location = ...`
  is defeated by `sandbox="allow-scripts allow-forms"` (no
  `allow-top-navigation`), double framing, `onbeforeunload` and 204 flushing
  (Rydstedt et al. 2010, OWASP). Chrome also blocks cross-origin top
  navigation from a frame without user activation (lab 29). Use OWASP's
  hide-then-reveal style snippet only for legacy clients, never instead of
  headers.

- **SameSite reduces impact, it does not block framing.** `SameSite=Lax` or
  `Strict` cookies are withheld from cross-site iframes, so a cross-site
  frame is often unauthenticated (lab 26). A same-site sibling such as
  `user-content.example.com` *does* receive them (lab 27), and pages that
  need no login (signup, consent with a pre-authenticated SSO, or
  `SameSite=None` embeds) remain exploitable. Keep `frame-ancestors`.

- **DoubleClickjacking bypasses all framing controls.** Yibelo (2024): a
  popup asks for a double-click, navigates `window.opener` to the target
  (OAuth consent, account linking, payment confirm), and closes itself on
  `mousedown`; the second click lands on the real top-level page. XFO,
  `frame-ancestors` and SameSite do not apply because nothing is framed.
  OWASP's guidance: server-enforced transaction authorization for high-risk
  actions (re-auth, typed confirmation, out-of-band approval), plus the
  supplementary mitigation of rendering sensitive buttons disabled until a
  genuine prior interaction with the page (pointer move, key press, focus),
  tested for keyboard, touch and assistive technology.

- **Widgets that must be embeddable need click validation.** For like/pay/
  follow buttons or support widgets framed by arbitrary sites,
  `frame-ancestors` cannot help. Intersection Observer v2
  (`trackVisibility: true`, `delay >= 100`) reports `isVisible` only when the
  element is unoccluded with opacity 1, no filter and no non-trivial
  transform (lab 30-31); accept clicks only after the target has been
  visible for a minimum time (web.dev uses 800 ms). False negatives are
  allowed, false positives are not; feature-detect and keep server-side
  limits. Keep widget actions low impact or confirm them in a top-level
  window.

- **Extension UI is a new target.** Tóth (DEF CON 33, 2025) showed DOM-based
  extension clickjacking: a page hides password-manager autofill UI injected
  into its DOM and harvests credentials, cards or TOTP with one click; 11 of
  11 tested managers were vulnerable by default. Site headers cannot fix
  this; it matters when reviewing your own extension's injected UI (prefer
  shadow DOM plus visibility checks, or browser-native popups) and when
  explaining residual risk.

- **Fetch Metadata adds a server-side signal.** Browsers send
  `Sec-Fetch-Dest: iframe|frame|object|embed` and `Sec-Fetch-Site`. A
  Resource Isolation Policy can refuse cross-site `object`/`embed`
  navigations and, for sensitive routes, cross-site `iframe` requests too,
  with `Vary: Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site`. Treat it as
  defense in depth and logging; older clients omit the headers.

## Method

1. Inventory routes that render HTML or other navigable content (PDF, SVG,
   HTML error pages, OAuth/SSO endpoints, admin panels, embedded widgets).
   For each, record who must legitimately embed it: nobody, same origin, or
   named partner origins.
2. Pick the policy per route: default `frame-ancestors 'none'`; `'self'`
   where your own app frames it; explicit `https://partner.example` origins
   where a partner embeds it. Avoid `*`, `https:`, and subdomain wildcards
   that include user-content or claimable hosts.
3. Send both headers for broad coverage: `Content-Security-Policy:
   frame-ancestors ...` plus `X-Frame-Options: DENY` or `SAMEORIGIN` for old
   clients (modern browsers ignore XFO when frame-ancestors is enforced, so
   the two need not match for partner routes). Never send `ALLOW-FROM`.
   Delete any `<meta>` attempts.
4. Set the headers at one layer that sees every response (framework
   middleware or the edge), and verify the exact bytes: use `always` in
   nginx, check `add_header` inheritance per `location`, check CDN response
   header policies, and test 3xx, 4xx and 5xx pages.
5. Roll out allowlists with `Content-Security-Policy-Report-Only:
   frame-ancestors ...; report-to ...` while existing XFO keeps protecting,
   then enforce. Watch reports for unexpected embedders before blocking.
6. For high-risk actions that must survive DoubleClickjacking and same-site
   attackers (OAuth consent, payout, email/password/MFA change, delete,
   role grant): require server-side transaction authorization and consider
   disabled-until-interaction buttons; for embeddable widgets add
   Intersection Observer v2 click validation and rate limits.
7. Add regression tests: an HTTP test per route class that asserts the
   policy header; a browser test (Playwright or similar) that frames a
   sensitive page from a foreign origin and expects a blocked frame; and a
   scanner check in CI for routes that lost the header.

## Testing notes (authorized targets only)

Request each sensitive page with `curl -sD- -o /dev/null URL` and with a
non-existent path to see error-page headers; check both `-H 'Accept:
text/html'` and API paths that render HTML. Build a minimal PoC page
`<iframe src="https://target/settings" style="opacity:.3">` from a foreign
origin, and include the same page nested and sandboxed. Burp Clickbandit
generates overlays. A finding needs a frameable page *with a meaningful
action available to the framed session* (cookies sent, or an unauthenticated
action that matters); a frameable static marketing page is usually
informational. Note whether cookies are `SameSite=None` and whether a
same-site sibling can host the attacker page.

## Boundaries and failure modes

Typical failures: `ALLOW-FROM` fail-open; meta-tag policies; relying on
`default-src`; headers only on 200 responses; a `location` block silently
dropping server headers; Report-Only mistaken for enforcement; `https:` or
`*.example.com` ancestors including user-content hosts; framework exempt
decorators on sensitive views; frame-buster JavaScript as the only control;
assuming SameSite or CSRF tokens prevent clickjacking; and ignoring
DoubleClickjacking on consent and payment screens. Out of scope: XSS-driven
UI changes on your own origin, phishing pages that merely imitate your UI,
and browser bugs that ignore the headers.

Completion means every sensitive route returns an enforced
`frame-ancestors` policy (plus XFO fallback) on all status codes, allowlists
name exact origins, legitimate embedders were confirmed via Report-Only,
high-risk actions require server-side authorization beyond a single click,
embeddable widgets validate visibility, and automated tests fail when a
sensitive page becomes frameable.

Read [the reference tables](references/clickjacking-tables.md) for the
header decision matrix, XFO multi-value outcomes, framework and server
configuration snippets, attack-variant to control map, and lab results.

## Sources

- OWASP Clickjacking Defense Cheat Sheet (frame-ancestors, XFO limits,
  SameSite, DoubleClickjacking, frame-buster failures) -
  https://cheatsheetseries.owasp.org/cheatsheets/Clickjacking_Defense_Cheat_Sheet.html
- W3C Content Security Policy Level 3, `frame-ancestors` (meta ignored,
  ancestor walk, relation to XFO) -
  https://w3c.github.io/webappsec-csp/#directive-frame-ancestors
- WHATWG HTML Standard, The `X-Frame-Options` header (processing model and
  multi-value table) -
  https://html.spec.whatwg.org/multipage/speculative-loading.html#the-x-frame-options-header
- MDN, CSP `frame-ancestors` (no default-src fallback, all ancestors) -
  https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors
- RFC 7034, HTTP Header Field X-Frame-Options (informational) -
  https://www.rfc-editor.org/rfc/rfc7034
- PortSwigger Web Security Academy, Clickjacking (prefilled forms, DOM XSS
  carrier, multistep, sandbox vs frame busters) -
  https://portswigger.net/web-security/clickjacking
- OWASP WSTG-CLNT-09 Testing for Clickjacking -
  https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/11-Client-side_Testing/09-Testing_for_Clickjacking
- MITRE CWE-1021 Improper Restriction of Rendered UI Layers or Frames -
  https://cwe.mitre.org/data/definitions/1021.html
- Rydstedt, Bursztein, Boneh, Jackson, Busting Frame Busting (2010) -
  https://seclab.stanford.edu/websec/framebusting/framebust.pdf
- Paulos Yibelo, DoubleClickjacking: A New Era of UI Redressing (2024) -
  https://www.evil.blog/2024/12/doubleclickjacking-what.html
- Marek Tóth, DOM-based Extension Clickjacking (DEF CON 33, 2025) -
  https://marektoth.com/blog/dom-based-extension-clickjacking/
- web.dev, Intersection Observer v2 (isVisible, trackVisibility, delay) -
  https://web.dev/articles/intersectionobserver-v2
- web.dev, Fetch Metadata Resource Isolation Policy (Sec-Fetch-Dest, Vary) -
  https://web.dev/articles/fetch-metadata
- nginx `ngx_http_headers_module` (`add_header` inheritance, `always`,
  `add_header_inherit`) -
  https://nginx.org/en/docs/http/ngx_http_headers_module.html
- Framework docs: Django clickjacking protection
  (https://docs.djangoproject.com/en/stable/ref/clickjacking/), Spring
  Security default headers
  (https://docs.spring.io/spring-security/reference/features/exploits/headers.html),
  Helmet README (https://github.com/helmetjs/helmet), Rails
  `action_dispatch.default_headers`, ASP.NET Core `AntiforgeryOptions`
