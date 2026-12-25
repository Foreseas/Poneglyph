---
name: secure-passkey-webauthn-authentication
description: "Design and verify WebAuthn / passkey login as a Relying Party: mint single-use CSPRNG challenges bound to create|get, validate clientDataJSON origin and authenticatorData rpIdHash, treat signCount as optional clone signal (synced passkeys report 0 -- never hard-fail both-zero), enforce User Present vs User Verified for AAL2 multifactor, choose attestation conveyance (none for consumer, direct/enterprise for workforce), map credential IDs uniquely to accounts, keep recovery at least as strong as the passkey (multi-credential + excludeCredentials), support conditional UI autofill, gate cross-origin iframes with Permissions-Policy and topOrigin checks, and use Related Origin Requests (/.well-known/webauthn, <=5 labels) when federation is impossible. Cross-links passwords, sessions, OAuth, JWT. Python lab 40/40."
metadata:
  version: "1.0.2"
  tags: "webauthn, passkeys, passkey, fido2, ctap2, public-key-credential, relying-party, rp-id, rpid, origin-binding, challenge, challenge-binding, single-use-challenge, clientdatajson, authenticatordata, signcount, signature-counter, cloned-authenticator, user-presence, user-verification, uv-flag, up-flag, attestation, attestation-conveyance, aaguid, credential-id, user-handle, discoverable-credential, resident-key, conditional-ui, autofill, mediation-conditional, related-origins, related-origin-requests, well-known-webauthn, cross-origin-iframe, permissions-policy, publickey-credentials-get, publickey-credentials-create, top-origin, backup-eligible, backup-state, syncable-authenticator, device-bound-passkey, nist-800-63b, sp-800-63b-4, aal2, aal3, account-recovery, excludecredentials, phishing-resistant, w3c-webauthn"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our SPA adds passkeys with @simplewebauthn/server. Registration stores the public key but reuses challenges across tabs, rejects every iCloud passkey because signCount stays 0, recovery is email-reset of the password then re-register, and shop.example.co.uk cannot use the shopping.com passkey. Design challenge binding, origin/rpId checks, signCount policy, UV for AAL2, attestation choice, multi-credential recovery, related origins or federation, and the tests."
  resources: "references/webauthn-passkey-tables.md"
  status: "verified"
  verified-by: "compared WebAuthn Level 3 (Recommendation of 25 August 2026, sections 4, 5.1, 7.1, 7.2 and 13), the FIDO server requirements, NIST SP 800-63B-4 on AAL3 and syncable authenticators, passkeys.dev, web.dev, MDN, Chrome's notes and Yubico's recovery page"
  sources-checked: "2026-12-25"
  not-checked: "no registration or login was run in a browser; the author's 40 lab checks were not run again"
---

# Secure passkey WebAuthn authentication

Use when designing or reviewing **passkey / WebAuthn registration and
assertion** as a Relying Party (RP): browser `navigator.credentials.create`
/ `get`, platform or roaming authenticators, synced multi-device passkeys,
device-bound security keys, conditional UI autofill, and related-origin or
iframe deployments. Also use for pen-test findings about challenge reuse,
wrong origin acceptance, hard-failing `signCount`, weak recovery that
re-introduces phishing, or missing UV checks. Inputs are RP ID and allowed
origins, discoverable vs server-side credentials, AAL target (NIST),
attestation policy, recovery story, whether multiple brand/ccTLD origins
share accounts, and whether auth runs in a cross-origin iframe. Produce
ceremony options, server verification steps, credential-record schema,
recovery controls, and tests.

**Cross-skill ownership.** Hashing a human-chosen password is
`store-and-verify-passwords`. Lifecycle of the **opaque session** after
login (fixation-safe regeneration, cookie flags, idle/absolute timeouts,
revoke) is `secure-session-management`. Authorization-code / PKCE /
redirect / refresh is `secure-oauth-authorization-flows`. Verifying a
self-contained JWT bearer is `verify-jwt-tokens`. **This skill owns the
WebAuthn public-key credential ceremonies and RP verification of
attestation/assertion** (challenge, origin, rpId, flags, counters,
attestation, credential mapping, passkey UX features, recovery strength).

## Knowledge that changes decisions

- **Phishing resistance comes from origin-bound signatures, not from
  "passwordless" branding.** The authenticator signs over
  `clientDataJSON` (type, challenge, **origin**, crossOrigin/topOrigin)
  and `authenticatorData` (SHA-256(**rpId**), flags, signCount). The RP
  MUST reject mismatches. An attacker site cannot replay a signature
  minted for `https://bank.example` (W3C WebAuthn Level 3; FIDO server
  requirements). Lab: origin + rpIdHash checks.
- **Challenges are single-use, server-minted, high entropy.** Issue with a
  CSPRNG (prefer >=16 bytes / 128 bits), store server-side with ceremony
  type and short TTL, **consume atomically** on successful verify.
  Client-stored or reused challenges enable replay (FIDO server MUST use
  random challenges per ceremony). Lab 1-4.
