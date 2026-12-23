---
name: set-security-response-headers
description: "Use this when configuring HTTP response headers for a web app or API: HSTS, CSP basics, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, Cross-Origin-Opener-Policy and resource policy. Covers which headers matter for APIs vs HTML, HSTS preload risks, deprecated headers to drop, and verifying with curl."
metadata:
  version: "1.0.1"
  tags: "security-headers, hsts, csp, referrer-policy, coop, permissions-policy, http-headers"
  example-task: "Security scan flags missing headers on our Next.js site and JSON API. Add the right set without breaking OAuth popups or embedded YouTube."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Set security response headers

## Decision table

| Situation | Do |
| --- | --- |
| HTML pages | HSTS, CSP (see XSS skill for policy), nosniff, Referrer-Policy strict-origin-when-cross-origin, frame-ancestors via CSP |
| JSON APIs | nosniff, Cache-Control no-store for private data, CSP default-src 'none' is cheap; HSTS still applies |
| OAuth or payment popups need opener | COOP same-origin-allow-popups instead of same-origin |
| HSTS preload | only after every subdomain serves HTTPS; removal from preload lists takes months |

## Commands and code

```bash
curl -sI https://example.com | grep -iE 'strict-transport|content-security|x-content-type|referrer-policy|permissions-policy|cross-origin'
# HSTS rollout: max-age=300 -> 86400 -> 31536000; includeSubDomains; preload last
# Strict-Transport-Security: max-age=31536000; includeSubDomains
# X-Content-Type-Options: nosniff
# Permissions-Policy: camera=(), microphone=(), geolocation=()
```

## Pitfalls

- X-XSS-Protection is deprecated and can introduce issues; set it to 0 or omit it.
- X-Frame-Options is superseded by CSP frame-ancestors; send both only for old browsers, and keep them consistent.
- HSTS over plain HTTP is ignored; it must be sent on HTTPS responses.
- Headers set in the app are often stripped or duplicated by CDN or proxy config; verify at the edge, not locally.
- COEP require-corp blocks cross-origin embeds that send neither CORP headers nor a CORS response (crossorigin); only enable for SharedArrayBuffer needs.
