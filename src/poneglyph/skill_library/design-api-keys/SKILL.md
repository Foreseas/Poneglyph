---
name: design-api-keys
description: "Use this when designing API keys for customers or services: generation, display-once, storage, scoping, rotation and revocation. Covers prefixed keys for secret scanning, storing only a digest with an id part for lookup, per-key scopes and expiry, overlapping rotation, and logging rules."
metadata:
  version: "1.0.1"
  tags: "api-keys, api-key-design, credentials, secret-scanning, key-rotation"
  example-task: "Design API keys for our public API: users create several keys, see them once, can restrict to read-only, and leaked keys pushed to GitHub should be detectable."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Design api keys

## Decision table

| Situation | Do |
| --- | --- |
| Key format | vendor prefix + key id + secret, e.g. acme_live_<id>_<secret>, so scanners can match and you can look up by id |
| Storage | store id, SHA-256(secret), scopes, created/last_used/expires; never the plaintext |
| Rotation | allow two active keys per client, create new, migrate, revoke old |
| Leak detection | register the prefix pattern with GitHub secret scanning partner program or scan your own repos |

## Commands and code

```text
format:   acme_live_k7Q2x9_<32 bytes from a CSPRNG, base64url>
lookup:   SELECT * FROM api_keys WHERE key_id = :id AND revoked_at IS NULL
verify:   hmac.compare_digest(sha256(secret), row.secret_hash)
log:      key_id only, never the secret part
expose:   show full key once at creation; afterwards show prefix + last 4
```

## Pitfalls

- Hashing the whole key without a separate id forces a hash-indexed lookup and blocks showing which key was used; split id and secret.
- Keys in query strings end up in proxy and browser logs; accept them only in a header.
- Update last_used_at asynchronously or rate-limited; a write per request becomes a hot row.
- Test and live keys need different prefixes so test keys cannot hit production.
