# Legacy hash migration

Worked plan for moving a fast legacy hash (example: `sha256(password + email)`)
to Argon2id without forced resets. Based on OWASP Password Storage Cheat
Sheet, section "Upgrading Legacy Hashes" (layering, then replace on next
login), read 2026-12-12; the salt-field and state rules come from review
findings where plausible migrations locked users out.

## 0. Pin down the legacy formula

Read the old code, not the documentation. Record: field order, separator,
string encoding (UTF-8 or platform default), digest output (hex lowercase,
hex uppercase, base64, raw), whether the email was lowercased or trimmed,
whether the password was trimmed or normalized. Write a fixture generator
that calls the old code and keep it in the test suite.

## 1. Schema

| Column | Meaning |
| --- | --- |
| `password_hash` | PHC string or legacy digest; size for future schemes (255+) |
| `password_scheme` | `legacy_sha256_email`, `wrapped_sha256_email_v1`, `argon2id_v1` |
| `legacy_salt` | the email as it was when the legacy hash was computed; NULL for direct rows |
| `pepper_version` | key version used for HMAC or encryption |
| `password_updated_at` | for deadlines and audits |

Fill `legacy_salt` from the email history or audit log for the time of the
last password change. If no reliable value exists, flag the row for a reset
at next login instead of guessing with the current email.

## 2. Order of rollout

1. Deploy the verifier that accepts all three schemes everywhere (every replica and any rollback target); only then switch the writers so new passwords (sign-up, change, reset) are written as `argon2id_v1`.
2. Dry run on a production-shaped copy: recompute legacy digests for fixtures, verify sample wrapped rows, count rows per scheme.
3. Wrap batch: per chunk, in one transaction, `password_hash = argon2id(HMAC(pepper, legacy_hex))`, scheme = wrapped, only where scheme is still legacy (idempotent, restartable). Old digests then disappear from the live table; plan expiry for backups, replicas and exports.
4. Login upgrade to direct (below). Track the share of wrapped rows.
5. Deadline (for example 6 to 12 months): remaining wrapped rows get a reset on next login; remove the raw-legacy code path once no `legacy` row exists.

## 3. Login pseudocode

```text
check rate limit and byte cap
user = load(login)            # unknown -> verify dummy hash, return generic error
match user.scheme:
  argon2id_v1:          ok = argon2.verify(user.hash, hmac(pepper[v], nfc(pw)))
  wrapped_..._v1:       ok = argon2.verify(user.hash, hmac(pepper[v], sha256_hex(pw_raw + user.legacy_salt)))
  legacy_sha256_email:  ok = ct_equal(user.hash, sha256_hex(pw_raw + user.legacy_salt))
if ok and (scheme != argon2id_v1 or needs_rehash or pepper old):
  new = argon2.hash(hmac(pepper[current], nfc(pw)))
  UPDATE users SET password_hash=new, password_scheme='argon2id_v1', legacy_salt=NULL, pepper_version=current
   WHERE id=user.id AND password_hash=user.hash   # loses to a concurrent change
  if rows_updated == 0: reload the user and verify again against the current hash before any session
```

`pw_raw` is the submitted bytes exactly as the old system received them.

## 4. Tokens at cutover

Invalidate all reset and one-time tokens stored in plaintext; new tokens are
32 random bytes, stored as SHA-256, single use, 30 to 60 minutes, newest
invalidates older ones; a reset writes a direct hash and ends all sessions.

## 5. Monitoring and stop signals

Login success rate per scheme, wrapped share over time, reset requests per
day. A drop in success for one scheme after rollout points at a formula or
salt mismatch: roll back the batch flag, keep the multi-format verifier.
