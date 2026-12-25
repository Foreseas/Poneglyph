---
name: store-and-verify-passwords
description: "Use this when designing sign-up or login, choosing or tuning a password hash (Argon2id, scrypt, bcrypt, PBKDF2), migrating a legacy column such as md5, sha1 or sha256(password + email) without forced resets, wrapping old hashes, adding a pepper, storing reset tokens or API keys, or reviewing truncation, user-enumeration and timing findings. Stores, verifies and migrates user passwords so a leaked database stays expensive to crack and no existing user gets locked out. Gives the decision rules, the legacy state machine and the tests that models usually miss: byte-exact legacy verification, the salt-field trap, NFC only on new hashes, bcrypt 72-byte and NUL pitfalls, safe concurrent upgrades that re-verify when the compare-and-set loses."
metadata:
  version: "1.1.2"
  tags: "password-hashing, password, passwords, password-storage, store-passwords, hash-passwords, password-hash, verify-password, password-verification, login, sign-in, sign-up, registration, authentication, credential-storage, credentials, argon2, argon2id, argon2i, argon2d, rfc-9106, scrypt, rfc-7914, bcrypt, bcrypt-72-bytes, bcrypt-truncation, bcrypt-cost, work-factor, cost-factor, pbkdf2, pbkdf2-hmac-sha256, fips-140, sp-800-132, sha256-password, md5-password, sha1-password, fast-hash, unsalted-hash, salt, salting, per-user-salt, pepper, peppering, hmac-pepper, keyed-hash, secret-key-hsm, kms, phc-string, modular-crypt-format, dollar-2b, hash-format, needs-rehash, rehash-on-login, upgrade-password-hashes, legacy-hash-migration, layered-hash, hash-wrapping, password-shucking, pre-hashing, prehash, null-byte, nul-byte, cache-key, okta-bcrypt, constant-time-compare, timing-attack, user-enumeration, account-enumeration, dummy-hash, login-dos, long-password-dos, max-password-length, password-length, minimum-length, nist-800-63b, sp-800-63b-4, composition-rules, password-complexity, password-rotation, password-expiry, password-blocklist, breached-passwords, pwned-passwords, have-i-been-pwned, hibp, k-anonymity, range-api, password-manager, paste-password, unicode-password, nfc-password, api-key-hashing, token-hashing, one-way-hash, one-time-token, token-storage, recovery-codes, reset-token, encrypt-passwords, reversible-password, plaintext-password, password-logging, credential-stuffing"
  requires: "code-reading, test-execution"
  example-task: "Our app stores passwords as sha256(password + email), users can change their email, and we cannot force two million resets. Design the migration to Argon2id, the stored format, the login flow, reset-token storage and the tests."
  resources: "references/password-storage-tables.md, references/legacy-hash-migration.md, references/hashing-pitfalls.md"
  status: "verified"
  verified-by: "compared algorithms, parameters, bcrypt limits, pre-hashing, pepper, migration, reset and password rules against the OWASP Password Storage and Forgot Password cheat sheets, NIST SP 800-63B-4, RFC 9106, the pyca/bcrypt README and changelog, the argon2-cffi, Spring Security, passlib and PHP docs, the Django 2013 security release, the Okta advisory, Troy Hunt's Pwned Passwords V2 article and the Have I Been Pwned API docs"
  sources-checked: "2026-12-25"
  basis: "OWASP Password Storage and Forgot Password cheat sheets, pyca/bcrypt changelog, Spring Security password-storage docs, read 2026-12-12; earlier local measurements in the tables file; blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 17/20 without and 18/20 with the previous version"
  not-checked: "library behaviour other than pyca/bcrypt 5.x and argon2-cffi 25.1.0; Django and ASP.NET Identity default iterations; the local timing and bcrypt NUL-byte measurements were not repeated"
---

# Store and verify passwords

Inputs: every stored hash variant with row counts, the exact legacy code
(concatenation order, separator, encoding, case handling of any salt field),
every service that verifies the column, login latency budget, peak
concurrent logins and memory, FIPS needs, where a secret can live outside
the database. Output: scheme and measured parameters, stored format, verify
and upgrade flow, migration states, token storage, tests.

## Decision rules

