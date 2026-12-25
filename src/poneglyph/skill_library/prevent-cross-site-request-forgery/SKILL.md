---
name: prevent-cross-site-request-forgery
description: "Stop another site from making a logged-in user's browser change state in your app (CSRF, cross-origin request forgery, login CSRF) in cookie-authenticated web apps, form posts, JSON APIs and SPAs. Reject non-safe cross-origin browser requests with Sec-Fetch-Site plus an Origin-equals-Host fallback (Go 1.25 CrossOriginProtection, Laravel 13 PreventRequestForgery), keep every GET side-effect free, compare Origin by exact full-origin equality and never by prefix or substring, bind any double-submit token to the session with an HMAC and a __Host- cookie because cookie tossing from a sibling subdomain defeats naive and merely signed tokens, refuse text/plain and form bodies on JSON endpoints, treat SameSite as defense in depth rather than the fix, and keep bypass routes exact; proven with a header-matrix test and a cookie-tossing test."
metadata:
  version: "1.0.1"
  tags: "csrf, xsrf, cross-site-request-forgery, cross-origin-request-forgery, corf, cwe-352, confused-deputy, ambient-authority, cookie-authentication, session-cookie, state-changing-request, unsafe-method, safe-methods, get-side-effects, login-csrf, logout-csrf, csrf-token, anti-csrf-token, synchronizer-token, double-submit-cookie, signed-double-submit, hmac-csrf-token, session-bound-token, cookie-tossing, cookie-injection, token-fixation, cookie-prefix, __host-prefix, __secure-prefix, samesite, samesite-lax, samesite-strict, samesite-none, lax-by-default, lax-plus-post, schemeful-same-site, same-site-vs-same-origin, sibling-subdomain, subdomain-takeover, fetch-metadata, sec-fetch-site, sec-fetch-mode, origin-header, origin-null, referer-check, origin-allowlist, trusted-origins, host-header, x-forwarded-host, reverse-proxy-origin, crossoriginprotection, net-http-csrf, filippo-csrf, gorilla-csrf, preventrequestforgery, verifycsrftoken, laravel-csrf, django-csrf, csrf-trusted-origins, csrf-exempt, csrf-middleware, simple-request, cors-preflight, text-plain-csrf, json-csrf, content-type-check, custom-header-csrf, x-requested-with, method-override, _method, cors-credentials, client-side-csrf, breach-token-masking, hsts, owasp-csrf-cheat-sheet"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our app at app.example.com uses a session cookie (SameSite not set), a React SPA calling /api with fetch, a few classic HTML forms, a marketing blog on blog.example.com, and an Express double-submit csrf cookie scoped to .example.com. A pen test changed a user's email from another site via a text/plain form post to /api/profile, and the team wants to know whether SameSite=Lax is enough. Design the CSRF defense, fix the existing holes and add tests."
  resources: "references/csrf-tables.md"
  status: "verified"
  verified-by: "compared the current Go source and vulnerability reports, the gorilla and Fastify advisories, the OWASP cheat sheet, the Laravel 13 documentation and upgrade guide, the Chromium FAQ, Valsorda's article, Cookie Crumbles, the SameSite study and a 2026 study on Fetch Metadata, and repeated the token, Origin and text/plain JSON results"
  sources-checked: "2026-12-25"
  not-checked: "the Go results were compared with the Go source, not run again; the login CSRF paper was only checked for its existence and topic"
---

# Prevent Cross-Site Request Forgery

