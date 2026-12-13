# JWT verification tables

## Library defaults (measured October 2026)

| Behaviour | PyJWT 2.15.1 | jsonwebtoken 9.0.3 | jose 6.2.12 |
|---|---|---|---|
| decode without algorithm list | DecodeError, list required | infers from key type | infers from key type |
| alg none / noNE | rejected (not in allowlist) | rejected | rejected |
| HS256 forged with RSA public PEM | InvalidKeyError | `invalid algorithm`; with `algorithms:['HS256']`: must be symmetric key | TypeError, key must be secret |
| token without exp | accepted unless `require` | accepted | accepted unless `requiredClaims` |
| wrong iss, no issuer option | accepted | accepted | accepted |
| token has aud, no audience option | InvalidAudienceError | accepted | accepted |
| token lacks aud, no audience option | accepted | accepted | accepted |
| token lacks aud, audience given | MissingRequiredClaimError | rejected | rejected |
| typ checked | no | no | only with `typ` option |
| short HMAC key (`secret`) | InsecureKeyLengthWarning under 32 bytes | accepted silently | not tested |
| all-zero ES256 signature | InvalidSignatureError | invalid signature | signature verification failed |

Hand-rolled verifier that reads alg from the header and HMACs with the PEM
bytes: forged `sub: admin` token accepted.

## Verification profile template

| Field | Access token at API | ID token at client | Reset link |
|---|---|---|---|
| iss | configured issuer URL | configured issuer URL | own service |
| alg | RS256 or ES256 / Ed25519 (the fully specified name, not the deprecated `EdDSA`, RFC 9864) per issuer | per OIDC metadata | HS256 with 32-byte random key, or Ed25519 |
| key source | issuer jwks_uri, cached | issuer jwks_uri | secret store |
| aud | this API identifier | this client_id | reset endpoint |
| typ | `at+jwt` (accept `application/at+jwt` too; RFC 9068 also requires `client_id` and `jti`) | none historically: use aud + nonce (nonce must match the login transaction) | reset+jwt |
| required claims | exp, iss, aud, sub, iat | exp, iss, aud, sub, iat, nonce | exp, sub, jti |
| lifetime | 5 to 15 min | minutes | 15 to 60 min, single use via jti |
| revocation | refresh-token state, denylist | n/a | jti consumed in DB |

## Forged-token test suite

| Case | Construction | Expected |
|---|---|---|
| alg none | header `{"alg":"none"}`, empty signature | reject |
| alg case | `noNE`, `None`, `NONE` | reject |
| key confusion | header HS256, HMAC with the RSA public key PEM | reject |
| zero ECDSA | ES256 with 64 zero bytes as signature | reject |
| wrong key | valid token from a different key with same kid | reject |
| unknown kid | random kid | reject after at most one JWKS refetch per cooldown |
| kid flood | 200 requests with 200 different random kids, then count JWKS fetches | at most one fetch per cooldown window, concurrent requests share it, all 401 |
| rotation after cooldown | new key published, token with its kid sent after the cooldown | one refetch, accepted |
| key metadata | JWKS entry with `use: enc`, or `alg` different from the pinned one, or `kty: oct` | key skipped, token rejected |
| token in URL | `?access_token=` or `?token=` on an API route | 401, parameter not logged |
| kid injection | kid `../../dev/null`, `' OR 1=1 --` | reject, no file or SQL access |
| jku / x5u / jwk header | valid token carrying an attacker URL or embedded key | header ignored, key still from the configured JWKS, no outbound request made |
| missing exp | no exp claim | reject |
| expired | exp = now - leeway - 1 | reject |
| not yet valid | nbf = now + leeway + 60 | reject |
| wrong iss | attacker issuer, attacker key; and separately a token signed by the trusted key with wrong or missing `iss` | reject (second case isolates the claim check) |
| wrong aud | token for another API | reject |
| missing aud | no aud | reject |
| wrong kind | ID token or reset token at the API | reject (typ or aud) |
| JWE instead of JWS | encrypted, unsigned token | reject in auth context |
| non-compact | JSON serialization or extra characters | reject before parsing |
| huge p2c / zip | PBES2 count 10^9, zip bomb | reject without heavy work |
| rotation | token signed by newly published key, verifier started earlier | accept |

## Lifetime and revocation choices

| Need | Mechanism | Cost |
|---|---|---|
| logout within minutes | short access token + refresh token checked server-side | refresh traffic |
| immediate global revocation | opaque token + introspection or per-request denylist | state lookup per request |
| revoke one leaked token | jti denylist until exp + leeway, keyed by issuer and jti | small table, TTL = exp + leeway |
| revoke all of a user's tokens | per-user valid-after timestamp vs iat | one lookup per request |
| role change takes effect | short lifetime or roles fetched server-side | latency or staleness |

## Key rotation

1. Generate the new key, add it to the JWKS, keep signing with the old one.
2. Wait at least the longest verifier JWKS cache age (jose default 10 min).
3. Start signing with the new key.
4. Keep the old key published for max token lifetime plus leeway.
5. Remove the old key; verifiers refetch on unknown kid, bounded by a
   cooldown (jose default 30 s) and a fetch timeout (jose default 5 s).
