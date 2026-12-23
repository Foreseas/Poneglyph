---
name: configure-http-strict-transport-security-with-safe-rollout
description: "use this when enabling HTTP Strict Transport Security (HSTS) on a web domain and ramping max-age, includeSubDomains, and preload safely without accidentally breaking legacy HTTP-only subdomains. Not for internal non-HTTPS dev servers."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, security, https, hsts, tls, web"
  example-task: "You want to enable HSTS with `includeSubDomains` and preload on `example.com`, but need to ensure no legacy subdomain still relies on plain HTTP."
---
# Configure HSTS with a safe phased rollout

## When to use / not
- Use when hardening production HTTPS sites against SSL-stripping and protocol-downgrade attacks.
- Not for localhost development or domains that intentionally serve plain HTTP services on subdomains.

## Steps
1. Confirm valid, auto-renewing HTTPS certificates exist on the apex domain, `www`, and **every subdomain** (if you plan to use `includeSubDomains`), and that HTTP port 80 redirects permanently (`301`/`308`) to HTTPS on the same host.
2. Send the `Strict-Transport-Security` header **only over HTTPS responses** (browsers ignore it over plain HTTP).
3. Start with a **short `max-age`** (`Strict-Transport-Security: max-age=300`) and trial `includeSubDomains` with short lifetimes first while monitoring error rates and subdomain traffic for 24–48 hours.
4. Ramp `max-age` progressively (`86400` -> `2592000` -> `31536000` or `63072000`) only after short-lived `includeSubDomains` trials confirm zero HTTP-only subdomains remain in DNS.
5. Add `preload` and submit to `hstspreload.org` **only** when you are committed to permanent HTTPS across the entire domain tree (preload removal takes months).

## Pitfalls
- Enabling `max-age=63072000; includeSubDomains; preload` on day one and immediately breaking an internal `staging.example.com` HTTP service.
- Sending HSTS only on `www.example.com` instead of the apex domain `example.com` (preload requires the apex domain).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