Use when building, reviewing or fixing any web app where the browser
authenticates automatically (session cookies, HTTP auth, client
certificates, or network position on an intranet or localhost) and some
request changes state: forms, JSON APIs called from a same-origin SPA,
GraphQL over HTTP, file uploads, logout and login endpoints, admin panels.
Also when a pen test or scanner reports CSRF, when someone proposes
"SameSite=Lax is enough", when choosing between tokens and Fetch Metadata,
when adding a cross-origin partner or SSO callback, or when a CSRF check
breaks behind a proxy. Inputs are how each client authenticates, the list of
state-changing routes with their methods and accepted content types, which
origins share the registrable domain (subdomains you do and do not
control), whether every origin is HTTPS with HSTS, the proxy chain, and the
framework and version. Produce the request-acceptance rule, the route
exemption list (exact paths with reasons), the cookie attributes, and a test
matrix that drives the real middleware.

## Knowledge that changes decisions

CSRF is a confused-deputy problem: the attacker cannot read the user's
cookies, but the browser attaches them to a request the attacker's page
starts. The defense therefore is not about authenticating harder, it is
about telling a request your own pages started from one another origin
started, and refusing the second when it changes state. The response does
not need to be readable for the attack to work, so CORS (which governs
reading responses) is not a CSRF control.

### Same site is not same origin

`https://app.example.com`, `https://blog.example.com` and
`http://app.example.com` count as the same site and are different origins.
SameSite cookies and the `same-site` value of `Sec-Fetch-Site` work at
site level, so a stored XSS on an old marketing blog, a subdomain takeover,
or user content hosted on a sibling subdomain counts as "same site". For
SameSite cookies Firefox and Safari ignore the scheme (HTTP equals HTTPS),
only Chrome compares it; and in every browser cookies can be written by
sibling subdomains with `Domain=.example.com` (cookie tossing). Only the
origin (scheme, host, port) is the trust boundary to defend.

### The browser now says where a request came from

`Sec-Fetch-Site` (`same-origin`, `same-site`, `cross-site`, `none`) is set
by the browser, cannot be set by page script, and has been sent by all
major browsers since 2023 (Safari 16.4). It is only sent to potentially
trustworthy targets (HTTPS and localhost), which is why a fallback exists.
Valsorda's algorithm, shipped as Go 1.25 `net/http.CrossOriginProtection`,
which the OWASP cheat sheet names for Go: allow GET, HEAD and OPTIONS;
allow an Origin that exactly equals a configured trusted origin; if
`Sec-Fetch-Site` is present allow only `same-origin` or `none`; if neither
header is present allow (not a modern browser, so not CSRF); otherwise
allow only when the Origin host including port equals the Host header.
Measured on Go 1.25.0 and 1.25.1: `same-site` from a sibling subdomain is
rejected, `Origin: null` is rejected, a port mismatch is rejected, a
request without either header is allowed, and a backend behind a proxy
that rewrites Host rejects legitimate old-browser requests until the public
origin is added as trusted. The one designed gap: old browsers without
Fetch Metadata can send an HTTP-to-HTTPS request whose Origin
`http://app.example.com` matches Host; HSTS closes it. OWASP is stricter
when no header shows the origin: missing headers are no proof of a
same-origin request, so block it or require a valid token, at least on
sensitive routes. A 2026 study (Bernardo et al.) confirms that such policies
stop CSRF, but found them on only 0.23% of the top one million sites.

Laravel 13 renamed `VerifyCsrfToken` to `PreventRequestForgery`; per its
docs it accepts `Sec-Fetch-Site: same-origin` and falls back to the session
token otherwise. Frameworks are converging on this design, so check the
version before assuming tokens are the mechanism in use.

### Tokens are sound only when the attacker cannot plant them

A synchronizer token stored server-side in the session and echoed in a
form field or header is robust. A double-submit token (cookie value equals
form value) is not a same-origin defense on its own: anyone who can write a
cookie for your host (sibling subdomain, plain-HTTP response on the same
host, a cookie-injection bug) can set the cookie and the field to the same
value. Signing the token does not help unless the signature covers the
session: the attacker logs in as himself, obtains a valid signed pair, and
tosses it into the victim's browser. Measured locally: naive and
signed-but-unbound double submit both accept the forged request; an HMAC
over session id plus random value rejects it. Cookie Crumbles (USENIX
Security 2023) found every one of 6 frameworks with double submit
vulnerable to this post-login token fixation, none using `__Host-`, 7 of 12
synchronizer implementations vulnerable to pre-login token fixation, and
Fastify's user-info binding bypassed when the info was predictable
(CVE-2023-27495). The `__Host-` prefix (Secure, no Domain, Path=/) stops
sibling hosts from writing the cookie; a session-bound HMAC makes any
planted value useless. Tokens in HTML bodies should be masked per response
against BREACH-style compression leaks, and must never travel in URLs.

