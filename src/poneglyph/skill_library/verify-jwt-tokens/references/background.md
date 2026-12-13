# Background, library measurements and failure modes

Use when code accepts a JWT from anywhere it did not just create it: bearer
access tokens at an API or gateway, OpenID Connect ID tokens at a login
callback, JWT session cookies, signed links (reset, invite, unsubscribe),
service-to-service tokens, or tokens from a third-party identity provider.
Also use when reviewing a JWT library upgrade, a key rotation outage, a pen
test finding (alg none, algorithm confusion, token replay), or a plan to use
JWTs as sessions. Inputs are every issuer and the kinds of token each one
issues, every recipient and which kinds it should accept, how keys are
distributed and rotated, the libraries and versions on every verifying path,
lifetime and logout requirements, and where claims drive authorization.
Produce per-recipient verification rules, key resolution and rotation
handling, token kinds with typing and lifetimes, revocation strategy, and
forged-token tests.

## Knowledge that changes decisions

A JWT is a claim set plus a header that says how it was protected, and the
header is attacker-controlled until the signature is verified. Every classic
JWT break comes from letting the token choose part of its own verification:
the algorithm (`alg`), the key (`kid`, `jku`, `x5u`, embedded `jwk`), or
whether it is signed at all (`none`, a JWE instead of a JWS). RFC 8725 (JWT
Best Current Practices, 2020) and its successor draft-ietf-oauth-rfc8725bis
(approved, in the RFC Editor queue as of August 2026) make the recipient
decide all three in advance: an allowlist of algorithms per issuer, exactly
one algorithm per key checked at use time, and keys that provably belong to
the issuer named in `iss`.

Signature valid is not the same as token acceptable. A correctly signed
token can still be meant for another API (substitution), be another kind of
token from the same issuer (an ID token or reset token used as an access
token), be expired, or carry an issuer whose key you never meant to trust.
The BCP requires `aud` whenever an issuer serves more than one recipient,
or may in the future, and requires rejecting a token whose `aud` is missing
or does not name you. Different kinds of tokens from one issuer must have
mutually exclusive validation rules: distinct `typ`, distinct required
claims, distinct audiences, or distinct keys. RFC 9068 does this for OAuth
access tokens with `typ: at+jwt`, which resource servers must check. The
bis draft adds that `typ: JWT` is not effective typing, that a recipient
must treat a `typ` without `/` as if `application/` were prepended, and that
retrofitting "typ is required" onto an existing token kind is a breaking
change while "if typ is present it must match" is not.

Library defaults check less than people assume, and they differ. Measured
locally (PyJWT 2.15.1, jsonwebtoken 9.0.3, jose 6.2.12 on Node 20):
- All three refuse the RS256-to-HS256 confusion when the key is typed:
  PyJWT raises InvalidKeyError for a PEM public key used as an HMAC secret,
  jsonwebtoken rejects `invalid algorithm` even without an `algorithms`
  option, jose rejects an RSA key for HS256. A hand-rolled verifier that
  reads `alg` from the header and HMACs with the PEM bytes accepted the
  forged admin token. The fix lives in typed keys plus an allowlist, not in
  anyone remembering.
