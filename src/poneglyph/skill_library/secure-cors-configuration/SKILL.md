---
name: secure-cors-configuration
description: "Configure Cross-Origin Resource Sharing so browsers expose cross-origin reads only to intended origins (CWE-942 / CORS misconfiguration): never reflect the Origin request header into Access-Control-Allow-Origin with Access-Control-Allow-Credentials; use an exact serialized-origin allowlist (scheme+host+port string equality, never suffix/prefix/regex/contains); never allow Origin null with credentials (sandboxed iframe); use ACAO * only for credential-free public resources; always emit Vary: Origin when the response depends on Origin (including rejects); require Access-Control-Allow-Private-Network for public-to-private fetches (PNA); prove with probes that attacker, null, suffix, and prefix Origins never get credentialed reads — measured in a Python lab (22/22) covering reflection, suffix/prefix/regex bypasses, null, wildcard+credentials refusal, allowlist accept/reject, Vary cache interaction, and PNA gate."
metadata:
  version: "1.0.3"
  tags: "cors, cross-origin-resource-sharing, access-control-allow-origin, acao, access-control-allow-credentials, acac, origin-header, reflected-origin, null-origin, vary-origin, private-network-access, pna, cwe-942, cwe-346, cors-misconfiguration, credentialed-cors, preflight, access-control-allow-private-network, fetch-cors-protocol, portswigger-cors, kettle-cors"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our API sets Access-Control-Allow-Origin from the request Origin and Access-Control-Allow-Credentials: true so the SPA on app.example.com can call it with cookies. A pen test read /api/me from evil.example and from a sandboxed iframe (Origin: null). Inventory every CORS-emitting route and middleware, replace reflection with an exact origin allowlist, ban null, set Vary: Origin on allow and deny, tighten PNA if the API is on a private network, and add regression probes for attacker/null/suffix/prefix Origins."
  resources: "references/cors-configuration-tables.md"
---

# Secure CORS Configuration

Use when designing, reviewing, or fixing any server or gateway that emits
`Access-Control-*` headers: API gateways, SPA backends, BFF layers,
CDN/edge rules that add CORS, reverse-proxy `add_header` blocks, and
framework middleware (`cors`, `flask-cors`, Spring `@CrossOrigin`,
ASP.NET CORS, nginx). Also when a scanner, bounty, or CodeQL finding
cites CORS misconfiguration, CWE-942, reflected Origin, null origin, or
missing `Vary: Origin`, or when someone proposes `Access-Control-Allow-Origin: *`
plus credentials as a "quick fix." Inputs are every route that returns
CORS headers, whether cookies / `Authorization` / client certs are used
cross-origin, the intended partner origins (scheme, host, port), shared
caches in front of the origin, and whether browsers on the public
Internet may call private/loopback targets (Private Network Access).
Produce an origin allowlist, credential policy per route class, Vary
rules, preflight settings, PNA posture, and probes that prove attacker
Origins never get a credentialed read.

CORS is a *browser* gate. It does not stop non-browser clients, curl, or
server-side fetches. Cross-site *state-changing* requests without reading
the response remain CSRF — see `prevent-cross-site-request-forgery`.
OAuth `redirect_uri` exact matching and open-redirector hygiene on
authorization-server hosts are `secure-oauth-authorization-flows`; this
skill owns response-header trust for cross-origin *reads*. Shared-cache keying and deception
are `prevent-web-cache-poisoning-and-deception`; here `Vary: Origin` is
the CORS-specific cache contract.

## Knowledge that changes decisions

- **CORS relaxes the Same-Origin Policy only when the server opts in.**
  The Fetch Living Standard CORS protocol defines `Access-Control-Allow-Origin`
  (ACAO), `Access-Control-Allow-Credentials` (ACAC), preflight
  (`OPTIONS` + `Access-Control-Request-*`), and expose/allow method/header
  lists. The browser compares ACAO to the request's Origin (or accepts
  `*` only when credentials mode is not `include`). Lab case 6/17/18:
  `ACAO: *` + credentials is refused; `*` without credentials allows a
  public read.