### Origin checks fail on string matching and on missing headers

Origin is a full serialized origin, so the only correct comparison is
exact equality against `scheme://host[:port]`. Measured: `startswith`
accepts `https://example.com.attacker.test` and `https://example.com:8443`;
a substring check accepts `https://evilexample.com`, `http://example.com`
and `https://attacker.test/?example.com`; a host suffix check accepts
`evilexample.com` and plain HTTP. `Origin: null` comes from sandboxed
iframes, cross-origin redirects and `Referrer-Policy: no-referrer`, so an
attacker can produce it: never allowlist `null`. Real middleware has shipped
these bugs: gorilla/csrf ran its Referer check only when `r.URL.Scheme` was
`https`, which is never set on server requests in Go (CVE-2025-24358), and
its TrustedOrigins compared host only, so `http://` of a trusted host passed
(CVE-2025-47909, no fixed release; migrate). Go's `AddTrustedOrigin`
rejects a bare host and compares the full origin (measured: trusted
`https://partner.test` passes, `http://partner.test` gets 403).

### SameSite lowers exposure but has holes by design

`SameSite=Lax` withholds the cookie on cross-site subresource requests and
cross-site POST, but sends it on top-level GET navigations, so any GET that
changes state stays exploitable. It is site-scoped, so sibling subdomains
pass. Defaults are unreliable: Chromium treats cookies without the
attribute as Lax but lets them ride top-level cross-site POSTs for two
minutes after they are set (Lax+POST); Firefox and Safari do not default to
Lax at all (OWASP; Valsorda 2025), so set the attribute explicitly and do
not count on a default. Khodayari and Pellegrino (IEEE S&P 2022): 80.7% of
the Alexa top 500K set no SameSite policy and relied on defaults, Lax still
left request contexts open on Tumblr, Twitch, SoundCloud, Mailchimp and
Pixiv, developer mistakes bypassed stricter policies on IMDB, PayPal and
Meetup, and SSO identity providers could be abused as a same-site
springboard. Use `Lax` or `Strict` plus `__Host-` on the session cookie as a
second layer, not as the CSRF decision.

### "It's a JSON API" is not a defense

Browsers send cross-origin "simple" requests without preflight: methods
GET, HEAD, POST with content types `application/x-www-form-urlencoded`,
`multipart/form-data` or `text/plain`. An HTML form with
`enctype="text/plain"` sends `name=value`; with name
`{"to":"attacker","amount":1000,"pad":"` and value `"}` the body is valid
JSON (measured with `json.loads`). An API that parses JSON regardless of
Content-Type accepts it; one that requires `application/json` returns 415.
Requiring a custom header (for example `X-Requested-With` or a token
header) forces a preflight, which works only while CORS does not reflect
arbitrary origins with credentials. Method-override parameters
(`_method=DELETE`) turn a simple POST into PUT or DELETE, so "only DELETE
can delete" is false when the router honors overrides.

### Bypass routes widen silently

Every scheme needs exceptions (SSO and payment callbacks that arrive as
cross-site POSTs, webhooks). Those are where bugs hide. Go 1.25.0's
`AddInsecureBypassPattern("/hello/")` also exempted a POST to `/hello`,
because the internal ServeMux reported the redirect target as a match while
the original path went to a different handler (CVE-2025-47910, fixed in
1.25.1; reproduced: 200 on 1.25.0, 403 on 1.25.1). Exempt exact paths and
methods, protect them by their own mechanism (signature, `state`
parameter, one-time code), and test the neighbours of every exempt path.

