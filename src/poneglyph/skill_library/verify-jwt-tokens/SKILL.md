---
name: verify-jwt-tokens
description: "Accept a JSON Web Token (JWT) only when this recipient, for this purpose, should trust it: pin the algorithm per issuer instead of reading alg from the header, resolve keys from the issuer's own JWKS and validate key metadata (kty, use, alg, key_ops), bound cache and refetch with a cooldown that unknown kid values cannot bypass, require and check exp, iss, aud, sub and typ so ID, access and reset tokens cannot be swapped, accept bearer tokens only from the Authorization header and never from query strings, refuse alg none, JWE and non-compact input, keep lifetimes short because a JWT cannot be revoked, and prove it with forged-token and key-flood tests."
metadata:
  version: "1.0.2"
  tags: "jwt, jwts, json-web-token, json-web-tokens, verify-jwt, validate-jwt, jwt-validation, jwt-verification, decode-jwt, jwt-decode, jwt-security, jwt-attacks, jwt-bcp, rfc-8725, rfc-8725bis, rfc-7519, rfc-7515, jws, jwe, jose, jwa, rfc-9068, at-jwt, access-token, access-tokens, jwt-access-token, bearer-token, bearer-tokens, id-token, id-tokens, oidc, openid-connect, oauth-access-token, resource-server, api-gateway-auth, jwt-authentication, token-validation, token-verification, signed-token, alg-none, none-algorithm, unsecured-jwt, algorithm-confusion, key-confusion, rs256-hs256, hs256, rs256, es256, eddsa, ed25519, cve-2015-9235, cve-2022-21449, psychic-signatures, ecdsa-zero-signature, alg-allowlist, algorithms-allowlist, case-insensitive-alg, jwk, jwks, jwks-uri, jwks-cache, key-rotation, kid, kid-injection, jku, x5u, jwk-header-injection, embedded-jwk, issuer-validation, iss-claim, audience-validation, aud-claim, token-substitution, token-replay, cross-jwt-confusion, explicit-typing, typ-header, exp-claim, nbf, iat, leeway, clock-skew, token-expiry, token-lifetime, revoke-jwt, jwt-revocation, jti, denylist, logout-jwt, refresh-token, weak-hmac-secret, jwt-secret, jwt-cracking, insecure-key-length, pbes2-p2c, jwe-zip-bomb, nested-jwt, jwt-format-confusion, json-serialization, pyjwt, jsonwebtoken, jose-library, nimbus-jose, express-jwt, stateless-session, session-token-jwt"
  requires: "code-reading, test-execution"
  example-task: "Our Express gateway forwards requests to three internal APIs. Each API decodes the bearer JWT with jsonwebtoken, reads the RS256 public key from a local file, and trusts the role claim. The identity provider also issues ID tokens and password-reset tokens with the same key, users stay logged in for 30 days, and after a key rotation half the pods rejected every token for an hour. Design the verification rules, key handling, token kinds and lifetimes, and the tests."
  resources: "references/jwt-tables.md, references/background.md"
  status: "verified"
  verified-by: "RFC 6750 sections 2.3 and 5.3, RFC 9700 section 4.3.2 and RFC 7517 section 4 read 2026-12-12; library measurements from earlier local runs; blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "library-specific JWKS client behaviour for unknown kid flooding; library defaults not re-measured"
---
# Verify JWT tokens

Use when code accepts a JWT it did not just create: bearer access tokens at an API or gateway, ID tokens at a login callback, JWT session cookies, signed links (reset, invite), service tokens, tokens from a third-party identity provider; also for a library upgrade, a key-rotation outage, or a pen test finding (alg none, algorithm confusion, replay). Inputs: every issuer and token kind, every recipient and which kinds it accepts, key distribution and rotation, libraries and versions on each verifying path, lifetime and logout needs. Output: per-recipient verification profile, key handling and rotation, token kinds and lifetimes, revocation, forged-token tests.

## Decision rules