- **RP ID scopes the credential; origin is what the user sees.** Default
  RP ID is the caller origin effective domain; it may be a registrable
  domain suffix (`login.example.com` -> `example.com`). Separating them
  lets one credential work on subdomains of that RP ID. Cross-brand or
  ccTLD hosts need **Related Origin Requests** or federation -- not a
  looser origin check (WebAuthn L3; passkeys.dev ROR). Lab related-origin
  cases; label budget <=5 unique registrable-origin labels.
- **`signCount` is optional clone detection, not a login gate for
  passkeys.** Hardware authenticators increment a 32-bit counter; a
  decrease can signal cloning. **Synced passkeys (iCloud / Google Password
  Manager / similar) commonly report 0 forever.** If stored and reported
  are both 0, skip the check. As soon as **either one is nonzero**, the
  reported value must be greater than the stored one; otherwise raise a
  clone signal (WebAuthn §7.2). A stored 57 followed by a reported 0 counts
  too: do not wave it through as "counter not supported". The standard
  calls it a signal, not proof, so prefer flag-for-review over hard reject.
- **User Present (UP) vs User Verified (UV) are different factors.** UP is
  a presence gesture (touch). UV is local PIN/biometric activation.
  NIST SP 800-63B-4 syncable appendix: verifiers SHOULD confirm UP; SHALL
  prefer UV and inspect the flag. Without UV, treat as **single-factor
  cryptographic** and add an RP memorized secret (or reject if policy
  requires multifactor). Lab UP/UV.
- **Syncable authenticators reach AAL2, not AAL3.** NIST: keys in a sync
  fabric are exportable, and AAL3 requires a **non-exportable** key, so
  synced passkeys do not qualify. Use BE (backup
  eligible) / BS (backup state) flags for policy; for public apps, do not
  block on BS for UX. Device-bound (BE=0) hardware keys are the AAL3
  path when other AAL3 requirements are met.
- **Attestation is a product/privacy trade-off.** `none` (or stripped
  direct) protects consumer privacy and avoids blocking signup when
  consumer authenticators lack useful attestation. `direct` /
  `enterprise` fit workforce allowlists via AAGUID / MDS. Requiring
  attestation on public consumer apps often pushes users to weaker
  phishing-prone methods (NIST syncable guidance). Lab attestation
  policy.
- **Credential ID maps to exactly one account.** Store
  id, publicKey, signCount, transports, uvInitialized, backupEligible,
  backupState, rpId (WebAuthn credential record). Credential IDs must be
  **globally unique** in your DB -- re-pointing an existing id to another
  user is account takeover. Discoverable (resident) credentials enable
  usernameless / conditional UI; server-side credentials need
  `allowCredentials` after identifier-first.
- **Account recovery is usually the weak link.** Yubico: overall strength
  equals the weakest step; provisioning a phishing-resistant credential
  via a phishable shared secret **negates** much of its value. Prefer
  registering **multiple** credentials on different authenticators with
  `excludeCredentials`; keep a phishing-resistant recovery path. Lab
  recovery strength + excludeCredentials.
- **Conditional UI (autofill) is mediation, not a security bypass.** On
  load, `get({ mediation: "conditional", publicKey })` waits for autofill
  selection; still verify assertion fully. Check
  `isConditionalMediationAvailable` / client capabilities first
  (passkeys.dev; web.dev).
- **Cross-origin iframes need dual permission and server topOrigin
  checks.** Embedder: iframe `allow="publickey-credentials-get|create"`.
  RP response: `Permissions-Policy` allowlist. For create, transient
  activation is required. Verify `clientDataJSON.crossOrigin` and
  `topOrigin` against authorized parents (WebAuthn L3; web.dev iframes).
  Safari does not send `topOrigin` (as of May 2026), so also restrict the
  parents with CSP `frame-ancestors`.

## Method

1. Fix **RP ID** and an explicit **allowed origins** set (plus related
   origins document if using ROR). Prefer one login origin + federation
   over ROR when possible.
2. Registration: mint challenge; set `pubKeyCredParams` to EdDSA (-8),
   ES256 (-7) and RS256 (-257), the standard's list for a wide range of
   authenticators;
   choose `residentKey` / discoverable policy; set
   `userVerification` to `preferred` or `required` for AAL2; set
   `attestation` per product; pass `excludeCredentials` for the user;
   opaque `user.id` (<=64 bytes, no PII).
3. Verify attestation response: consume challenge; check type
   `webauthn.create`; origin allowlist; rpIdHash; UP (and UV per policy);
   reject BS without BE; reject a credential ID that any user already has;
   parse/store credential public key + id; record BE/BS; apply
   attestation policy. Skip the UP check only for registrations you started
   with `mediation: "conditional"` (automatic passkey upgrade after a
   password login), where the browser may create the passkey without a
   gesture.