### Login and logout are state changes too

Login CSRF (Barth, Jackson and Mitchell, CCS 2008) signs the victim into
the attacker's account, so what they then type (card numbers, searches,
uploaded documents) lands in the attacker's account. Protect the login form
with the same request rule or a pre-session token, and issue a new session
on login so a pre-session value cannot become a fixed session. OAuth
callbacks need `state` bound to the browser session (see
secure-oauth-authorization-flows).

## Method

1. Decide whether CSRF applies per client. Requests authenticated only by
   an `Authorization` header that page script must set (bearer tokens not
   stored in cookies) are not forgeable cross-site. Anything authenticated
   by cookies, HTTP auth, client certificates or network position is in
   scope, including localhost and intranet admin tools.
2. Inventory state-changing routes: method, content types accepted, and
   whether any GET or HEAD has side effects (logout, unsubscribe, "confirm",
   toggles, cache purges). Move side effects off safe methods first; no
   CSRF mechanism protects a state-changing GET under Lax.
3. Put one request rule in middleware in front of every route, not per
   handler: reject non-safe methods whose `Sec-Fetch-Site` is present and
   not `same-origin` or `none`; with no `Sec-Fetch-Site`, reject when
   Origin is present and does not exactly equal a trusted origin or match
   Host; allow when neither header is present, except on sensitive routes,
   where a request without both headers needs a valid token. Prefer the framework's
   implementation (Go 1.25.1+ `CrossOriginProtection`, `filippo.io/csrf`
   for older Go, the current framework middleware) over a hand-written one.
   Treat `same-site` as untrusted unless every sibling host is fully under
   your control and you accept their XSS as yours.
4. Configure origins as full origins (`https://app.example.com`). Behind a
   proxy, configure the public origin explicitly or trust
   `X-Forwarded-Host` only from a proxy that overwrites it. Serve every
   origin over HTTPS with HSTS so Fetch Metadata is always sent.
5. Add a token only where the header rule is not enough (old browsers you
   must support, plain-HTTP origins, `same-site` traffic you cannot trust):
   a synchronizer token in the session, or a double-submit token that is an
   HMAC over the session id and a random value, carried in a `__Host-`
   cookie and echoed in a header or form field, masked in HTML, compared in
   constant time, rotated on login.
6. Make JSON endpoints refuse simple content types (415 for anything but
   `application/json`), disable method override or apply the rule after
   override, and keep CORS from reflecting arbitrary origins with
   credentials.
7. Set the session cookie `Secure; HttpOnly; SameSite=Lax` (or `Strict`
   where cross-site links into the app are not needed) with the `__Host-`
   prefix and no `Domain`. This is the second layer.
8. List exemptions as exact path and method pairs, each with the mechanism
   that protects it instead, and review the list in code review.
9. Prove it against the real middleware with a header matrix (method x
   `Sec-Fetch-Site` x Origin x Host, including `null`, port, scheme, prefix
   and suffix look-alikes, missing headers, proxy Host), a cookie-tossing
   test (plant an attacker-obtained token pair, expect rejection), a
   text/plain JSON body test, a method-override test, and neighbour paths of
   every exemption (trailing slash, `..`, case). Run in log-only mode in
   production first and review would-be rejections before enforcing.

## Boundaries and failure modes

- "We set SameSite=Lax, so CSRF is solved": state-changing GETs, sibling
  subdomains, the Chromium two-minute Lax+POST window for cookies without
  the attribute, browsers without Lax-by-default, and SSO springboards
  remain.
- Naive or merely signed double-submit cookies, or a CSRF cookie scoped
  to `.example.com`: cookie tossing plants a valid pair.
