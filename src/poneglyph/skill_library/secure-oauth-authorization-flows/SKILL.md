---
name: secure-oauth-authorization-flows
description: 'Design, build or review an OAuth 2.0 or OpenID Connect login or delegated-access flow (authorization code grant, "Sign in with Google/GitHub/Microsoft", SSO callback, mobile or SPA login, MCP or agent client connecting to a third-party authorization server) so a code or token can only be redeemed by the client and browser session that started the flow, at the issuer it was sent to. Covers RFC 9700 (OAuth 2.0 Security BCP, 2025): exact redirect URI matching, no open redirectors, PKCE S256 for every client plus server-side downgrade rejection, state or nonce bound to the session, mix-up defense with the RFC 9207 iss parameter and issuer-bound endpoints and credentials, no implicit or password grant, audience-restricted and sender-constrained tokens (DPoP, mTLS), refresh token rotation with reuse detection, and attack tests.'
metadata:
  version: "1.0.1"
  tags: "oauth, oauth2, oauth-2.0, oauth-2.1, oauth-security, oauth-flow, oauth-login, oauth-callback, authorization-code, authorization-code-flow, authorization-code-grant, auth-code-flow, code-flow, pkce, code-challenge, code-verifier, s256, pkce-downgrade, code-injection, authorization-code-injection, code-interception, redirect-uri, redirect-uri-validation, redirect-uri-matching, exact-redirect-match, wildcard-redirect, open-redirect, open-redirector, state-parameter, oauth-state, oauth-csrf, login-csrf, nonce, mix-up-attack, mixup-attack, issuer-identification, iss-parameter, rfc-9207, rfc-9700, oauth-security-bcp, rfc-6749, rfc-6819, rfc-7636, rfc-8252, rfc-8414, rfc-8707, rfc-9126, rfc-9449, rfc-9728, implicit-grant, implicit-flow, response-type-token, password-grant, ropc, resource-owner-password, refresh-token-rotation, rotate-refresh-tokens, refresh-token-reuse, refresh-token-replay, token-family, reuse-detection, rotation-grace-period, sender-constrained-tokens, dpop, mtls, mutual-tls, private-key-jwt, client-authentication, client-secret, public-client, confidential-client, native-app-oauth, spa-oauth, bff, backend-for-frontend, loopback-redirect, sign-in-with-google, login-with-github, social-login, sso-login, openid-connect-login, oidc-login, oidc-callback, authorization-server, identity-provider-integration, oauth-client, oauth-server, authorization-server-metadata, protected-resource-metadata, resource-indicators, token-audience, token-passthrough, confused-deputy, mcp-oauth, mcp-authorization, agent-oauth, dynamic-client-registration, 307-redirect, account-takeover, authlib, oauthlib, ghsa-qx49-fqc8-xw99"
  requires: "code-reading, test-execution"
  example-task: "Our web app offers Sign in with Google and Sign in with our own Keycloak, our SPA talks to the API with tokens kept in localStorage, and our new AI agent connects to customer MCP servers that tell it where their OAuth server is. A pen test found that the callback accepts any state and that Keycloak allows redirect URIs like https://*.example.com/*. Design the flows, redirect and state handling, PKCE, issuer checks, token storage and refresh rotation, and the attack tests."
  resources: "references/oauth-tables.md"
  status: "verified"
  verified-by: "compared RFC 9700, 7636 and 9207, the MCP authorization specification 2026-07-28, the MCP SDK advisory, the Okta and Auth0 documentation, auth0-spa-js issue 1684 and the source of Authlib 1.8.0 to 1.10.0 and oauthlib, and repeated the wildcard and prefix redirect tests"
  sources-checked: "2026-12-25"
  not-checked: "the library measurements were compared with the source, not run again; RFC 8252, 8707, 9449 and 9728 were not read in full"
---

# Secure OAuth authorization flows

Use when building or reviewing anything that runs the OAuth 2.0
authorization code grant or OpenID Connect on top of it: social login
buttons, enterprise SSO callbacks, native and single-page app login, a
backend that obtains tokens for a third-party API, an authorization server
or identity provider configuration, or an agent / MCP client that discovers
its authorization server at runtime. Also use for pen test findings about
`state`, `redirect_uri`, PKCE, account takeover after login, refresh token
theft, or a library upgrade in this area. Inputs are every client (type:
public or confidential; platform: server web app, SPA, native, CLI, agent),
every authorization server each client can talk to and how that list is
decided, registered redirect URIs, how the client keeps per-login state,
which grants and response types are enabled, where tokens are stored and
sent, and refresh token policy. Produce a flow design per client, redirect
and session-binding rules, issuer binding, token handling and lifetimes,
server-side settings, and attack tests.

