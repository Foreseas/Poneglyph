---
name: verify-oidc-discovery-and-jwks-kid-rollover
description: "use this when a backend validates OpenID Connect ID tokens or RFC 9068 JWT access tokens against an identity provider's `/.well-known/openid-configuration` and `jwks_uri` with safe issuer+kid key-rotation handling and strict algorithm allowlisting. Not for symmetric HS256 shared secrets."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "security, oidc, jwt, jwks, authentication"
  example-task: "Implement cached JWKS fetching with rate-limited refresh on unknown `kid`, strict `iss`/`aud`/`alg` pinning, and zero-downtime key rollover."
---
# Verify OIDC discovery and JWKS kid rollover

## When to use / not
- Use in every resource server or API gateway validating asymmetric JWTs (`RS256`, `ES256`, `EdDSA`) issued by an OIDC Identity Provider (Auth0, Okta, Keycloak, Entra ID, Cognito).
- **NEVER trust the JWT header's `jku`, `x5u`, `jwk`, or `alg: none` fields**, and never fetch JWKS from an untrusted URL taken from the token itself—always pin the trusted `issuer` URL in server configuration.

## Steps
1. **Bootstrap `jwks_uri` from your pinned trusted issuer's OIDC Discovery document:** fetch `<TRUSTED_ISSUER>/.well-known/openid-configuration` over HTTPS, verify the JSON `issuer` matches your configured string exactly, and extract `jwks_uri`.
2. **Cache JWKS keys scoped by `(issuer, kid)` and enforce an explicit algorithm allowlist:** honor HTTP `Cache-Control` (with a sane max TTL like 15–60 min), pin allowed asymmetric algorithms in code (e.g., `['RS256']` or `['ES256']`), accept keys where `use` is `sig` or omitted (reject `use: "enc"`), and never mix keys across issuers.
3. **Handle unknown `kid` with rate-limited refresh and fail closed:** on an unrecognized `kid`, run a single-flight `jwks_uri` refresh ONLY if the last refresh was >30–60 s ago (DoS guard); if the `kid` is still unresolved, reject the token immediately.
4. **Separate ID-token vs. API access-token claim validation:** verify `iss`, `exp`, `nbf` (<=60 s skew); for OIDC ID tokens verify `aud` matches your client ID (and `nonce`/`azp` as required), whereas for RFC 9068 JWT access tokens verify `typ` (`at+jwt`), your API resource `aud`, `client_id`, `scope`, and profile-specific claims.
5. **If YOU operate the IdP, follow a 3-phase zero-downtime rollover:** (1) publish the NEW public key in JWKS while still signing with the OLD key for at least 1x max cache TTL, (2) switch signing to the NEW key (`kid`) while keeping the OLD public key published for at least 1x max token lifetime (`exp`), (3) retire the OLD key.

## Pitfalls
- Hardcoding a single static public PEM certificate in environment variables—the moment the IdP rotates keys, 100 % of API requests fail with 401.
- Fetching `jwks_uri` synchronously on every unknown `kid` without a cooldown/single-flight lock, letting an attacker hammer your IdP with bogus `kid` headers.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
