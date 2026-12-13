# Password storage tables

Reference data for the store-and-verify-passwords skill. Numbers are from
the named source on the stated date; local measurements are from one 8-core
Linux test box on 2026-10-07 and only show relative cost.

## Scheme choice

| Situation | Scheme | Minimum settings (source) |
| --- | --- | --- |
| Default for new systems | Argon2id | m=47104 KiB t=1 p=1, or m=19456 t=2 p=1, or m=12288 t=3 p=1, or m=9216 t=4 p=1, or m=7168 t=5 p=1 (OWASP, equivalent trades) |
| Uniform safe choice, lots of memory | Argon2id | t=1, p=4, m=2 GiB, 128-bit salt, 256-bit tag (RFC 9106 first recommended) |
| Uniform safe choice, less memory | Argon2id | t=3, p=4, m=64 MiB, 128-bit salt, 256-bit tag (RFC 9106 second recommended; argon2-cffi 25.1.0 default) |
| Argon2id unavailable | scrypt | N=2^17 r=8 p=1, or 2^16/8/2, 2^15/8/3, 2^14/8/5, 2^13/8/10 (OWASP) |
| Legacy only | bcrypt | cost at least 10, input at most 72 bytes (OWASP) |
| FIPS-140 required | PBKDF2 | HMAC-SHA256 600,000 iterations; HMAC-SHA512 220,000; HMAC-SHA1 1,400,000 legacy only (OWASP) |
| High-entropy random token (API key, session id, recovery code of at least 112 bits) | approved fast hash (SHA-256) | shorter look-up secrets need a salted password hash (NIST SP 800-63B-4) |

Do not use Argon2i for the m=47104/t=1 and m=19456/t=2 rows (OWASP).

## Local measurements (relative only)

| Setting | Time per call |
| --- | --- |
| Argon2id m=19456 t=2 p=1 | about 27 ms |
| Argon2id m=65536 t=3 p=4 (argon2-cffi default) | about 340 ms |
| bcrypt cost 10 | about 83 ms |
| bcrypt cost 12 | about 284 ms |
| PBKDF2-HMAC-SHA256 600,000 | about 134 ms |

Memory at peak: concurrent verifications times m. 50 logins at 64 MiB is
about 3.2 GiB; 50 at 19 MiB is about 0.95 GiB.

## Input-handling hazards

| Hazard | Mechanism | Test |
| --- | --- | --- |
| bcrypt 72-byte limit | Bytes past 72 are ignored or rejected depending on library; pyca/bcrypt 5.0.0 raises `ValueError` | Two passwords equal in the first 72 bytes must not both verify; 64 code points of 3-byte UTF-8 (192 bytes) must be handled explicitly |
| Concatenated input | bcrypt(userId + username + password): a long prefix pushes the password past byte 72 (Okta advisory, Nov 2024, usernames of 52+ characters) | Hash input contains only the (peppered) password; fuzz long ids and usernames |
| Raw binary pre-hash | C-string implementations stop at the first 0x00; a digest starting with 0x00 equals bcrypt("") (OWASP) | Find two inputs whose digest starts with 0x00 and check they do not cross-verify; pyca/bcrypt 5.0.0 passed this locally |
| Unkeyed pre-hash | bcrypt(base64(sha512(pw))) can be shucked with a leaked sha512(pw) | Pre-hash only with HMAC and a pepper |
| Encoded length | base64(SHA-512) is 88 characters (truncated again by bcrypt); base64(HMAC-SHA384) is 64 | Assert encoded pre-hash length at most 72 |
| Long-password DoS | Some PBKDF2 implementations re-hash long passwords every iteration; Django 2013 (CVE-2013-1443) then capped passwords at 4096 bytes | Hard byte cap before hashing; time a maximum-length input |
| Normalization mismatch | One client sends NFD, another NFC; NIST recommends NFC before hashing | Composed and decomposed forms verify identically on every path |

## NIST SP 800-63B-4 password rules (August 2025)

| Rule | Requirement |
| --- | --- |
| Minimum length | 15 if password is the only factor; 8 if used with another factor |
| Maximum length | at least 64 should be allowed |
| Characters | printable ASCII, space and Unicode should be accepted; each code point counts as one character |
| Composition rules | shall not be imposed |
| Periodic change | shall not be required; force change on evidence of compromise |
| Hints, security questions | shall not be used |
| Blocklist | compare the whole password against breached, dictionary and context words; state the reason on rejection |
| Truncation | verify the entire password, never a subset |
| Managers and paste | allow password managers and autofill; paste should be allowed |
| Storage | salted password hashing scheme, salt at least 32 bits, store scheme and cost per hash; extra keyed hash or encryption with a separately stored key recommended |
| Throttling | at most 100 consecutive failures per authenticator before disabling it |

## Migration patterns

| Starting point | Approach | Caveat |
| --- | --- | --- |
| Modern scheme, weaker parameters | needs-rehash after successful verify; compare-and-set write | Dormant accounts keep old parameters |
| Fast hash (MD5, SHA-x, salted or not) | Wrap now: argon2id(old_hash) with a marker; on next login verify through the wrapper and replace with argon2id(pw) | Wrapped rows are only as strong as the inner hash against shucking; set a reset deadline |
| Reversible encryption | Decrypt and hash in one batch, destroy the key | Treat the key as possibly compromised; consider forced resets |
| Pepper rotation (HMAC) | Store pepper version; keep old peppers until rows rehash on login | Pure HMAC pepper cannot be rotated without passwords |
| Key rotation (encrypted hash) | Decrypt with old key, encrypt with new, no user action | Needs the key in a KMS or HSM |

## Breach check (Have I Been Pwned range API)

- Request `GET https://api.pwnedpasswords.com/range/{first 5 hex of SHA-1}`;
  the response lists 35-character suffixes with counts, matched locally.
- Header `Add-Padding: true` adds dummy suffixes with count 0.
- Example, 2026-10-07: SHA-1 of `password` is
  `5BAA61E4C9B93F3F0682250B6CF8331B7EE68FD8`; suffix
  `1E4C9B93F3F0682250B6CF8331B7EE68FD8` returned count 52,372,427.
- Use on set and change only; decide fail-open or fail-closed and log
  outages; a downloaded local copy avoids the dependency.

## Sources

- OWASP Password Storage Cheat Sheet (algorithms, parameters, pre-hashing,
  shucking, peppers, upgrades).
- NIST SP 800-63B-4, Digital Identity Guidelines: Authentication (2025).
- RFC 9106, Argon2 (Section 4, parameter choice).
- Okta security advisory, AD/LDAP Delegated Authentication, username above
  52 characters (Nov 2024).
- Troy Hunt, Pwned Passwords V2 and k-anonymity (2018); live range API.
- Django security release, CVE-2013-1443 (Sept 2013).
- Local checks with pyca/bcrypt 5.0.0 and argon2-cffi 25.1.0.