4. Authentication: mint challenge; empty `allowCredentials` for
   discoverable/conditional UI, or populate after identifier-first;
   verify assertion signature with stored key; consume challenge; origin
   + rpIdHash; UP/UV; apply signCount policy; update BS/uvInitialized. While
   `uvInitialized` is false, the first UV flag does not count as a second
   factor yet: ask for another factor before you set it to true.
5. After success, mint a **server session** per
   `secure-session-management` (do not treat the assertion as a long-lived
   session token).
6. Ship **multi-credential** management UI, revoke, and recovery that does
   not fall back to phishable-only reset for high-value accounts. After a
   revoke or rename, call `PublicKeyCredential.signalAllAcceptedCredentials`
   or `signalCurrentUserDetails` where the browser has them, so that the
   passkey manager stops offering dead entries.
7. If embedding auth: configure Permissions-Policy + iframe allow; enforce
   topOrigin server-side.
8. Prove with tests covering labs: challenge reuse, wrong origin, signCount
   both-zero accept, signCount falling to 0 flagged, UV policy, cred-id
   uniqueness, recovery strength, ROR label count, iframe topOrigin.

## Failure modes

"Lab" numbers name the author's own local tests; the test files are not part
of this library.

- **Reuse or client-echo challenges** -- assertion replay (lab 1-2).
- **Skip origin / rpIdHash checks** -- phishing RP accepts foreign
  ceremony (lab 5-8).
- **Hard-fail when signCount is 0** -- locks out synced passkeys (lab
  14-18).
- **Ignore UV while claiming AAL2 multifactor** -- single-factor crypto
  only (lab 19-21).
- **Require consumer attestation** -- signup failure -> weaker auth
  (lab 22-23).
- **Reassign credential ID across users** -- account takeover (lab 24).
- **Email/password recovery as only path** -- restores phishing (lab
  27-28; Yubico).
- **ROR without well-known list / over 5 labels** -- client rejects or
  abuse surface (lab 11-13).
- **Iframe get/create without policy + allow, or no topOrigin check** --
  clickjacking / unexpected parent (lab 29-32).
- **PII in userHandle** -- privacy violation (WebAuthn; lab 35-36).
- **Accept syncable passkeys at AAL3** -- violates NIST non-exportability
  (lab 37-39).

## Application rules

- Prefer **secure-passkey-webauthn-authentication** when the bug is *how
  passkeys/WebAuthn credentials are created, asserted, stored, or
  recovered*.
- Prefer **store-and-verify-passwords** when the bug is *password hash /
  verify / policy*.
- Prefer **secure-session-management** when the bug is *post-login session
  cookie lifecycle*.
- Prefer **secure-oauth-authorization-flows** when the bug is *OAuth/OIDC
  code, redirect, PKCE, refresh*.
- Prefer **verify-jwt-tokens** when the bug is *JWT alg/aud/iss/exp
  verification*.

## References

Decision tables, verification checklist, ownership map:
`references/webauthn-passkey-tables.md`.

## Sources

- W3C Web Authentication Level 3 (Recommendation 25 August 2026) --
  https://www.w3.org/TR/webauthn-3/
- FIDO Alliance: WebAuthn Level 3 is a W3C Recommendation --
  https://fidoalliance.org/webauthn-level-3-is-now-a-w3c-recommendation/
- FIDO Server Requirements (WebAuthn L3 / CTAP2.3) --
  https://fidoalliance.org/specs/fidoserver/fido-server-v2.3-rd-20251023.html
- NIST SP 800-63B-4 Syncable Authenticators (Appendix B) --
  https://pages.nist.gov/800-63-4/sp800-63b/syncable/
- NIST SP 800-63B-4 AAL --
  https://pages.nist.gov/800-63-4/sp800-63b/aal/
- passkeys.dev Related Origin Requests --
  https://passkeys.dev/docs/advanced/related-origins/
- passkeys.dev Bootstrapping / conditional UI --
  https://passkeys.dev/docs/use-cases/bootstrapping/
- web.dev Passkey form autofill (conditional UI) --
  https://web.dev/articles/passkey-form-autofill
- web.dev Passkeys within iframes --
  https://web.dev/articles/webauthn-within-iframe
- MDN Authenticator data (rpIdHash, signCount, flags) --
  https://developer.mozilla.org/en-US/docs/Web/API/Web_Authentication_API/Authenticator_data
- MDN Web Authentication API (Permissions-Policy) --
  https://developer.mozilla.org/en-US/docs/Web/API/Web_Authentication_API
- Yubico WebAuthn Developer Guide: Account Recovery --
  https://developers.yubico.com/WebAuthn/WebAuthn_Developer_Guide/Account_Recovery.html
- Chrome: Related Origin Requests and hints --
  https://developer.chrome.com/blog/passkeys-updates-chrome-129