- **Reflecting Origin + ACAC is the dominant critical misconfiguration.**
  Fetch forbids `ACAO: *` with credentials, so developers echo the
  `Origin` request header. James Kettle (PortSwigger, 2016) showed that
  with `ACAC: true` any attacker site can read authenticated JSON
  (bitcoin exchange API keys). Lab case 1: reflected
  `https://evil.example` exposes the body to that origin. CodeQL
  `js/cors-misconfiguration-for-credentials` flags the same pattern
  (CWE-942 / CWE-346).
- **Exact allowlist, not substring / suffix / prefix / regex.** Kettle:
  `endsWith("advisor.com")` trusts `definitelynotadvisor.com`;
  `startsWith("https://btc.net")` trusts `https://btc.net.evil.net`.
  Unanchored regex / `search` for `example.com` trusts
  `https://evil.example.com.attacker.tld`. Lab cases 2–4 reproduce the
  bypasses; cases 10–11 show an exact frozenset blocks them. Match the
  *serialized origin* string (scheme + host + port, no path, host
  lowercased per Fetch/HTML) with set membership or equality — rebuild
  ACAO from the allowlist entry, do not echo raw input blindly after a
  fuzzy match.
- **Never trust `Origin: null` with credentials.** Spec and MDN: `null`
  is a valid origin-or-null. Sandboxed iframes (`sandbox` without
  `allow-same-origin`), some redirects, and `file://` produce it. Any
  attacker page can embed a sandboxed iframe. Kettle: Google Docs reader
  and a wallet trusted `null` + ACAC. CodeQL: null + credentials is
  never safe. Lab cases 5 and 9.
- **Always `Vary: Origin` when the response depends on Origin.** Fetch
  and HTTP caching: if ACAO is present only for some Origins, a cache
  that ignores variance can store a non-CORS (or reject) response and
  serve it to an allowed origin — or store a permissive response under
  the wrong key. expressjs/cors PR #403 and h3 PR #1456 set `Vary: Origin`
  even on reject. Lab cases 14–16. Cross-link the cache-poisoning skill
  when Origin also shapes body content.
- **Private Network Access (PNA / local-network access).** Public pages
  fetching private, loopback, or link-local targets need a successful
  preflight with `Access-Control-Allow-Private-Network: true` (WICG PNA;
  Chromium local-network access). Do not mint that header for arbitrary
  Origins; tie it to the same exact allowlist (or disable public→private
  entirely). Lab cases 19–20.
- **Credentials and wildcards on method/header lists.** With credentials,
  `Access-Control-Allow-Methods` / `Allow-Headers` / `Expose-Headers`
  cannot usefully be `*` (Fetch treats `*` as a literal for credentialed
  requests). Reflect the requested method/headers from an allowlist, or
  list them explicitly. Prefer cookie-less bearer tokens in
  `Authorization` plus tight ACAO over cookie credentialed CORS when
  the threat model allows (CSRF surface shrinks; CORS still required to
  read responses).
