---
name: prevent-web-cache-poisoning-and-deception
description: "Stop shared HTTP caches and CDNs from storing the wrong page (poisoning) or storing personalized/authenticated content under a static-looking URL (deception / CWE-524, CWE-525): key every input that changes the output (unkeyed X-Forwarded-* / Host gadgets), avoid rewriting or normalizing only the cache key, make Cache-Control private/no-store authoritative over extension and directory cache rules, reject path-delimiter and normalization discrepancies between cache and origin, and verify with probes that a cache HIT never serves foreign users' pages or attacker-injected URLs — measured in a Python shared-cache lab (7/7) covering unkeyed-header poison, keyed-header fix, semicolon path deception, private/no-store and Content-Type armor, exact-path origin, and key-normalization collision."
metadata:
  version: "1.0.2"
  tags: "web-cache-poisoning, web-cache-deception, cache-poisoning, cache-deception, unkeyed-input, cache-key, vary, cache-control, private, no-store, path-confusion, path-delimiter, cdn, cloudflare, akamai, fastly, cwe-524, cwe-525, cpdos, x-forwarded-host, rfc-9111"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our app sits behind a CDN that stores objects for static extensions. A bounty showed /api/auth/session/x.css returning the same JSON as /api/auth/session and an edge HIT for a second unauthenticated client, and separately X-Forwarded-Host was reflected into script URLs on a public max-age page. Inventory the key and storeability rules, make personalized pages private/no-store with origin headers winning, key or strip every output-shaping header, align path parsing between edge and origin, and add regression probes for unkeyed-header poison and path-delimiter deception."
  resources: "references/cache-poisoning-deception-tables.md"
---

# Prevent Web Cache Poisoning and Deception

Use when designing, reviewing, or fixing any HTTP stack with a *shared* cache
in front of an origin: CDNs, reverse proxies, API gateways, Varnish/Nginx
proxy_cache, framework fragment caches, or multi-tenant edge workers. Also
when a scanner or bounty reports web cache poisoning, web cache deception
(WCD), unkeyed header reflection, path confusion into static-extension cache
rules, CPDoS (error pages stored under popular keys), or CWE-524 / CWE-525.
Inputs are the cache key components, which outputs vary by request
header/cookie/auth, how the edge decides cacheability (extensions, directories,
`Cache-Control`, status codes), and whether the origin and edge parse paths
the same way. Produce a key and cacheability inventory, hardening at origin
and edge, and probes that assert foreign users never receive another client's
output or an attacker-shaped URL.

This skill is about *which output is stored under which key* on a shared
HTTP cache. Look-aside Redis/Memcached staleness, leases, and stampedes are
`design-cache-invalidation`. Framing disagreement on reused connections
(CL.TE / TE.CL / H2 downgrade) is `prevent-http-request-smuggling` — desync
can *feed* a cache, but fixing framing alone does not fix unkeyed keys or
WCD path rules.

## Knowledge that changes decisions

- A shared cache fingerprints a request with a **cache key** (typically method,
  scheme, host, path, and sometimes a subset of the query) and stores one
  output per key. Request fields *not* in the key are **unkeyed**. If an
  unkeyed field changes the output or hop-critical headers, the first
  client's output is later served to everyone who shares that key. Kettle
  (*Practical Web Cache Poisoning*, 2018) shows this with reflected
  `X-Forwarded-Host` / `X-Host` / similar gadgets on Akamai, Cloudflare,
  Fastly, and others — including cases where `Cache-Control: no-cache` or
  `private` still got stored because the CDN ignored or overrode origin
  directives. Lab: unkeyed `X-Forwarded-Host` stores `evil.test` under
  `method+path|/home`; the next client without that header still gets `evil.test`
  (`HIT`). Keying that header forces a miss and a clean output.
- **`Vary`** (RFC 9111 §4.1) nominates request headers that must match for
  reuse. Many CDNs ignore or only partially honor `Vary`. Treating `Vary` as
  the only control is unsafe; put output-shaping inputs into the configured
  cache key, or strip them at the edge before they reach an origin that
  reflects them.
