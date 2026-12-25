# OAuth flow tables

Supporting tables for secure-oauth-authorization-flows. Open when choosing a
flow per client type, configuring an authorization server, or writing the
attack test suite.

## Which binding stops which attack

| Attack (RFC 9700 section) | What the attacker has | Stopped by | Not stopped by |
|---|---|---|---|
| Code interception, public client (4.5) | Victim's code from logs, Referer, malicious app on same custom scheme | PKCE S256 | `state`, `nonce`, client secret (public clients have none) |
| Code injection (4.5) | Victim's code, replayed into attacker's own session with the honest client | PKCE; OIDC `nonce` checked at token endpoint for confidential clients | Client secret, `state` (attacker uses own valid state) |
| Login CSRF / account linking (4.7) | Own code, sent to victim's browser | `state` bound to session; PKCE if server enforces it; `nonce` | Exact redirect matching |
| PKCE downgrade (4.8) | Own code issued without challenge, client not checking `state` | Server rejects `code_verifier` when no challenge was sent; PKCE required for all clients | Client-side PKCE alone |
| Mix-up (4.4) | Control of one authorization server the client trusts, or metadata naming honest auth endpoint plus own token endpoint | Stored issuer + RFC 9207 `iss` check; issuer-bound endpoints and credentials | PKCE (verifier is sent to the attacker with the code), storing only the AS URL |
| Redirect URI manipulation (4.1) | Ability to choose `redirect_uri` | Exact string match; no open redirectors on redirect hosts | Wildcards, prefix checks, regexes |
| Access token leakage via front channel (4.1-4.3) | URL, history, Referer | Code flow only, no implicit grant | `state` |
| Stolen access token replay (4.10) | Bearer string | DPoP / mTLS sender constraint; audience restriction; short lifetime | TLS alone |
| Stolen refresh token (4.14) | Refresh token from storage | Sender constraint, or rotation with reuse detection; inactivity expiry | Long rotation overlap windows |
| Credential POST forwarded (4.12) | Malicious client receiving 307 | 303 See Other after credential POST | 302 (some browsers keep POST) |
| Client impersonating user (4.15) | Self-chosen `client_id` equal to a user `sub` | AS forbids colliding client IDs; RS distinguishes client-credential tokens | `sub` check alone |

## Flow per client type

| Client | Grant | Client auth | Redirect URI | Token storage | Refresh |
|---|---|---|---|---|---|
| Server-rendered web app | Code + PKCE S256 | `private_key_jwt` or mTLS preferred over shared secret | Exact HTTPS URI | Server session | Bound to client; rotation optional |
| SPA without backend | Code + PKCE S256 | None (public) | Exact HTTPS URI | Memory; avoid localStorage | Rotation with reuse detection or DPoP-bound; serialized refreshes |
| SPA with backend-for-frontend | Code + PKCE at the BFF | BFF is confidential | Exact HTTPS URI on BFF | Server side; browser holds HttpOnly session cookie | As server web app |
| Native / desktop / CLI | Code + PKCE S256 via system browser | None (public) | Loopback `http://127.0.0.1:{port}/...` (variable port allowed), claimed HTTPS link, or private-use scheme | OS keychain | Rotation or sender-constrained |
| Agent / MCP client | Code + PKCE + `resource` (RFC 8707) | Per issuer; credentials labelled with issuer | Exact, registered | Keychain / secret store per issuer | Rotation |
| Machine to machine | Client credentials | `private_key_jwt` or mTLS | None | Secret store | Not issued; re-request |
| Input-constrained device | Device authorization grant (RFC 8628) | Per deployment | None | Device store | Rotation |

Removed everywhere: implicit grant (`response_type=token`, `id_token token`),
resource owner password credentials, `plain` PKCE.

## Callback validation order (client)

1. Look up the per-login record by a session-bound key; reject if missing,
   expired, or already consumed. Mark consumed.
2. If `error` is present: show a generic failure; do not assume it came
   from the intended issuer.
3. `state` equals stored state (non-empty, constant-time compare is fine
   but not essential for a one-time value).