- **Measured lab (Python 3.13.5, the author's own, files not included):
  22/22** — reflect+ACAC, suffix/prefix/regex bypasses, null+ACAC,
  `*`+credentials refusal, allowlist accept/reject/null/port/case, Vary
  missing vs set, public `*`, PNA gate. All probes, a control sketch and the
  bypass list to test are in
  [the tables](references/cors-configuration-tables.md).

## Method

1. Inventory every place that sets `Access-Control-Allow-Origin` or
   enables CORS middleware: app code, API gateway, CDN rules, reverse
   proxy. Note whether cookies, client certs, or `Authorization` travel
   cross-origin (`credentials: include` / `withCredentials`).
2. Classify routes: (A) public, no credentials → `ACAO: *` or a broad
   allowlist, no ACAC; (B) partner SPA/BFF with credentials → exact
   allowlist + ACAC only for those origins; (C) same-site only → omit
   CORS (browser default blocks cross-origin reads).
3. Build the allowlist as full serialized origins
   (`https://app.example.com`, `https://app.example.com:8443`). Include
   every deployed SPA origin; exclude wildcards, `null`, and http for
   https APIs unless explicitly required.
4. Implement: if `Origin` is in the set, set `ACAO` to that allowlist
   string (not a mutated echo), `ACAC: true` only when needed, and
   always `Vary: Origin`. If not in the set, omit ACAO/ACAC but still
   send `Vary: Origin`. Reject `Origin: null` for credentialed routes.
5. Preflight: list concrete methods and headers; keep
   `Access-Control-Max-Age` modest; do not reflect arbitrary
   `Access-Control-Request-Headers`. For PNA, emit
   `Access-Control-Allow-Private-Network: true` only for allowlisted
   Origins calling intentionally exposed private targets — otherwise
   leave it unset.
6. Prefer architecture that reduces credentialed CORS: same-origin BFF
   proxy, or public APIs without cookies. CSRF tokens / SameSite still
   apply for cookie sessions (`prevent-cross-site-request-forgery`).
7. Prove with probes: send `Origin: https://evil.example`, `null`,
   suffix/prefix lookalikes, wrong port, and each allowlisted origin;
   assert only allowlisted origins receive ACAO+ACAC; assert `Vary:
   Origin` on both allow and deny; assert no ACAPN for anonymous public
   Origins. Lock probes in CI against the real middleware.

## Boundaries and failure modes

- Reflecting `Origin` because "browsers block `*` with credentials."
- `endsWith`, `startsWith`, `contains`, or unanchored regex on Origin.
- Allowing `null` "for local HTML files" or PDF viewers on credentialed
  APIs.
- Setting ACAO only on success paths and forgetting `Vary: Origin` on
  403/OPTIONS reject (shared cache serves ACAO-less body to friends).
- CDN / nginx `add_header` that attaches `ACAO: *` or a fixed partner
  origin to error pages inconsistently with the app.
- Treating CORS as CSRF defense (it is not) or as SSRF defense (it is
  not).
- Trusting a subdomain pattern while any customer/user-controlled
  subdomain exists (XSS on that subdomain steals credentialed API reads).
- Enabling PNA (`ACAPN: true`) globally so a public evil page can probe
  the user's LAN via the victim's browser.
- Out of scope: fixing XSS on an already-trusted origin (that origin's
  XSS inherits CORS trust); OAuth redirect URI validation; general
  cache key design beyond `Vary: Origin`.

Done when: every credentialed CORS route uses exact allowlist equality,
never reflects arbitrary Origin, never allows null, emits `Vary: Origin`
on allow and deny, PNA is explicit and allowlisted, and CI probes show
attacker/null/lookalike Origins fail while partner origins succeed
(lab shape: 22/22).

## Sources

- Fetch Standard — CORS protocol —
  https://fetch.spec.whatwg.org/#http-cors-protocol
- James Kettle / PortSwigger Research: Exploiting CORS misconfigurations
  for Bitcoins and bounties (2016) —
  https://portswigger.net/research/exploiting-cors-misconfigurations-for-bitcoins-and-bounties
- PortSwigger Web Security Academy: CORS —
  https://portswigger.net/web-security/cors
- MDN: Cross-Origin Resource Sharing (CORS) —
  https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS
- GitHub CodeQL: CORS misconfiguration for credentials transfer —
  https://codeql.github.com/codeql-query-help/javascript/js-cors-misconfiguration-for-credentials/
- CWE-942: Permissive Cross-domain Policy with Untrusted Domains —
  https://cwe.mitre.org/data/definitions/942.html
- WICG Private Network Access —
  https://wicg.github.io/private-network-access/
- expressjs/cors: Vary on origin reject (PR #403) —
  https://github.com/expressjs/cors/pull/403
- Local measurements, October 2026: the author's Python 3.13.5 lab
  (22/22, files not included); details in references.