- **Do not rewrite only the key.** Kettle (*Web Cache Entanglement*, 2020):
  transforming the key (strip query, URL-decode, drop Host port, normalize
  dot-segments) while forwarding a different request creates collisions —
  e.g. nginx `$uri` decoding so `/%3f...` collides with `/?...`, or
  `/evil/../home` keyed as `/home` while the origin returns a 404 page that
  reflects the raw path. Prefer rewriting the *request* once, then keying
  the same bytes the origin saw (or key the raw target URI with no
  normalization). Lab: with key normalization on and origin without, poisoning
  `/evil/../home` makes a later `/home` request a `HIT` of `missing:...` instead of
  `HOME_OK`.
- **Web cache deception** is the dual failure: the origin maps a
  static-looking URL to a *dynamic / authenticated* handler, while the cache
  decides the output is static (extension, directory, or exact-file rule)
  and stores it. Omer Gil (2017) showed PayPal account pages cached via
  `/myaccount/home/attack.css` when the origin returned `home` for unknown
  suffixes and the edge cached by extension ignoring `Cache-Control`. Mirheidari
  et al. (USENIX Security 2020) found 16/295 Alexa Top-5K accounts in the first
  crawl vulnerable; path-confusion variants raised exploitability (follow-up
  340-site set). ChatGPT (Nagli, 2023): `/api/auth/session/test.css` returned
  the same session JSON as `/api/auth/session` and was cacheable — unauthenticated
  harvest of access tokens after a victim visit. Lab: origin treats `;` as a
  matrix delimiter so `/account;attack.css` ≡ `/account`; with extension rules
  and ignored privacy CC, attacker `HIT`s `SECRET_ALICE`.
- **Delimiter and normalization discrepancies** (Doyhenard, *Gotta cache 'em
  all*, 2024) generalize Gil: origin-only delimiters (`;` Spring matrix, `.`
  Rails format, `%00`, encoded newline after Nginx rewrite), decode-then-split
  vs split-then-decode, and who resolves `..` before cache rules vs route
  mapping enable *arbitrary* WCD/WCP against static-extension, static-directory,
  and static-file rules. Browser-sendable characters matter for deception
  (victim must click); poisoning can use non-browser-safe bytes via Repeater.
- **`Cache-Control: private` and `no-store`** (RFC 9111 §5.2.2.7 / §5.2.2.5)
  are the origin's primary signal that a shared cache MUST NOT store. They
  only help if the edge *respects origin cache control* and does not let
  extension/directory rules override them. Cloudflare documents that default
  caching is by **file extension, not MIME type**, and that Cache Deception
  Armor compares extension to `Content-Type` — and that origin/`Edge Cache TTL`
  rules can override that armor. Lab: with `respect_origin_cache_control`,
  `private, no-store` yields `MISS_BYPASS` and the attacker gets 401; Content-Type
  armor alone blocks storing `application/json` under `.css` even when CC is
  ignored.
- Authenticated requests: RFC 9111 §3.5 — a shared cache MUST NOT reuse a
  stored output for a request with `Authorization` unless an explicit shared-cache
  directive allows it (`public`, `s-maxage`, `must-revalidate`). Cookie-based
  sessions are not `Authorization`; many CDNs still cache outputs that carry `Set-Cookie`
  unless configured otherwise — RFC 9111 §7.3 warns `Set-Cookie`
  alone does not inhibit caching.
- **CPDoS** (Nguyen et al., CCS 2019): unkeyed headers that provoke an origin
  error (oversized header HHO, meta characters HMC, method-override HMO) can
  store an error page under a popular key. Heuristically cacheable statuses
  include 404/405/410/501 (RFC 9110). Prefer accurate 431 for oversized
  headers; emit `no-store` on errors; disable caching of non-allowlisted
  error statuses at the CDN.
- Smuggling / desync can poison caches as an *impact class* (see request
  smuggling skill). After framing is fixed, still inventory unkeyed inputs and
  WCD path rules — different mechanisms.
