# Web cache poisoning and deception tables

## Lab results (shared-cache model)

Toy shared cache + origin pairs. Status is the cache's decision on that request.

| # | Scenario | Config | Result |
| --- | --- | --- | --- |
| 1 | Unkeyed `X-Forwarded-Host: evil.test` on `GET /home` | key = method+path only; origin reflects XFH into script URL; `Cache-Control: public, max-age=60` | First request `MISS_STORE`; second client without XFH gets `HIT` body containing `evil.test` |
| 2 | Same as (1) but `x-forwarded-host` keyed | key includes XFH | Second client `MISS_STORE`; body uses `victim.test`, no `evil.test` |
| 3 | Path deception `/account;attack.css` | Origin maps before `;` to `/account` (matrix-style); CDN caches by static extension and **ignores** origin privacy CC | Victim store with `SECRET_ALICE`; unauthenticated attacker `HIT`s secret |
| 4 | Same path with origin `Cache-Control: private, no-store` and edge respects origin CC | extension rules on, respect CC | Both requests `MISS_BYPASS`; attacker gets 401, no secret |
| 5 | Content-Type armor | CC ignored, but refuse store when path ends `.css` and `Content-Type` is `application/json` | Victim `MISS_BYPASS`; attacker 401 |
| 6 | Exact-path origin | Only path `== /account` returns account JSON | `/account/attack.css` → 404; no secret for victim or attacker |
| 7 | Key normalization collision | Cache resolves `..` in key; origin does not and reflects raw path on 404 | Poison `GET /evil/../home` stores `missing:...`; `GET /home` → `HIT` of poison, not `HOME_OK` |

Lab: the author's own script (Python 3.13.5, not part of this library) — `all_checks=7 passed=7`.

## Poisoning vs deception vs neighboring skills

| Class | What goes wrong | Typical fix locus |
| --- | --- | --- |
| Web cache **poisoning** | Unkeyed / collided key stores attacker-shaped response for a popular key | Key completeness; strip gadgets; no key-only rewrite |
| Web cache **deception** | Cache stores victim-personalized response under attacker-chosen static-looking URL | Origin `private, no-store` authoritative; exact routes; CT↔ext armor |
| CPDoS | Unkeyed input provokes cacheable error under popular key | Error `no-store`; status allowlists; 431 for oversized headers |
| App look-aside staleness | Redis/Memcached serves old entity after write | `design-cache-invalidation` |
| HTTP request smuggling | Front/back disagree on framing; leftover prefixes next request (may feed a cache) | `prevent-http-request-smuggling` |

## RFC 9111 anchors (caching)

| Clause | Requirement (paraphrase) | Defensive takeaway |
| --- | --- | --- |
| §3 | MUST NOT store if `no-store` present; shared cache MUST NOT store unqualified `private`; shared cache restrictions around `Authorization` | Emit `private` / `no-store` on personalized responses; confirm CDN honors them |
| §3.5 | Shared cache MUST NOT reuse response to `Authorization` request unless `public` / `s-maxage` / `must-revalidate` | Cookie sessions need explicit privacy CC anyway |
| §4.1 | With `Vary`, reuse only when nominated request headers match | Useful but CDN support varies — still put shaping inputs in the configured key |
| §5.2.2.5 | `no-store`: MUST NOT store request or response | Strongest origin signal for sensitive JSON/HTML |
| §5.2.2.7 | `private`: shared cache MUST NOT store (unqualified) | Use for per-user pages even if briefly reusable in a private browser cache |
| §7.1 | Cache poisoning via implementation flaws / parser differences | Align with smuggling controls when desync feeds caches |
| §7.3 | `Set-Cookie` does **not** inhibit caching | Never rely on Set-Cookie alone |

Heuristically cacheable statuses (RFC 9110): include 200, 301, 404, 405, 410, 501 — error pages can stick without explicit freshness if the cache applies heuristics or CDN defaults.

## Unkeyed input patterns (poisoning)

| Input (often unkeyed) | Example gadget | Notes |
| --- | --- | --- |
| `X-Forwarded-Host` / `X-Host` / `X-Forwarded-Server` | Absolute script / asset / OG / redirect URLs | Classic Kettle 2018 case studies |
| `X-Forwarded-Scheme` + host family | Force redirect to attacker | Often needs chaining |
| `X-Original-URL` / path-override headers | Internal route confusion | Also SSRF/ACL adjacent |
| Fat GET / duplicate query params | Param in body or duplicate unkeyed | Entanglement / Fat GET |
| `X-HTTP-Method-Override` | Turn GET into other method → error page | CPDoS HMO |
| Oversized / meta-character headers | Origin 400 cached | CPDoS HHO / HMC |

