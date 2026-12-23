# Implement RFC 7636 PKCE for public OAuth clients: background

## Notes
OAuth 2.0 Security Best Current Practice (RFC 9700) mandates PKCE (`S256`) for Authorization Code flows and deprecates Implicit and Resource Owner Password Credentials grants. For browser SPAs, the Backend-for-Frontend (BFF) pattern keeps tokens off browser storage (`localStorage` is vulnerable to XSS) behind `HttpOnly; Secure; SameSite=Lax` session cookies.

## Result format
A standards-compliant RFC 7636 OAuth 2.0 Authorization Code + PKCE (`S256`) flow resistant to code interception.

## Failure cases
- Token endpoint returns `invalid_grant` on PKCE check: verify `SHA-256` is computed over the ASCII string of the Base64URL `code_verifier` (not raw bytes), and strip all `=` padding.
- Mobile app login fails in embedded WebView: OAuth providers (Google, Apple, Microsoft) block embedded WebViews per RFC 8252—switch to system browser tabs.

## Sources (checked 2026-12-23)
- IETF RFC 7636: Proof Key for Code Exchange by OAuth Public Clients (https://datatracker.ietf.org/doc/html/rfc7636)
- IETF RFC 8252: OAuth 2.0 for Native Apps (System Browser & PKCE) (https://datatracker.ietf.org/doc/html/rfc8252)
- IETF RFC 9700: Best Current Practice for OAuth 2.0 Security (https://datatracker.ietf.org/doc/html/rfc9700)
