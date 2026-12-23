---
name: generate-secure-random-tokens
description: "Use this when creating session IDs, password-reset or email-verification tokens, API keys, invite codes or nonces. Covers CSPRNG APIs per language, entropy sizing (128+ bits), URL-safe encoding, storing only a SHA-256 digest, constant-time lookup, and the non-crypto RNGs agents reach for by mistake."
metadata:
  version: "1.0.1"
  tags: "random-tokens, csprng, secrets, entropy, token-generation, reset-token, uuid"
  example-task: "Our reset links use Math.random().toString(36) and the raw token is stored in the users table. Replace with secure tokens and digest-only storage."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 16/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Generate secure random tokens

## Decision table

| Situation | Do |
| --- | --- |
| Need a bearer token | 32 random bytes from the OS CSPRNG, base64url without padding |
| Token must be looked up | store SHA-256 of the token, index the hash, compare hashes |
| Human-typed code (OTP, invite) | fewer bits allowed only with strict rate limits and short expiry |
| Need unique ID, not secret | UUIDv4/v7 is fine; do not use UUIDs as secrets when a v1/v7 time part leaks |

## Commands and code

```python
import secrets, hashlib
token = secrets.token_urlsafe(32)          # 256 bits
digest = hashlib.sha256(token.encode()).hexdigest()  # store this; redeem once, checking user, purpose and expiry
# Node: crypto.randomBytes(32).toString('base64url')
# Go: crypto/rand.Read(b) then base64.RawURLEncoding
# .NET: RandomNumberGenerator.GetBytes(32)
# Java: new SecureRandom().nextBytes(b)
```

## Pitfalls

- Math.random, random.random, java.util.Random, System.Random and math/rand are predictable; never for secrets.
- A slow password hash is unnecessary for 256-bit random tokens; a fast SHA-256 lookup hash is enough and keeps lookups indexable.
- Modulo-reducing random bytes into an alphabet biases characters; use secrets.choice or rejection sampling.
- Single-use tokens must be invalidated atomically on use (UPDATE ... WHERE used_at IS NULL) to stop double redemption.
