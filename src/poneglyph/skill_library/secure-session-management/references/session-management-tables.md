# Session-management decision tables and counterexamples

Companion to `secure-session-management`. Numbers and rules follow the OWASP
Session Management Cheat Sheet, NIST SP 800-63B-4 §§2 and 5, OWASP ASVS V3,
WSTG-SESS-03, and RFC 6265bis / draft-ietf-httpbis-layered-cookies. "Lab n"
refers to the author's Python lab (19/19 checks, files not included).

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Session ID entropy, fixation-safe regeneration, cookie Secure/HttpOnly/SameSite/__Host-, idle vs absolute timeouts, server revoke, concurrent sessions, hashed session store | **this skill** |
| Cross-site state-changing requests (Sec-Fetch-Site, Origin, synchronizer token) | `prevent-cross-site-request-forgery` |
| JWT alg/signature/`aud`/`iss`/`exp` verification | `verify-jwt-tokens` |
| OAuth/OIDC code flow, PKCE, redirect, refresh rotation | `secure-oauth-authorization-flows` |
| Password hash (Argon2id, salt, pepper, rehash) | `store-and-verify-passwords` |
| XSS that reads non-HttpOnly cookies or storage | `prevent-cross-site-scripting` |

## Cookie attribute matrix (session ID cookie)

| Attribute / prefix | Required? | Effect if missing |
| --- | --- | --- |
| `Secure` | yes (NIST, ASVS 3.4.1) | Cookie sent on HTTP; MitM fixation/theft |
| `HttpOnly` | yes (ASVS 3.4.2) | `document.cookie` / XSS exfiltration |
| `SameSite=Strict` or `Lax` (explicit) | yes (ASVS 3.4.3) | Browser-default varies; CSRF exposure |
| `__Host-` name + `Path=/` + no `Domain` | yes when possible (ASVS 3.4.4, NIST) | Sibling subdomain can set/override |
| `__Secure-` | only if `Domain` sharing needed | Weaker than `__Host-` |
| Narrow `Path` | yes when co-hosted apps (ASVS 3.4.5) | Broader send scope |
| No URL / query exchange | yes (OWASP) | Logs, Referer, history leak; fixation |

Example:

```http
Set-Cookie: __Host-session=<opaque>; Secure; HttpOnly; Path=/; SameSite=Strict
```

## NIST SP 800-63B-4 reauthentication bands

| AAL | Overall (absolute) timeout | Inactivity (idle) timeout | Reauth after idle (overall still valid) |
| --- | --- | --- | --- |
| AAL1 | SHOULD ≤ 30 days | optional | n/a |
| AAL2 | SHOULD ≤ 24 hours | SHOULD ≤ 1 hour | MAY single factor + session secret |
| AAL3 | SHALL ≤ 12 hours | SHOULD ≤ 15 minutes | full AAL3 authentication |

Activity resets idle only. Successful reauthentication resets both. Either
expiry terminates the session **server-side**. Cookie `Max-Age` is not
enforcement (lab 8–10).

## Privilege changes that require regeneration

| Event | Regenerate + destroy old ID? |
| --- | --- |
| Login (anonymous → authenticated) | mandatory (fixation) |
| Password or primary authenticator change | mandatory |
| Role / permission elevation | mandatory |
| Step-up MFA success | mandatory |
| Logout | invalidate; do not reuse |
| Idle or absolute expiry | invalidate |

## Session store layouts

| Layout | Protects against store read? | Notes |
| --- | --- | --- |
| Raw ID as key + session blob | no | Simple; ACL + encryption mandatory |
| `id` lookup + SHA-256(secret) verifier | yes (read-only dump) | Cookie carries id+secret; constant-time compare (lab 13) |
| Fully self-contained JWT access token | revoke needs denylist/TTL | Not a substitute for interactive session presence (NIST) |

## Counterexamples (lab-backed)

| Anti-pattern | What breaks | Lab |
| --- | --- | --- |
| Keep pre-auth ID after login | Fixation (CWE-384) | 3 |
| Rotate cookie but leave old row | Attacker reuses old ID | 4 |
| Accept client-supplied never-minted ID | Permissive fixation | 5 |
| Missing `__Host-` / `Secure` / `HttpOnly` | Tossing / cleartext / XSS | 6 |
| Session ID in query string | Leak + fixation | 7 |
| Idle only in JS timer | Stolen ID stays valid | 8 |
| Absolute only via cookie Max-Age | Server accepts forever | 9 |
| Logout clears cookie, not store | Stolen copy works | 10 |
| Unlimited silent concurrent sessions | No user visibility of theft | 11–12 |
| Raw secrets in Redis dump | Mass hijack | 13 |
| Timestamp / Math.random ID | Guessable (low entropy) | 1–2 |
| Token in localStorage | XSS exfil | (policy; see OWASP) |