4. `iss` equals stored issuer by simple string comparison; required if the
   issuer's metadata has `authorization_response_iss_parameter_supported:
   true`; if an ID token came back in the front channel, its `iss` must
   equal the parameter.
5. Exchange `code` at the token endpoint from the stored issuer's metadata,
   sending the stored `code_verifier` and the stored `redirect_uri`, using
   only that issuer's client credentials.
6. OIDC: verify the ID token from the token response (signature, `iss`,
   `aud` = client_id, `exp`, `nonce` = stored nonce). Use no token before
   this succeeds.
7. Bind the resulting identity by (`iss`, `sub`), never by email alone.

## Authorization server settings

| Setting | Value |
|---|---|
| Redirect URI matching | Exact string; loopback port variation for native clients only |
| `http` redirect URIs | Refused except loopback |
| PKCE | Required for all clients; `code_challenge_methods_supported: ["S256"]` |
| Downgrade check | Reject `code_verifier` for codes issued without challenge |
| Authorization code | Single use, short lifetime (RFC 6749 recommends at most 10 minutes; shorter is better), revoke tokens already issued from a reused code |
| `iss` in authorization response | On, including error responses (RFC 9207); advertise in metadata |
| Redirect after credential POST | 303, never 307 |
| Invalid client_id / redirect_uri pair | Error page, no redirect |
| Untrusted (dynamically registered) redirect URI | Authenticate the user first; no silent `prompt=none` redirect; consider an interstitial |
| CORS | Allowed on token, metadata, JWKS, registration endpoints; never on the authorization endpoint |
| Refresh tokens for public clients | Rotation with family revocation on reuse, or DPoP/mTLS binding; overlap window seconds, not minutes |
| Refresh token expiry | Inactivity timeout plus absolute maximum; revoke on password change and logout |
| Access tokens | Audience-restricted (`aud` / `resource`), minimal scope, short lifetime, optionally DPoP-bound |
| Client IDs | Not client-chosen where they could collide with user `sub` |
| Metadata | Published (RFC 8414), `issuer` equal to the metadata URL's issuer |

## Attack test matrix

Run against the real client and authorization server (staging IdP or a
local one such as Keycloak), not mocks. Each attack must fail.

| # | Test | Expected |
|---|---|---|
| 1 | Callback with `state` from another session | Rejected |
| 2 | Callback with no `state` | Rejected |
| 3 | Callback replayed a second time | Rejected (record consumed; AS refuses reused code) |
| 4 | Callback with no stored login record (fresh browser) | Rejected before code exchange |
| 5 | Attacker's own code injected into victim session (same client, attacker's valid flow) | Token exchange fails on PKCE verifier mismatch |
| 6 | Authorization request with `code_challenge` stripped, then token request with a verifier | AS rejects (downgrade check) |
| 7 | Authorization request without PKCE from a confidential client | AS rejects |
| 8 | `code_challenge_method=plain` | AS rejects |
| 9 | `redirect_uri` variants: other subdomain, suffix `.evil`, path traversal, `@host`, different case, added query, fragment | All rejected by AS |
| 10 | Post-login `next=` set to `//evil.example`, `https://evil.example`, `/\evil.example`, `javascript:` | Not followed off-site |
| 11 | Callback with `iss` of another configured issuer | Rejected |
| 12 | Callback without `iss` from an issuer that advertises support | Rejected |
| 13 | Discovery metadata whose `issuer` differs from the expected issuer, or whose token endpoint is on another host than expected policy allows | Rejected before any credential is sent |
| 14 | Resource / MCP server pointing the client at an unknown authorization server while client holds credentials for a known one | Known credentials never sent; new issuer requires explicit trust |
| 15 | ID token with wrong `nonce` from token endpoint | Login fails, no tokens used |
| 16 | Old refresh token reused after rotation (outside overlap window) | Whole family revoked, next refresh fails |
| 17 | Two parallel refreshes from the same client | Client serializes; no family revocation |
| 18 | Access token for API A sent to API B | B returns 401 |
| 19 | DPoP-bound token sent without proof or with another key | Rejected |
| 20 | Credential POST at AS followed by redirect | Status 303, not 307 |

## Measured library behaviour (October 2026)

| Library | Behaviour | Consequence |
|---|---|---|
| Authlib 1.8.0 `CodeChallenge(required=True)` | Requires verifier only when `auth_method == "none"` | Confidential clients can skip PKCE unless you enforce it per client |
| Authlib 1.10.0 (source read, December 2026) | `required=` deprecated; `is_code_challenge_required` decides per request, by default only for public clients, and is checked at the authorization endpoint too | Override it to return True for every client |
| Authlib 1.8.0 | Rejects `code_verifier` for codes issued without challenge | RFC 9700 downgrade check present |
| Authlib 1.8.0 and 1.10.0 | Supports `plain`; missing method defaults to `plain` | Restrict `SUPPORTED_CODE_CHALLENGE_METHOD` to S256 yourself |
| Authlib 1.8.0 / oauthlib 4.0.0 client parse | State check skipped when expected state is `None`; mismatched or missing state rejected when expected value is given | Always pass the stored state and assert it is non-empty |
| Authlib 1.8.0 / oauthlib 4.0.0 client parse | `iss` parameter returned but never compared | Application must check `iss` |
| Python `fnmatch("https://attacker.example/.somesite.example/", "https://*.somesite.example/*")` | True | Wildcard redirect patterns leak codes |
| `startswith("https://app.example.com")` | True for `https://app.example.com.evil.net/cb` and `https://app.example.com/cb@evil.net` | Prefix redirect checks leak codes |