Verifying a token once you hold it (algorithm pinning, `aud`, `typ`, JWKS)
is the separate skill verify-jwt-tokens; this skill is about making sure
the code and tokens reach only the right party in the first place.

## Knowledge that changes decisions

OAuth's browser leg runs through a channel the client does not control.
The authorization response (code, `state`, `iss`) travels as a URL through
the user's browser, so anything in it can be read by malware, logs,
`Referer` headers and history, and anything can be injected into it by a
page that navigates the victim's browser to the callback. RFC 9700 (OAuth
2.0 Security Best Current Practice, January 2025) assumes attackers who can
read the authorization response (A3) or even the authorization request
(A4), and run their own authorization server. Every defense below answers
one question: when a code arrives at the callback, can the client prove it
belongs to the login this browser started, at the server it started it
with?

Three different bindings, three different attacks:
- Code to client instance: PKCE. The client sends `code_challenge =
  BASE64URL(SHA256(code_verifier))` with the request and the secret
  verifier only with the token request. A stolen code is useless without
  the verifier, and an attacker's code injected into the victim's session
  fails because the victim's session holds a different verifier. RFC 9700
  makes PKCE mandatory for public clients and recommended for confidential
  ones, because a client secret does not stop code injection: the
  legitimate client redeems the attacker's code with its own secret. Only
  S256 counts; `plain` puts the verifier in the request, which A4 can read.
  The verifier needs at least 256 bits of entropy (RFC 7636: 43 to 128
  unreserved characters, 32 random bytes base64url-encoded).
- Response to browser session: `state` (or PKCE, or OIDC `nonce`). Without
  it, an attacker logs the victim into the attacker's account (login CSRF)
  or links the attacker's identity to the victim's account. RFC 9700 lets a
  client rely on PKCE for CSRF only after confirming the server enforces
  PKCE (for example `code_challenge_methods_supported` in RFC 8414
  metadata); otherwise a one-time `state` bound to the user agent is
  required. A `nonce` protects only if the client checks it in the ID token
  from the token endpoint and uses no token until it matches, and it does
  nothing for public clients, whose stolen code can be redeemed directly.
- Response and endpoints to issuer: mix-up defense. A client that talks to
  more than one authorization server can be made to send a code obtained
  at the honest server to an attacker's token endpoint. Storing "which
  server URL I used" is not enough: an attacker can publish metadata that
  names the honest authorization endpoint and its own token endpoint
  (RFC 9700 §4.4.2). The client stores the issuer identifier per request,
  checks the RFC 9207 `iss` response parameter (or the ID token `iss`) by
  simple string comparison, and rejects a missing `iss` from servers known
  to send it. The MCP authorization specification of 28 July 2026 makes this
  check mandatory for MCP clients, before the code goes to any token
  endpoint. Distinct redirect URIs per issuer are the fallback only.

GHSA-qx49-fqc8-xw99 (official MCP Python SDK, published 28 September 2026,
fixed in 1.30.0 and 2.2.0) is this failure in an agent client: when the
MCP server returned 404 to standard discovery, the SDK accepted OAuth
metadata from the MCP server itself without validating the issuer, and
stored client credentials were not bound to an authorization server. The
user saw the genuine login page; the client then sent its client secret,
the code and the PKCE verifier together to the attacker's token endpoint.
PKCE cannot help when the attacker is the token endpoint. The fix pins the
expected issuer before fetching any configuration and labels stored
credentials with their issuer; machine-to-machine providers stay exposed
until an explicit `issuer=` is configured (required from version 3.0), and
secrets that may have been sent must be rotated.

Redirect URI matching must be exact string comparison (RFC 3986 §6.2.1),
with one exception: variable ports for native-app loopback redirects
(RFC 8252 §7.3). Pattern matching has been broken in the wild repeatedly.
Measured locally with Python's `fnmatch`, the pattern
`https://*.somesite.example/*` accepted
`https://attacker.example/.somesite.example/`, because `*` also matches
`/`; a `startswith("https://app.example.com")` check accepted
`https://app.example.com.evil.net/cb`, `https://app.example.com/cb@evil.net`
and a path-traversal URL; only list membership rejected all of them. Any
open redirector on the client's domain turns even an exact match into a
leak, because browsers carry the URL fragment across redirects (append a
fragment like `#_` to your own `Location` headers to stop that). No `http`
redirect URIs except native loopback; no fragments; no CORS on the
authorization endpoint.