- PyJWT 2.x refuses to decode a raw key without an `algorithms` argument (with a `PyJWK` key the allowed algorithms default to that key's algorithm, so still pass them explicitly); `none` and
  `noNE` are rejected because they are not in the allowlist. The bis draft
  records real bypasses where a blocklist compared `alg` case-insensitively,
  so allowlist exact strings.
- Of the libraries tested here, none requires `exp` by default (Microsoft IdentityModel does, `RequireExpirationTime` is true): PyJWT, jsonwebtoken and jose all
  accepted a signed token with no `exp`, which is a token valid forever.
  PyJWT needs `options={"require": [...]}`, jose `requiredClaims`.
- `iss` is checked only if you pass the expected issuer; PyJWT accepted
  `iss: https://evil` when no issuer was given.
- Audience handling is asymmetric. PyJWT rejects a token that has `aud`
  when you pass no audience, but accepts a token without `aud` when you pass
  no audience; jsonwebtoken and jose skip audience entirely unless told. A
  list-valued `aud` passes if it contains your identifier.
- `typ` is never checked unless you ask: jose accepted `typ: id+jwt` until
  given `typ: "at+jwt"`.
- Leeway widens every time check: a token expired 30 seconds ago was
  accepted with `leeway=60`. Keep skew allowance small and explicit.
- An all-zero ES256 signature was rejected by PyJWT with pyca/cryptography
  50. CVE-2022-21449 ("psychic signatures") made Java 15 to 18 before the
  April 2022 CPU accept exactly that for any message and key, so ECDSA
  safety depends on the crypto runtime, not the JWT library. Wycheproof
  vectors catch this class.

HMAC tokens are only as strong as the secret. Anyone holding one token can
test candidate secrets offline: a single Python thread did about 566,000
HMAC-SHA256 guesses per second on the test box, and GPU crackers are orders
of magnitude faster, so a human-chosen secret falls to a dictionary. RFC
8725 forbids passwords as HS256 keys; PyJWT 2.15 warns when an HMAC key is
under 32 bytes. HMAC also means every verifier can mint tokens; when
recipients are not all equally trusted, use asymmetric keys so only the
issuer can sign.

Transport and key metadata:

- Tokens travel in the `Authorization` header. RFC 6750 §2.3 allows an
  `access_token` query parameter only as a last resort ("SHOULD NOT be used")
  because URLs land in logs, history and Referer headers, and §5.3 says bearer
  tokens SHOULD NOT be passed in page URLs; RFC 9700 §4.3.2 goes further:
  clients MUST NOT pass access tokens in a URI query parameter. If a
  WebSocket, download or SSE client truly cannot set a header, use a
  short-lived single-use ticket, not the long-lived JWT, and scrub the
  parameter from access logs.
- A JWKS entry carries metadata that must agree with how you use it (RFC
  7517 §4): `kty` must fit the pinned algorithm (RSA for RS/PS, EC with the
  expected `crv` for ES, OKP for EdDSA; never `oct` from a public JWKS),
  `use`, when present, must be `sig` (it is optional, so absence is
  allowed unless you require it), `alg`, when present, must equal the pinned
  algorithm, and `key_ops`, when present, must include `verify`. A key
  marked `use: enc` or with another `alg` is skipped, not tried.
- The refetch cooldown belongs to the JWKS URL, not to the `kid`: an attacker
  sends a new random `kid` each time, so a per-kid negative cache never
  triggers. Allow one fetch per cooldown window for all unknown `kid`
  values together, make concurrent requests share that single in-flight
  fetch, and answer 401 immediately while the cooldown is active.

Keys must come from the issuer, not the token. Header `kid` is a lookup key
into a set you already trust; it must not be a file path, SQL fragment or
URL. `jku`, `x5u` and an embedded `jwk` name a key the attacker can supply;
ignore them unless matched against a fixed allowlist, and the bis draft
requires refusing loopback and local addresses when no allowlist exists.
Resolve keys from configured issuer metadata (`jwks_uri` from RFC 8414 or
OIDC discovery) and bind each key to its issuer and algorithm. Rotation
works when the issuer publishes the new key before signing with it and the
verifier refetches on an unknown `kid` with a cooldown: jose's remote JWKS
defaults are a 5 s fetch timeout, 30 s cooldown before refetching on an
unknown `kid`, and a 10 min cache age. A verifier that loads one key from a
file at boot rejects every token after rotation until redeployed; one that
refetches on every unknown `kid` without a cooldown lets random `kid` values
hammer the identity provider.

A JWT cannot be taken back. Once issued it is valid until `exp` everywhere
the key is trusted, so logout, password change, role removal and account
disablement do not affect tokens already out. The levers are short access
token lifetimes (minutes) with refresh tokens checked against server state,
a `jti` or per-user "not before" denylist consulted on each request, or
opaque tokens with introspection when instant revocation is required. A
30-day JWT session with authorization claims inside is 30 days of stale
roles.

Other inputs the bis draft names as attack surface: a JWE that decrypts
successfully is not a signed token (CVE-2023-51774), so authentication
contexts must require a JWS or validate the inner signature of a nested JWT;
PBES2 `p2c` iteration counts should be capped (about 1.2 million) and JWE
`zip` output size limited (libraries use around 250 KB); and input that is
not three base64url segments of `[A-Za-z0-9_-]` separated by dots must be
rejected before parsing, because verifying JSON serialization but reading
claims by splitting on dots lets an attacker pair a valid signature with a
forged payload.

## Method

1. Inventory token kinds. For each issuer list every kind of JWT it emits
   (access, ID, refresh, logout, reset, invite, service), its signing key
   and algorithm, its audience and its lifetime. For each recipient list
   which kinds it must accept. Any recipient that could accept two kinds is
   a confusion risk; any key that signs two kinds needs distinct `typ` or
   audiences.
2. Write one verification profile per (recipient, token kind): expected
   issuer or issuer list, allowed algorithms per issuer, key source,
   expected audience, expected `typ`, required claims (at least `exp`,
   `iss`, `aud`, `sub` where they apply), maximum leeway, maximum age from
   `iat` if relevant. Encode it in one shared verifier function or library
   configuration; scattered `decode` calls drift.
3. Make the profiles mutually exclusive. Prefer explicit `typ` for new token
   kinds (`at+jwt`, `logout+jwt`, `reset+jwt` style); add distinct audiences
   or separate keys for kinds that already exist without `typ`, and phase in
   "if present must match" before "required".
4. Bind keys. Use typed key objects so the library can enforce one algorithm
   per key. Resolve keys only from configured issuer metadata, cache them,
   refetch on unknown `kid` with a cooldown and timeout, and treat `kid` as
   an opaque lookup string. Ignore `jku`, `x5u` and embedded `jwk` unless
   explicitly allowlisted. For HMAC use random bytes from a CSPRNG at least as long as the hash output (32/48/64 for HS256/384/512),
   stored as a secret, never a word or a config default.
5. Decide authorization after verification, from verified claims only, and
   re-check anything the token cannot know (account disabled, role changed)
   against server state where the risk warrants it.
6. Set lifetimes and revocation. Short access tokens, server-checked refresh
   tokens with rotation, and a denylist or "valid after" timestamp for
   incidents. If the product needs instant logout everywhere, choose opaque
   tokens or introspection instead of stretching JWTs.
7. Plan rotation: publish the next key in the JWKS before signing with it,
   keep the old key until all tokens it signed have expired plus leeway,
   then remove it. Test that a verifier started before the rotation accepts
   tokens signed with the new key.
8. Test with forged tokens against the real verifier, not a mock: see the
   test table in references/jwt-tables.md. Each forged case must fail, each
   valid case must pass, and the suite runs on every library upgrade.

## Boundaries and failure modes

- Decoding is not verifying. `get_unverified_header`, `jwt.decode` with
  verification disabled, or base64-decoding the payload is fine for picking
  a `kid` or for logging, never for an access decision.
- An algorithm allowlist built from the token (`algorithms=[header.alg]`)
  is no allowlist. Mixed allowlists (RS256 and HS256 for one issuer) only
  stay safe while keys are typed; pass raw bytes and the confusion is back.
- Checking `aud` at the gateway but not at the internal APIs lets any token
  for one internal API be replayed at another once inside.
- Trusting `iss` from the token to pick the key or JWKS URL lets the
  attacker run their own issuer. Map allowed issuers to keys in config.
- Treating a valid ID token as an API credential is cross-JWT confusion; ID
  tokens are for the client that requested them, with that client as `aud`.
- Long-lived JWT sessions turn every role change into a window of stale
  privilege; logout endpoints that only delete the cookie do not end the
  token.
- Leeway of minutes, or skipping `exp` for "internal" tokens, makes stolen
  tokens live longer; fix clock sync instead.
- JWKS outage handling must not fail open: on fetch failure keep using cached
  keys within their age limit, then reject, never accept unverified.
- This skill covers verifying and scoping tokens. Password hashing,
  webhook HMAC signatures and SSRF-safe fetching are separate skills; OAuth
  flow design (PKCE, redirect URIs) is out of scope here.

## Sources

- RFC 8725 JSON Web Token Best Current Practices (2020) and
  draft-ietf-oauth-rfc8725bis-10 (August 2026, RFC Editor queue): threats
  2.1 to 2.13, practices 3.1 to 3.15, Appendix A changes.
- RFC 7519 (JWT), RFC 7515 (JWS) §4.1.9 typ, RFC 9068 (JWT access token
  profile, at+jwt), RFC 8414 / OIDC discovery for jwks_uri.
- Tim McLean, "Critical vulnerabilities in JSON Web Token libraries" (Auth0,
  2015; CVE-2015-9235). Neil Madden, "Psychic Signatures in Java"
  (CVE-2022-21449, 2022). CVE-2023-51774 (JWE accepted as signed).
- Local measurements with PyJWT 2.15.1 + cryptography 50.0.2 on Python
  3.13.5, jsonwebtoken 9.0.3 and jose 6.2.12 on Node 20 (October 2026).
- GitHub SKILL.md files jsonwebtoken/jwt-skills jwt-validate and
  mindrally jwt-security were reviewed as counterexamples: correct on the
  alg allowlist, but they treat iss/aud as optional, skip typ, revocation
  and key binding, and mindrally pre-checks alg from the unverified header.