- Measured lab (Python 3.13 stdlib, the author's own, files not included):
  seven checks passed — unkeyed XFH poison + HIT, keyed XFH blocks poison, `;`
  path deception when CC ignored, `private,no-store` blocks deception,
  Content-Type armor blocks ext mismatch, exact-path origin blocks suffix
  account leak, key-normalization path collision poisons `/home`.

## Method

1. Inventory the shared caches. For each hop: product (CDN / Varnish / nginx /
   framework), default key fields, whether query strings are included, custom
   key components, whether `Vary` is honored, whether origin `Cache-Control`
   beats extension/directory/file rules, and hit/miss signal headers
   (`CF-Cache-Status`, `X-Cache`, `Age`, `X-Cache-Hits`).
2. Inventory output variance. List every header, cookie, auth artifact, and
   client hint that changes the output, `Location`, `Set-Cookie`, or CORS. Anything
   that changes the output and is unkeyed is a poison primitive; anything
   that selects personalized content under a cacheable rule is a deception
   primitive.
3. Fix poisoning structurally: strip untrusted forwarding headers at the edge
   unless the immediate hop is a trusted proxy that overwrites them; disable
   origin features that build absolute URLs from `X-Forwarded-*` / `X-Host`
   when unused; otherwise **add those fields to the cache key** (or use a CDN
   "cache key" / header allowlist). Prefer one normalized request seen by both
   key and origin — do not normalize only the key.
4. Fix deception structurally: for every personalized or authenticated
   page set `Cache-Control: private, no-store` (and avoid `public` /
   long `s-maxage`). Configure the CDN so origin cache control is
   authoritative over static-extension and static-directory rules. Enable
   vendor protections that require Content-Type to match the extension (e.g.
   Cloudflare Cache Deception Armor) without letting Edge TTL override them
   for dynamic routes. On the origin, reject unknown path suffixes and
   delimiter tails (`/account/foo.css`, `/account;foo.css`) with 404 instead
   of serving the parent handler — exact route match for sensitive JSON/HTML.
5. Align parsers: document which characters are delimiters at edge vs origin
   (`;`, `.`, `%00`, `#`, encoded `?`, backslash on IIS). Prefer identical
   decode and dot-segment policies, or disable caching for any path that
   still contains encoded delimiters / `..` after the edge's normalization.
6. Error and status discipline: do not cache 400/403/500 under content keys;
   use 431 for oversized headers; put `no-store` on error bodies; disable
   method-override headers unless required and never let them turn a cacheable
   safe method into a different method's error that is then stored.
7. Prove with the real chain (use unique cache-busters on exploratory
   requests so you do not poison production). Minimum probes: (1) unkeyed
   canary header/value reflected then replayed without it → must miss or omit
   canary; (2) authenticated sensitive path + static suffix / delimiter +
   second unauthenticated replay → must not HIT foreign content; (3) `private,
   no-store` page under `.css` / static directory rule → must bypass; (4)
   encoded `..` / delimiter matrix against homepage and a static asset key;
   (5) oversized / meta / method-override header → error must not replace a
   popular key. Record HIT/MISS headers.
8. Lock CDN and origin config tests in CI where possible; re-test after CDN
   rule, framework, or reverse-proxy upgrades (default extension lists and
   key normalization change).

## Failure modes

- Assuming "we only cache static files" while the origin still serves
  HTML/JSON for `/dynamic/file.css` or `/dynamic;file.css`.
- Emitting `Cache-Control: private` while the CDN is configured to ignore
  origin cache control or to override with Edge TTL / "cache everything".
- Trusting `Vary: Cookie` or `Vary: Authorization` on a CDN that does not
  implement `Vary` fully.
- Keying `X-Forwarded-Host` in one layer while a second internal cache keys
  only on path.
- Normalizing (decode, strip query, resolve `..`) in the cache key but
  forwarding the raw target to the origin (or the reverse).
- Fixing one static-extension rule and leaving static-directory or
  exact-file rules (`/robots.txt`, `/favicon.ico`) exploitable via
  delimiter + traversal.
- Treating Cookie session pages as safe because RFC language mentions
  `Authorization` only — still mark personalized bodies `private,
  no-store`.
- Closing a desync ticket and skipping unkeyed-header / WCD inventory
  (different bug class).
- Exploring on a live site without cache-busters and accidentally storing a
  poison payload on a popular key.

## References

Primary sources and measured tables:
`references/cache-poisoning-deception-tables.md` (RFC 9111 storage / Vary /
private / no-store, Kettle 2018/2020, Gil 2017, Doyhenard 2024, Mirheidari
USENIX 2020, Cloudflare cache behavior & Cache Deception Armor, CPDoS, ChatGPT
WCD 2023, local lab results).
