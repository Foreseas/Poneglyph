# Password hashing pitfalls

Background for the store-and-verify-passwords skill: why each rule exists,
with sources and versions. Sources: OWASP Password Storage Cheat Sheet
(read 2026-12-12), NIST SP 800-63B-4, RFC 9106, pyca/bcrypt changelog
(5.0.0 raises ValueError for input over 72 bytes; earlier versions truncated
silently), Okta bcrypt cache-key advisory (November 2024).

The threat is offline guessing after the hash table leaks. Anyone holding a
hash can test candidate passwords as fast as the hash runs, so the only
levers are making each guess expensive (cost), making each hash unique
(salt), and making the table useless without a second secret (pepper or
key). Fast hashes (MD5, SHA-1, SHA-256, even salted) fail the first lever;
encryption fails differently, because whoever gets the key gets every
password back. OWASP's Password Storage Cheat Sheet and NIST SP 800-63B-4
both require a salted password hashing scheme with a tunable cost; NIST
requires (SHALL) a salt of at least 32 bits and recommends (SHOULD) storing the scheme and cost with
each hash so it can be migrated.

The algorithm order is Argon2id, then scrypt, then bcrypt for legacy, then
PBKDF2 where FIPS-140 is required. OWASP's minimum Argon2id settings are
equivalent trades between memory and passes, for example m=19 MiB, t=2,
p=1 or m=46 MiB, t=1, p=1; scrypt N=2^17, r=8, p=1; bcrypt cost at least
10; PBKDF2-HMAC-SHA256 at 600,000 iterations (SHA-512 220,000). RFC 9106
names two uniformly safe Argon2id choices: t=1, p=4, 2 GiB, and, with much
less memory, t=3, p=4, 64 MiB, both with a 128-bit salt and 256-bit tag.
Library defaults differ: argon2-cffi 25.1.0's `PasswordHasher()` uses the RFC's
second option (t=3, m=65536 KiB, p=4), which verified in about 340 ms per
call on an 8-core test box, against about 27 ms for OWASP's m=19 MiB, t=2,
p=1 on the same box. Choose by measurement, not by copying numbers.

Cost is also your own denial-of-service budget. Memory-hard hashes allocate
m per concurrent verification: 50 parallel logins at 64 MiB need about
3.2 GiB, and an attacker can trigger them for free with wrong passwords.
OWASP's guide is under one second per hash; derive the real budget from
login latency, peak concurrency and host memory, then cap concurrency and
rate-limit before the hash, not after it.

Every input byte must reach the hash. bcrypt only reads the first 72 bytes,
and implementations disagree about what happens past that: pyca/bcrypt
5.0.0 raises `ValueError` (verified locally), while many others truncate
silently. NIST requires verifying the entire password and recommends
allowing at least 64 characters counted as code points, so 64 characters
of a 3-byte UTF-8 script (192 bytes) already exceed bcrypt's input. Okta's
November 2024 advisory shows the general trap: a cache key computed as
bcrypt(userId + username + password) ignored the password once the username
was 52 characters or longer, so cached logins succeeded with any password.
A local reproduction of that layout (20-byte id, 52-byte username,
truncated at 72 bytes) matched a wrong password. Okta fixed it by switching
algorithms; the deeper rule is never to hash a password concatenated with
other fields and never to place anything before it.

Pre-hashing to work around 72 bytes creates two new bugs. A raw binary
digest can contain a zero byte, and C-string implementations stop there, so
every password whose digest starts with 0x00 collides with the empty
string (OWASP); whether your library does this must be tested, since
pyca/bcrypt 5.0.0 hashed NUL-prefixed digests correctly in a local test.
And bcrypt(base64(sha512(password))) is only as strong as the fast hash if
that unsalted fast hash leaks anywhere else (password shucking): the
attacker cracks the fast hash and confirms it against bcrypt. Several
published agent skills recommend exactly this unkeyed SHA-256 pre-hash.
OWASP's safe form is bcrypt(base64(HMAC-SHA384(password, pepper))), which
is 64 characters, under the limit; base64 of SHA-512 is 88 characters and
gets truncated again.

A pepper or key separates "database leaked" from "everything leaked". NIST
recommends an extra keyed hash or encryption with a secret kept apart from
the hashes, ideally in an HSM or KMS. A keyed hash (HMAC) cannot be rotated
without every user's password, so changing it means resets unless you
store a pepper version and keep old peppers. Encrypting the finished hash
with a managed key can be rotated by decrypt and re-encrypt without users.

Upgrades happen at login. Store a self-describing string (PHC format such
as `$argon2id$v=19$m=19456,t=2,p=1$salt$hash`, or bcrypt's `$2b$12$...`),
dispatch verification on its prefix, and after a successful verify call the
library's needs-rehash check; argon2-cffi's `check_needs_rehash` returned
true for a hash made with weaker parameters. For rows that never log in,
OWASP lists two options: expire and force reset, or wrap the old hash
(argon2id(md5_hash)) and replace it with a direct hash on next login.
Wrapped hashes stay weaker than direct ones because the inner fast hash can
be shucked.

Password rules come from NIST SP 800-63B-4 (2025): at least 15 characters
for password-only accounts and at least 8 where the password is one of two
factors; allow at least 64; accept printable ASCII, space and Unicode,
normalize Unicode with NFC before hashing new-scheme hashes (never before verifying a legacy hash that was computed without it); no composition rules, no
periodic forced changes (but force a change on evidence of compromise), no
hints or security questions; allow paste and password managers; check the
whole candidate against a blocklist of breached, common and context words
(service name, username) and explain the rejection; limit consecutive
failures to at most 100 per account. Have I Been Pwned's range API is the
usual breach list: send the first 5 hex characters of the SHA-1 and match
the returned suffixes locally (k-anonymity); the `Add-Padding: true` header
adds dummy entries with count 0 so response size does not leak the prefix.
On 2026-10-07 the suffix for `password` came back with a count of
52,372,427.

Not every secret is a password. Random high-entropy tokens such as API
keys, session ids and recovery codes of at least 112 bits can be stored
under a fast approved hash and looked up by it; NIST requires a salted
password hashing scheme only for shorter look-up secrets. Running Argon2id
on a 256-bit API key adds latency without security.

## Library notes (check the installed version)

- pyca/bcrypt 5.0.0 and later: `hashpw` raises `ValueError` above 72 bytes; code that relied on silent truncation breaks on upgrade.
- passlib 1.7.4 (2020) probes bcrypt with a long test password at backend load; with bcrypt 5.x that probe is reported to fail. Since 2026-11 the PyPI name `passlib` publishes 1.9.x releases from a fork (notypecheck/passlib). Pin and test the pair you deploy, or call argon2-cffi or bcrypt directly.
- argon2-cffi 25.1.0: `PasswordHasher()` defaults to RFC 9106 low-memory (t=3, m=64 MiB, p=4); `check_needs_rehash(hash)` drives upgrades.
- Spring Security: `PasswordEncoderFactories.createDelegatingPasswordEncoder()` stores `{id}hash`, verifies legacy ids and supports upgrade; a hash without a prefix fails unless a default for unmatched ids is set.
- PHP: `password_hash`/`password_verify`/`password_needs_rehash`; bcrypt input is limited to 72 bytes.