- Origin compared with `startswith`, `in`, a regex without anchors, a host
  suffix, or host without scheme; `null` allowlisted; Referer checked only
  "when HTTPS" using a field the server never fills.
- Treating a missing Origin on a non-safe request from a modern browser as
  same-origin when `Sec-Fetch-Site` is also absent and the target is plain
  HTTP: fix by serving HTTPS, or add a token.
- Parsing JSON regardless of Content-Type, accepting form bodies on JSON
  routes, or honoring `_method` before the CSRF check.
- CORS that reflects any Origin with `Access-Control-Allow-Credentials:
  true`, or a subdomain regex in the allowlist: custom-header defenses
  collapse.
- Broad or prefix-based exemptions ("`/api/`", "`/webhooks`"), or
  exemptions that match after path cleaning but route elsewhere.
- Per-handler checks: the one handler that forgot it is the vulnerability.
- XSS on your origin defeats every CSRF defense, because the request then
  really is same-origin; see prevent-cross-site-scripting. Client-side CSRF
  (your own script builds a request from URL or postMessage input) also
  passes, because your page attaches the token itself.
- Out of scope: reading cross-origin responses (CORS, XS-Leaks),
  clickjacking (`frame-ancestors`), DNS rebinding against local services
  (Private Network Access), webhook signatures
  (deliver-and-verify-webhooks), GraphQL-specific request classes
  (harden-graphql-apis), and authorization of the action itself
  (enforce-object-level-authorization).

## Sources

- Valsorda: "Cross-Site Request Forgery", words.filippo.io, 13 Aug 2025
  (same site vs same origin, token analysis, the Fetch Metadata algorithm);
  Go proposal golang/go#73626 and `src/net/http/csrf.go` (Go 1.25).
- Go vulnerability reports GO-2025-3955 / CVE-2025-47910 (bypass pattern
  redirect match, fixed in 1.25.1, issue golang/go#75054), GO-2025-3884 /
  CVE-2025-47909 (gorilla/csrf TrustedOrigins ignore scheme), and
  GHSA-rq77-p4h8-4crw / CVE-2025-24358 (gorilla/csrf Referer check never
  ran).
- Squarcina, Adão, Veronese, Maffei: "Cookie Crumbles: Breaking and Fixing
  Web Session Integrity", USENIX Security 2023 (13 frameworks, 9
  vulnerable, 12 CVEs; CVE-2023-27495 Fastify); artifact SecPriv/cookiecrumbles.
- Khodayari, Pellegrino: "The State of the SameSite: Studying the Usage,
  Effectiveness, and Adequacy of SameSite Cookies", IEEE S&P 2022.
- Barth, Jackson, Mitchell: "Robust Defenses for Cross-Site Request
  Forgery", ACM CCS 2008 (login CSRF, Origin header proposal).
- OWASP Cross-Site Request Forgery Prevention Cheat Sheet (Fetch Metadata
  policy, signed double submit, simple content types, `null` origins,
  `__Host-` prefix, client-side CSRF).
- Chromium SameSite FAQ (Lax by default, two-minute Lax+POST exception for
  cookies without an explicit attribute).
- Laravel 13.x CSRF documentation (`PreventRequestForgery`, Sec-Fetch-Site
  first, token fallback); found via an X post, checked against the docs.
- W3C Fetch Metadata Request Headers.
- Bernardo et al.: "Fetch Me If You Can: A Comprehensive Analysis of Fetch
  Metadata", https://arxiv.org/abs/2610.15541 (October 2026; adoption, comparison
  with SameSite and Origin checks).
- Local measurements, October 2026, see the [tables](references/csrf-tables.md).
- GitHub skill file reviewed as comparison (ersinkoc/security-check
  sc-csrf SKILL.md): a keyword-grep checklist; it lists SameSite=Lax and
  "GraphQL requires application/json" as reasons to downgrade findings,
  both of which the measurements above contradict, and has no cookie
  tossing, Origin comparison or Fetch Metadata content.
