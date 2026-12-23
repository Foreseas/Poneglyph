---
name: implement-rfc-7636-pkce-for-public-oauth-clients
description: "use this when implementing OAuth 2.0 Authorization Code login in a single-page web app (SPA), mobile app, or desktop CLI (public clients that cannot keep a `client_secret`) using RFC 7636 PKCE with `S256` to stop authorization-code interception attacks. Not for deprecated Implicit Flow."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "security, oauth2, pkce, authentication, api"
  example-task: "Generate a 32-byte CSPRNG `code_verifier`, send its Base64URL SHA-256 `code_challenge` (`S256`) on `/authorize`, and redeem the code on `/token`."
---
# Implement RFC 7636 PKCE for public OAuth clients

## When to use / not
- Use on EVERY OAuth 2.0 Authorization Code flow (public SPAs, native mobile, CLI, and confidential clients per OAuth 2.0 Security BCP RFC 9700).
- Never use the deprecated OAuth 2.0 Implicit Flow (`response_type=token`) or `code_challenge_method=plain` in production; never embed a static `client_secret` inside browser JS or mobile app binaries.

## Steps
1. **Generate a fresh high-entropy `code_verifier` per login attempt:** draw **32 random bytes** (yields exactly 43 Base64URL chars without padding; up to 96 bytes stays within RFC 7636's 43–128 char range) from a CSPRNG (`crypto.getRandomValues` / `os.urandom`).
2. **Derive `code_challenge` using `S256` (never `plain`):** compute `BASE64URL(SHA256(ASCII(code_verifier)))` (no `=` padding, `+` -> `-`, `/` -> `_`).
3. **Store `code_verifier`, `state`, and (for OIDC login) `nonce`, then redirect to `/authorize`:** distinguish plain OAuth 2.0 authorization from OpenID Connect authentication—send `response_type=code`, `client_id`, exact `redirect_uri`, `scope` (include `openid` + fresh random `nonce` for OIDC), `state`, `code_challenge`, and `code_challenge_method=S256`; on native apps use the system browser, never an embedded WebView.
4. **Validate callback, exchange `code` + `code_verifier` at `/token`, and harden browser SPAs:** verify `state` (and `iss` per RFC 9207 if supported), clear `code`/`state` from the browser URL via `history.replaceState`, exchange `code` + `code_verifier` (verify CORS on direct SPA token calls, or prefer a Backend-for-Frontend using `HttpOnly; Secure; SameSite=Lax` cookies so browser JS never holds tokens), delete `code_verifier`, and for OIDC validate the full ID token (signature, `iss`, `aud`, `exp`, `nonce`) with a vetted library.
5. **Enforce strict server-side PKCE verification (if running the auth server):** require `code_challenge_method=S256`, compute `S256(code_verifier)` on `/token`, compare in constant time against the stored challenge, and invalidate the authorization code after a single use.

## Pitfalls
- Leaving standard Base64 padding (`=`) or `+`/`/` characters in `code_challenge` instead of URL-safe Base64URL encoding, causing `invalid_grant` errors.
- Reusing a static `code_verifier` across sessions or storing tokens carelessly in XSS-exposed `localStorage` without CSP hardening.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