Libraries leave the dangerous decisions to configuration. Measured locally
(Authlib 1.8.0, oauthlib 4.0.0, Python 3.13):
- Authlib's server-side `CodeChallenge(required=True)` forces PKCE only for
  public clients (`auth_method == "none"`): a confidential client with no
  challenge and no verifier was accepted. Enforcing PKCE for confidential
  clients needs your own per-client check; since Authlib 1.10.0 (21 December
  2026) you override `is_code_challenge_required` for that, and `required=`
  is deprecated.
- Authlib 1.8.0 does implement the RFC 9700 downgrade check: a token
  request with a `code_verifier` for a code issued without a challenge was
  rejected. Servers that "enable PKCE when the challenge is present" and
  skip this check let an attacker strip the challenge and inject the code.
- Authlib still accepts `plain`, and a stored challenge with no method
  defaults to `plain`. Restrict methods to S256 in your server.
- Client-side `state` checks in both Authlib and oauthlib are skipped when
  the expected state passed in is `None`: a callback with
  `state=attacker` and `iss=https://evil.example` was parsed and returned
  as valid. This is exactly what happens when a web handler builds a fresh
  session object per request and forgets to restore the stored state. A
  missing `state` in the response was rejected when an expected value was
  given.
- Neither client library validated the `iss` response parameter; it was
  returned in the result dictionary and left for the application. Authlib
  1.10.0 compares the issuer of the metadata document with the registered
  one, but its source still has no check of the `iss` response parameter.

Front-channel tokens and the password grant are out. The implicit grant
(`response_type=token`) puts access tokens in URLs, cannot sender-constrain
them and cannot detect replay; RFC 9700 says clients SHOULD NOT use it, and the
resource owner password credentials grant MUST NOT be used. SPAs use the
code flow with PKCE, ideally behind a backend-for-frontend that keeps
tokens server-side.

Stolen tokens are limited by audience, privilege and sender binding.
Access tokens should name one resource server (`aud`, RFC 8707 `resource`
parameter) and minimal scope; every resource server must reject tokens not
meant for it, and must never pass a received token through to another API
(the MCP authorization spec forbids token passthrough for this reason).
DPoP (RFC 9449) or mTLS (RFC 8705) bind a token to a key the client holds,
so a copied bearer string stops working.

Refresh tokens are the long-lived prize. RFC 9700 requires that refresh
tokens for public clients be sender-constrained or rotated: each refresh
returns a new refresh token, the old one is invalidated, and presenting an
invalidated one revokes the whole token family because the server cannot
tell attacker from client. Rotation has a concurrency cost: two tabs or
parallel requests refreshing with the same token look like reuse. Vendors
add an overlap window (Okta grace period default 30 s, range 0 to 60 s;
Auth0 rotation overlap disabled by default) during which only the
immediately previous token is accepted, and the Auth0 SPA SDK issue #1684
shows parallel refreshes across audiences forking the family and getting
everything revoked once the window lapsed (fixed in 2.24.1, July 2026; the
first parallel burst still shares one token, so the overlap must not be 0
there). Serialize refreshes in the
client rather than widening the window. Refresh tokens should also expire
after inactivity and be revoked on password change or logout.

Authorization servers have their own traps: never redirect with 307 after
a credential POST (the browser re-posts the password to the client; use
303), never auto-redirect to the client on an invalid `client_id` /
`redirect_uri` pair, authenticate the user before redirecting even on
error paths (dynamic client registration lets attackers register phishing
redirect URIs), and do not let clients choose a `client_id` that can
collide with a user `sub`.

## Method