- New hashes: Argon2id via the language's maintained high-level library; PBKDF2-HMAC-SHA256 only when FIPS validation is required; scrypt if Argon2id is unavailable; bcrypt only for legacy systems (72-byte limit). Never a hand-built construction.
- Parameters: start at an OWASP minimum (Argon2id m=19 MiB, t=2, p=1), then measure one verify on production hardware and a load test at peak concurrency; memory = m x concurrent verifies. Cap concurrent hashing (semaphore) and rate-limit before the hash. Library defaults differ by 10x (see tables), so never copy one blindly.
- Hash the password alone. Never concatenate ids, usernames or emails into a new hash, cache key or remember-me key (bcrypt reads 72 bytes, so trailing input vanishes).
- Store a self-describing string (PHC `$argon2id$v=19$m=...` or `{id}` prefix as in Spring's DelegatingPasswordEncoder) plus a scheme and pepper version; read parameters from the string, never from code, but validate algorithm, version, length and upper bounds for memory, iterations and parallelism before verifying.
- Pepper: HMAC with a key from a KMS or secret store, or encrypt the finished hash with a managed key (rotatable without users). Never in the same database, backup or repo.
- Random tokens (reset links, API keys, session ids, recovery codes, at least 112 bits): store SHA-256(token), not a password hash; reset tokens and recovery codes are single use with a short expiry; API keys and session ids get their own expiry, revocation and rotation; invalidate all plaintext tokens at rollout.

## Legacy migration: rules models get wrong

- Verify every legacy format byte-for-byte as the old code computed it: same concatenation, encoding (hex vs raw digest), case of the salt field, no NFC, no trimming, no new length checks. Apply the new input rules (NFC, max bytes) only when creating or verifying a new-scheme hash; normalization is a property of the scheme version.
- Salt-field trap: a hash over password + email used the email as it was when the password was set. If users could change email without re-hashing, the current email is wrong for some rows. Snapshot the hashing-time value into a `legacy_salt` column from audit history before wrapping; rows without a reliable value go to a forced reset, not a guessed email. Require the current password for email changes and re-hash then.
- Run three states at once and verify all of them: `legacy` (raw fast hash, exists until the wrap batch commits), `wrapped` (Argon2id over the legacy digest), `direct`. Deploy the multi-format verifier before the batch, then wrap in idempotent chunks.
- Wrap over the hex or base64 text of the old digest, never raw bytes (NUL bytes truncate in C-string bcrypt). With bcrypt, keep the inner value under 72 bytes.
- Upgrade on successful login with compare-and-set (`UPDATE ... WHERE id=? AND password_hash=<old>`) so a concurrent password change wins.
- Dry-run before the batch: recompute legacy hashes for fixture users with the old code and require 100 percent matches on a production-shaped copy; watch login success rate per scheme after rollout and stop on a drop.
- Wrapped hashes stay weaker (the fast inner hash can be cracked if it leaks elsewhere): delete old values from replicas and exports, set a deadline after which still-wrapped rows get a reset.
- Rollback: old code cannot read wrapped rows, so keep the multi-format verifier in every deployable version.

Full flow, schema and pseudocode: [legacy hash migration](references/legacy-hash-migration.md).
Truncation, NUL, pre-hash, normalization, enumeration and policy details:
[hashing pitfalls](references/hashing-pitfalls.md). Parameters and
measurements: [password storage tables](references/password-storage-tables.md).

## Verify flow (every login)

1. Apply a request ceiling per account and source before any hashing, check the byte cap, load the user, then apply scheme-specific limits after dispatch (a legacy scheme may need a looser byte cap).
2. Unknown user: verify against a fixed dummy hash with current parameters; same error and timing as a wrong password. A failed check on a fast legacy scheme must do the same extra work (an Argon2 verify), and each scheme's failure path gets its own timing test.
3. Dispatch on scheme prefix; compare only through the library's verify, never `==`.
4. On success, if scheme, parameters (needs-rehash) or pepper version are old, re-hash the just-verified password and write with compare-and-set.
5. If the compare-and-set updates 0 rows, the hash changed meanwhile (password change or reset): reload the row and verify the password again against the current hash before granting the login; never log the user in on the stale verification.

## Tests that must exist

- Fixture per legacy variant from the real old code verifies, then becomes direct; wrong password changes nothing.
- User whose email changed after the hash was set still logs in (or is routed to reset), never silently locked out.
- NFD input against a legacy hash verifies exactly as before; NFC-equal input against a new hash verifies.
- Password differing only after byte 72 fails; id or username can never displace the password.
- needs-rehash fires after raising parameters; rehash racing a password change loses, and the old password is then rejected.
- Unknown-user and wrong-password latency distributions overlap; concurrency cap holds under a login flood.
- No password or token appears in logs, traces or responses; reset tokens are stored hashed and single use.

## Boundaries

Lockout and rate-limit design: rate limits skill. Reset and recovery flows:
password reset skill. Unicode profiles: text and Unicode skill. Changing the
column under traffic: live schema migration skill. Done when every stored
variant verifies, upgrades safely, and the tests above run in CI.
