# WebAuthn / passkey decision tables and counterexamples

Companion to `secure-passkey-webauthn-authentication`. Numbers and rules
follow W3C WebAuthn Level 3, FIDO server requirements, NIST SP 800-63B-4
Appendix B (syncable authenticators), passkeys.dev ROR, web.dev iframe /
conditional UI notes, and Yubico account-recovery guidance. "Lab n" maps to
the author's own checks (40/40); the test file is not part of this library.

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| WebAuthn create/get verification, challenge, origin/rpId, flags, signCount, attestation, credential records, passkey UX (conditional UI, ROR, iframes), recovery strength for passkeys | **this skill** |
| Password hash / verify / NIST length-blocklist | `store-and-verify-passwords` |
| Opaque session ID, fixation regeneration, cookie flags, idle/absolute timeout, revoke | `secure-session-management` |
| OAuth/OIDC code, PKCE, redirect, refresh rotation | `secure-oauth-authorization-flows` |
| JWT alg/signature/aud/iss/exp | `verify-jwt-tokens` |

## RP verification checklist (assertion)

| Step | Rule | Failure if skipped |
| --- | --- | --- |
| Challenge | Server-minted, CSPRNG, single-use, TTL, ceremony-bound | Replay |
| `clientDataJSON.type` | `webauthn.get` (or create) | Ceremony confusion |
| `clientDataJSON.origin` | Exact allowlist match | Phishing acceptance |
| `clientDataJSON.crossOrigin` / `topOrigin` | Enforce when iframe expected | Unexpected embedder |
| `authData.rpIdHash` | SHA-256(configured rpId) | Cross-RP use |
| UP flag | Require at login; at registration skip it only for `mediation: "conditional"` | Silent / no gesture |
| UV flag | Required or compensate for AAL2 MFA | Single-factor only |
| BE / BS flags | BS without BE is invalid; BE must match the stored value | Wrong policy decisions |
| Signature | Over authData followed by clientDataHash, with stored public key | Impersonation |
| signCount | Skip if both 0; otherwise clone signal if reported <= stored | Lockouts or missed clones |
| Credential lookup | id -> one user; unknown id => fail | Enumeration / takeover |

## signCount policy

| Stored | Reported | Action |
| --- | --- | --- |
| 0 | 0 | Skip (synced / unsupported) |
| N | M > N | Accept; store M |
| N > 0 | M > 0 and M <= N | Clone signal (flag; avoid hard-fail UX) |
| N > 0 | 0 | Clone signal as well: the standard compares as soon as one value is nonzero (flag; avoid hard-fail UX) |

## NIST syncable vs device-bound

| Property | Syncable multi-device passkey | Device-bound (BE=0) |
| --- | --- | --- |
| Key exportable | Yes (sync fabric) | No (when truly hardware-bound) |
| Max AAL (NIST) | AAL2 (with Appendix B controls) | AAL3 candidate if other AAL3 rules met |
| BE flag | 1 | 0 |
| Typical signCount | 0 | Incrementing |
| Public consumer attestation | Often unavailable; do not block | Still often none in consumer |

## Attestation conveyance

| Preference | When | Note |
| --- | --- | --- |
| `none` | Consumer / public | Privacy; NIST: missing attestation should not block public syncable |
| `indirect` | Privacy-friendly attest | Anonymization CA possible |
| `direct` / `enterprise` | Workforce allowlists | Verify statement + AAGUID/MDS |

## Related Origin Requests

| Rule | Detail |
| --- | --- |
| Document | `https://<rp-id>/.well-known/webauthn` JSON `{ "origins": [ ... ] }`, served as `application/json` |
| Prefer | Federation to a single login origin when possible |
| Label budget | Clients must support at least 5 unique registrable-origin labels; none is known to support more |
| Store | Persist rpId used at registration for fallback flows |

## Cross-origin iframe

| Control | Required |
| --- | --- |
| Parent `Permissions-Policy: publickey-credentials-get=(...)`, for registration `publickey-credentials-create=(...)` | Yes |
| iframe `allow="publickey-credentials-get"` (and/or create) | Yes |
| Transient activation for cross-origin **create** | Yes |
| Server checks `crossOrigin` + `topOrigin` allowlist | Yes; Safari sends no `topOrigin` (May 2026), so add CSP `frame-ancestors` |

## Recovery (Yubico)

| Approach | Preserves phishing resistance? |
| --- | --- |
| Second passkey / hardware key with `excludeCredentials` | Yes |
| Step-up with existing AAL2 authenticator then add key | Yes |
| Email magic link / SMS / password-only re-register | No -- weakens the passkey |

## Counterexamples (lab-backed)

| Anti-pattern | What breaks | Lab |
| --- | --- | --- |
| Reuse challenge | Replay | consume/reuse |
| Wrong ceremony type on challenge | Cross-ceremony | wrong_ceremony |
| Accept evil origin | Phishing | origin_phish |
| Hard-fail signCount 0/0 | Synced passkey lockout | both_zero_skip |
| Ignore UV for AAL2 MFA claim | Single-factor | uv_missing |
| Require attestation on consumer | Fallback to phishable | attestation_consumer |
| Re-bind credential id to another user | Account takeover | cred_id_unique |
| Password email recovery only | Weakest-link | recovery_password |
| Iframe without allow | Feature blocked / unsafe | iframe_needs_allow |
| Skip topOrigin | Hostile embedder | top_origin_wrong |
| Syncable at AAL3 | NIST violation | syncable_not_aal3 |