1. Inventory. For each client record type and platform, every
   authorization server it may use and who decides that list (static
   config, user input, a remote server's metadata), registered redirect
   URIs, enabled grants and response types, token storage, and refresh
   policy. Any runtime-discovered authorization server makes mix-up and
   issuer binding mandatory.
2. Pick the flow per client: authorization code with PKCE S256 for all user
   flows, client credentials for machine-to-machine, device grant for
   input-constrained devices. Remove implicit and password grants and
   `response_type` values that return access tokens from the authorization
   endpoint. For SPAs prefer a backend-for-frontend.
3. Fix redirect handling. Register complete redirect URIs and compare by
   exact string; allow port variation only for native loopback. Find and
   remove open redirectors on every host that serves a redirect URI
   (post-login `next=` parameters are the usual one; validate them against
   an allowlist of paths, not by prefix).
4. Bind each login to the browser and issuer. Create per-login state
   server-side or in an integrity-protected, short-lived cookie: `state`
   (at least 128 random bits, one-time), PKCE verifier, OIDC `nonce`, the
   issuer identifier, and the exact redirect URI used. At the callback,
   load that record first; if it is missing, expired or already used,
   reject before parsing anything else. Pass the stored values explicitly
   to the library.
5. Validate the response in order: stored record present; `state` equal;
   `iss` equal to the stored issuer (simple string compare), required when
   the issuer advertises `authorization_response_iss_parameter_supported`;
   error responses not trusted as coming from the intended server. Then
   redeem the code at the token endpoint taken from the stored issuer's
   metadata with the verifier; for OIDC validate the ID token (see
   verify-jwt-tokens) including `nonce`, and use no token until all checks
   pass.
6. Bind credentials to issuers. Client IDs, secrets and private keys are
   stored with the issuer they were registered at and sent only to that
   issuer's endpoints. Discovery metadata must carry an `issuer` equal to
   the one you expected before you fetched it (RFC 8414 §3.3). An agent
   that learns its authorization server from a resource (RFC 9728
   protected resource metadata) treats that answer as untrusted input:
   pin or allowlist issuers per resource, and never let a resource choose
   where existing credentials go.
7. Scope tokens. Request the narrowest scope and an explicit `resource`;
   resource servers check `aud` and scope on every request and never
   forward the inbound token. Use DPoP or mTLS where the platform supports
   it, otherwise short access token lifetimes.
8. Configure refresh. Rotation with reuse detection (or sender-constrained
   refresh tokens) for public clients, inactivity expiry, revocation on
   password change and logout, a small overlap window, and one refresh in
   flight per token family in the client.
9. Harden the authorization server: PKCE required for every client with
   S256 only, downgrade check, single-use codes with short lifetime and
   token revocation on code reuse, 303 after credential POST, no automatic
   redirect for unknown or untrusted redirect URIs, `iss` in every
   authorization response, metadata published.
10. Test with attacks against the real stack, not mocks; the matrix is in
    references/oauth-tables.md. Every attack must fail and the happy path
    for each client type must pass, rerun on library and IdP upgrades.

## Boundaries and failure modes

- "We have a client secret, so PKCE is optional" misses code injection;
  the secret proves the client, not the browser session.
- Checking `state` only when present, comparing it to a value read from the
  same request, or reusing one `state` per user lets CSRF through.
- A library call that takes the expected state as an optional argument
  silently skips the check when you pass `None`; assert it is non-empty.
- Using PKCE instead of `state` against a server that does not enforce
  PKCE, or that lacks the downgrade check, reopens CSRF.
- Treating the absence of `iss` as fine for a server that sends it, or
  trusting the `issuer` field from metadata fetched at a URL a remote party
  chose, reopens mix-up.
- Rotation without serialized refreshes logs users out under load; a long
  overlap window quietly turns rotation back into reusable tokens.
- Tokens in `localStorage`, URLs or logs undo sender binding and short
  lifetimes for any script injection; keep them server-side or in
  `HttpOnly` cookies scoped to the backend.
- Out of scope here: JWT and ID token signature and claim verification
  (verify-jwt-tokens), per-object authorization after login
  (enforce-object-level-authorization), password storage
  (store-and-verify-passwords), webhook signatures and SSRF-safe URL
  fetching (deliver-and-verify-webhooks), SAML, and passkeys.

## Sources

- RFC 9700 OAuth 2.0 Security Best Current Practice (January 2025):
  §2 best practices, §3 attacker model, §4.1 redirect URI validation,
  §4.4 mix-up, §4.5 code injection, §4.7 CSRF, §4.8 PKCE downgrade,
  §4.11 open redirection, §4.12 307 redirect, §4.14 refresh token
  protection, §4.15 client impersonating resource owner.
- RFC 7636 PKCE, RFC 9207 issuer identification, RFC 8252 native apps,
  RFC 8414 authorization server metadata, RFC 8707 resource indicators,
  RFC 9449 DPoP, RFC 9728 protected resource metadata, MCP authorization
  specification 2026-07-28 (issuer recorded per request, RFC 9207 check,
  token audience, no passthrough, PKCE, state).
- GHSA-qx49-fqc8-xw99, MCP Python SDK OAuth issuer validation (28 September
  2026), with Cycode and Cloud Security Alliance write-ups.
- Okta refresh token rotation guide (grace period), Auth0 refresh token
  rotation docs (overlap, family revocation), auth0-spa-js issue #1684.
- Local measurements with Authlib 1.8.0 and oauthlib 4.0.0 on Python
  3.13.5 and Python fnmatch / prefix checks (October 2026); Authlib 1.10.0
  compared by reading its source (December 2026).
- GitHub SKILL.md files reviewed as counterexamples (CleanExpo oauth-flow,
  seb1n oauth-2-0-setup, jpoutrin product-forge oauth, himself65 auth-spec
  oauth-oidc rule): correct on PKCE, state and exact redirect URIs, but
  checklist-style; the reviewed versions did not cover mix-up defense,
  issuer binding of credentials, the server-side PKCE downgrade check, or
  the library behaviours measured above.
