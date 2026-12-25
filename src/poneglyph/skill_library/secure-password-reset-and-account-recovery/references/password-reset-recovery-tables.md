# Password reset and account recovery tables

Reference data for secure-password-reset-and-account-recovery. Numbers are
quoted from the named standard or framework source; lab numbers refer to
the author's own local tests (Python 3.13, 21/21 passing), which are not part
of this library.

## Secret parameters by recovery artifact

| Artifact | Minimum strength | Lifetime | Storage | Use limit | Source |
| --- | --- | --- | --- | --- | --- |
| Emailed reset link token | CSPRNG, long enough to resist brute force; 128-256 bits is common (`token_urlsafe(32)` = 256) | short; NIST issued recovery code by email <= 24 h; Laravel 60 min; Django 3 days default | hash (SHA-256 fine at >=112 bits, ASVS 6.5.2) or stateless HMAC over user state | single use, older tokens invalidated on reissue | OWASP Forgot Password; ASVS 6.5.2; Laravel; Django |
| Typed code by SMS/voice | >= 6 decimal digits (20 bits, ASVS 6.5.4) | <= 10 min (NIST issued code; ASVS 6.5.5 OOB 10 min) | hashed with salt (short secret, ASVS 6.5.2) | single use; attempt budget per code and per account | NIST SP 800-63B-4 events; ASVS 6.5 |
| Saved recovery code | >= 64 bits from approved RBG | until used | hashed with approved one-way function | invalidate after use, issue replacement, notify | NIST SP 800-63B-4 events |
| Address confirmation code (new recovery email/phone) | same as issued recovery code | same as issued recovery code | hashed | single use | NIST SP 800-63B-4 events |
| Cross-device binding code | >= 40 bits with typed identifier, else >= 112 bits | <= 10 min | - | single use; never over email | NIST SP 800-63B-4 events |
| Initial / activation password from admin | random, meets password policy | short, expires after first use | as password | must not become the long-term password | ASVS 6.4.1, 6.4.6 |

## NIST SP 800-63B-4 recovery combinations

| Account level | Accepted recovery |
| --- | --- |
| Not identity-proofed (max AAL1) | saved recovery code, issued recovery code, or recovery contact |
| AAL2 | two recovery codes from different methods (saved / issued / contact); or one code plus a still-bound single-factor authenticator; or repeated identity proofing |
| AAL3, proofed at IAL1/IAL2 | same as AAL2 |
| AAL3, proofed at IAL3 | biometric comparison against sample from attended proofing |
| Always | notification to all notification addresses (postal when required) with repudiation instructions |

Replacing a forgotten password while another bound authenticator still
works is authenticator binding (Sec. 4.1.2.1), not account recovery.

## Framework defaults worth knowing

| Framework | Token design | Default lifetime | Notes |
| --- | --- | --- | --- |
| Django `PasswordResetTokenGenerator` | `ts36-hmac` over pk, password hash, last_login (seconds), timestamp, email; `salted_hmac` SHA-256, hex truncated `[::2]` | `PASSWORD_RESET_TIMEOUT` 259200 s (3 days) | `constant_time_compare`; `SECRET_KEY_FALLBACKS` accepted; confirm view moves token into session and redirects to `set-password`; `post_reset_login` False by default |
| Django `PasswordResetForm` | lookup `email__iexact`, active users with usable password, then NFKC+casefold re-check | - | mails the stored address (CVE-2019-19844 fix); link domain from Sites framework / `get_host()` -> keep `ALLOWED_HOSTS` strict, or pass `domain_override` |
| Laravel `DatabaseTokenRepository` | `hash_hmac('sha256', Str::random(40), key)`, stored through app hasher (bcrypt) per email | `expire` 60 min | `throttle` 60 s between new tokens; deletes existing rows on create; `auth:clear-resets` prunes |
| Rails 7.1 `generates_token_for` | signed token embedding a block value, e.g. `password_salt&.last(10)` | `expires_in` (none unless set) | changing password changes salt and kills the token; `find_by_token_for`; Rails 8.0 `has_secure_password` adds `password_reset_token` (15 min) by default |
| Devise `recoverable` (3.1+) | raw token mailed, HMAC-SHA256 digest stored in `reset_password_token` | `reset_password_within` 6 h | GitLab CVE-2023-7028 came from GitLab's own change in 16.1.0 (reset through a secondary address), not from Devise's default |

## Cases

| Case | Bug class | Root cause | Fix pattern |
| --- | --- | --- | --- |
| Kettle 2013 / PortSwigger | reset poisoning | link host from `Host` | configured base URL |
| Django CVE-2012-4520 | reset poisoning | `get_host()` accepted `site:x@evil` | strict Host parsing, later `ALLOWED_HOSTS` |
| Django CVE-2019-19844 | recipient confusion | case-insensitive DB match + mail to submitted address | TR36 identifier compare, mail stored address |
| GitLab CVE-2023-7028 (CVSS 10) | recipient confusion | `user[email][]` array, lookup any / mail all | strong params, scalar only, mail verified address |
| Pre-hijacked accounts (USENIX Sec 2022) | persistence after reset | attacker session or pending email change survives | revoke sessions, cancel pending changes on reset |

## Attack -> test map

| Attack | Test that fails on the bug | Lab |
| --- | --- | --- |
| Predictable / short token | length and uniqueness check on generator output | 1 |
| DB read yields live links | dump contains no raw token | 2 |
| Old link still works | token older than TTL rejected | 3 |
| Replay | second consume fails | 4 |
| Parallel replay | N concurrent consumes -> exactly 1 success | 5 |
| Own token + victim uid | user resolved from token row only | 6 |
| Cross-purpose token | verify-email token rejected by reset | 7 |
| Host / XFH poisoning | mailed link host equals configured host for poisoned headers | 8-10 |
| Unicode lookalike email | lookalike does not match or is not mailed | 11 |
| Array / list email | non-scalar identifier -> 400, nothing mailed | 12 |
| Enumeration by text | identical body and status for known and unknown | 13 |
| Enumeration by timing | latency distributions overlap (enqueue for all) | 14 |
| Stale stateless token | HMAC token fails after password/email change and timeout | 15 |
| Referer / history leak | landing GET redirects to token-free URL with no-referrer | 16 |
| Scanner burns link | GET does not consume; POST does | 17 |
| Code brute force | attempt budget enforced per code and account | 18 |
| Attacker keeps access | sessions, sibling tokens, pending email change gone; notification sent | 19 |
| MFA bypass | after reset the next login still asks for the second factor | 20 |
| Email-change takeover | change needs reauth and confirmation code; old address notified | 21 |

## Lab results (2026-10-20)

21 of 21 checks passed in three consecutive runs (own tests, not shipped).
Measured: inline-send timing delta ~30 ms vs ~0 ms enqueue; 6-digit code
success 5.0e-6 with 5 tries, 0.165 per unthrottled hour at 50/s, 0.987
over 24 h; check-then-set consume 2 winners vs 1 for conditional UPDATE.