## Path confusion patterns (deception / key collision)

| Discrepancy | Example | Who must agree |
| --- | --- | --- |
| Origin delimiter, cache not | `/account;foo.css` → origin `/account`, cache key keeps full path + `.css` rule | Spring matrix `;`, Rails `.format`, `%00`, Nginx rewrite `%0a` |
| Static directory + traversal | `/account/..%2fstatic/x` vs `/static/..%2faccount` | Who normalizes before rule vs route |
| Key normalization only | Encoded `?` / `..` collide with clean URL | Prefer identical bytes in key and upstream request |
| Exact-file rules | `/account/..%2frobots.txt` | Default CDN robots/favicon rules |

## Control sketch

| Situation | Prefer | Also |
| --- | --- | --- |
| HTML app + CDN default extension cache | Origin `private, no-store` on all authenticated/personalized responses; CDN "respect origin CC" | Exact route match; Cache Deception Armor or CT↔ext checks |
| API JSON behind CDN | Default **do not cache**; never use static-extension rules for `/api/*` | Separate static hostname/path prefix with no auth cookies |
| Absolute URLs from forwarding headers | Edge overwrites/strips; origin trusts only the edge's verified hop | Key those headers if reflection remains |
| Multi-CDN / multi-proxy | Same key policy and normalization at every shared layer | Re-probe after each provider change |
| After a smuggling fix | Re-run unkeyed + WCD probes | Different mechanism |

## Measured field notes

| Source | Figure / claim |
| --- | --- |
| Mirheidari et al., USENIX Security 2020 | 16/295 Alexa Top-5K sites with accounts showed WCD in first crawl; path-confusion variants expanded impact on a 340-site follow-up; leaks included PII, CSRF tokens, session/API tokens |
| Cloudflare default cache docs | Caches by **file extension**, not MIME type; default extension list includes `css`, `js`, images, fonts, etc.; HTML/JSON not cached by default unless rules say so |
| Cloudflare Cache Deception Armor | Requires Content-Type consistent with extension; can be overridden by origin CC / Edge Cache TTL rules |
| ChatGPT WCD (Nagli, 2023) | `/api/auth/session/test.css` returned session JSON and was cacheable → token theft after victim visit |
| Next.js CVE-2024-46982 | Crafted request could coerce cacheable `Cache-Control` on non-dynamic Pages Router SSR routes (fixed 13.5.7 / 14.2.10+) — framework-level cache header gadgets matter |

## Primary sources

- RFC 9111: HTTP Caching — https://www.rfc-editor.org/rfc/rfc9111.html (§3, §3.5, §4.1, §5.2.2.5, §5.2.2.7, §7.1, §7.3)
- RFC 9110: HTTP Semantics — https://www.rfc-editor.org/rfc/rfc9110.html (heuristically cacheable status codes)
- PortSwigger Research: Practical Web Cache Poisoning (Kettle, 2018) — https://portswigger.net/research/practical-web-cache-poisoning
- PortSwigger Research: Web Cache Entanglement (Kettle, 2020) — https://portswigger.net/research/web-cache-entanglement
- PortSwigger Research: Gotta cache 'em all (Doyhenard, 2024) — https://portswigger.net/research/gotta-cache-em-all
- Omer Gil: Web Cache Deception Attack (2017) — https://omergil.blogspot.com/2017/02/web-cache-deception-attack.html
- Mirheidari et al.: Cached and Confused (USENIX Security 2020) — https://www.usenix.org/conference/usenixsecurity20/presentation/mirheidari
- Cloudflare: Default cache behavior — https://developers.cloudflare.com/cache/concepts/default-cache-behavior/
- Cloudflare: Cache Deception Armor — https://developers.cloudflare.com/cache/cache-security/cache-deception-armor/
- CPDoS (Nguyen et al., CCS 2019) — https://cpdos.org/
- CWE-524: Use of Cache Containing Sensitive Information — https://cwe.mitre.org/data/definitions/524.html
- CWE-525: Use of Web Browser Cache Containing Sensitive Information — https://cwe.mitre.org/data/definitions/525.html
- ChatGPT WCD writeup context (Nagli / Shockwave, 2023) — https://www.shockwave.cloud/blog/shockwave-works-with-openai-to-fix-critical-chatgpt-vulnerability
- Next.js GHSA-gp8f-8m3g-qvj9 / CVE-2024-46982 — https://github.com/vercel/next.js/security/advisories/GHSA-gp8f-8m3g-qvj9