- The header is attacker-controlled until the signature verifies. The recipient decides algorithm, key and token kind in advance (RFC 8725); "decode" is not "verify".
- Algorithm: exact-string allowlist per issuer, never from the header, no `none`, no HMAC where the issuer signs asymmetrically. Bind each key to exactly one algorithm (RFC 8725 §3.1); a typed RSA key alone still verifies RS256, RS384 and PS256.
- Keys come from the configured issuer's `jwks_uri` (discovery of the configured issuer, HTTPS), never from `jku`, `x5u`, `x5c` or an embedded `jwk`; `kid` is an opaque lookup string (not a path, SQL or URL). Never pick keys by the token's own `iss`.
- Validate the JWKS entry before use: `kty` fits the pinned algorithm (RSA for RS/PS, EC with expected `crv` for ES, OKP for EdDSA, never `oct` from a public JWKS); if `use` is present it must be `sig`; if `alg` is present it must equal the pinned one; if `key_ops` is present it must include `verify`. Skip other keys (RFC 7517 §4).
- Required claims: `exp` (PyJWT, jsonwebtoken and jose accept a token without it by default; Microsoft IdentityModel requires it), `iss` exact, `aud` contains this API (missing `aud` rejects), `sub`; small explicit leeway (at most 60 s); explicit `typ` (`at+jwt`, RFC 9068) or distinct audiences so ID, access, reset and logout tokens cannot be swapped.
- Bearer tokens travel in the `Authorization` header only. Reject `access_token`/`token` in the query string: URLs leak into logs, history and Referer (RFC 6750 §5.3, RFC 9700 §4.3.2). For clients that cannot set headers (WebSocket, download) use a short-lived single-use ticket and scrub the parameter from logs.
- Rotation: publish the new key before signing with it, keep the old until its tokens expire plus leeway. Cache with a bounded age; on unknown `kid` refetch once, with a cooldown that applies to the JWKS URL as a whole (not per `kid`, since an attacker sends a fresh random `kid` each time), concurrent requests sharing one in-flight fetch, a fetch timeout, and 401 while the cooldown runs. On fetch failure use cached keys within an age limit, then reject; never fail open.
- Any HMAC secret is random and at least as long as the hash output: 32, 48 or 64 bytes for HS256, HS384, HS512 (RFC 7518 §3.2); RSA keys 2048 bits or more; HMAC means every verifier can mint tokens.
- A JWT cannot be revoked: short access tokens, server-checked refresh tokens, a `jti` denylist or per-user not-before time; opaque tokens when logout must be instant.
- Require compact JWS (three base64url segments); reject JWE and JSON serialization in auth paths; one shared verifier, never scattered `decode` calls; uniform 401, reason logged server-side without the token. Reject a token whose `crit` header lists an extension you do not support (RFC 7515 §4.1.11) and cap token size before parsing. Identify users by the pair issuer + `sub`, never `sub` alone.
- Authorize only from verified claims; re-check disabled accounts and changed roles where risk warrants it.

## Review checklist (classic mistakes)

`verify_signature: False` or `ignoreExpiration` left from debugging; claims read before verification; allowlist built from the header or mixed RS256+HS256 with raw key bytes; `exp` optional; `iss` prefix match; no `aud` check at internal APIs behind a checking gateway; ID token accepted as access token; one key loaded at boot; JWKS fetched per request or per unknown `kid` without cooldown; tokens accepted from query strings; ECDSA runtime unpatched (CVE-2022-21449); tokens in logs.

## Tests that must exist (real verifier, not a mock)

- Each rejected: none and `noNE`, RS256-to-HS256 confusion, tampered payload, zero ES256 signature, missing or past `exp`, future `nbf`, wrong or missing `iss`/`aud`, ID token at an API, `jku`/`jwk` header, JWE, non-compact input, token in the query string.
- JWKS metadata: entry with `use: enc`, with a different `alg`, or `kty: oct` is not used.
- Unknown-kid flood: 200 requests with 200 different random `kid` values cause at most one JWKS fetch per cooldown window, all 401.
- Rotation: a verifier started before the rotation accepts the new `kid` after one refetch, without restart; a stale-cache outage past the age limit rejects.
- Valid token passes; suite runs on every library upgrade.

Done when every profile is enforced in one verifier and the tests above pass.

## Boundaries

Measurements, library defaults and bis-draft details: [background](references/background.md); defaults table, profile template, forged-token suite, rotation steps: [tables](references/jwt-tables.md). Password hashing, webhook HMAC, SSRF-safe fetching and OAuth flow design are separate skills.
