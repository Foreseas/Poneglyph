# Verify OIDC discovery and JWKS kid rollover: background

## Notes
Always validate the signature BEFORE trusting any claim in the JWT payload, and never derive the `jwks_uri` from an unverified `iss` claim inside the token.

## Result format
A hardened, rate-limited OIDC discovery and JWKS `kid` verifier that survives key rollovers with zero downtime.

## Failure cases
- Sudden wave of 401 errors right after an IdP key rotation: JWKS cache lacked unknown-`kid` refresh or pinned an old static PEM—enable rate-limited single-flight JWKS refresh.
- Tokens from another tenant/app accepted by your API: `aud` (audience) or `iss` check was omitted—enforce strict exact-match `iss` and `aud` validation on every request.

## Sources (checked 2026-12-23)
- OpenID Foundation: OpenID Connect Discovery 1.0 Specification (https://openid.net/specs/openid-connect-discovery-1_0.html)
- IETF RFC 7517 — JSON Web Key (JWK): https://www.rfc-editor.org/rfc/rfc7517.html
- IETF RFC 8725 — JWT Best Current Practices: https://datatracker.ietf.org/doc/html/rfc8725
- IETF RFC 9068 — JSON Web Token (JWT) Profile for OAuth 2.0 Access Tokens: https://www.rfc-editor.org/rfc/rfc9068.html
