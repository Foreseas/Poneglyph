---
name: prevent-timing-side-channels
description: "Stop secret values from leaking through execution time when verifying MACs, HMAC tags, API keys, session IDs, CSRF secrets, password hashes, or other attacker-chosen bytes against stored secrets. Replace early-exit equality (==, Arrays.equals, memcmp, SequenceEqual) with the language's fixed-time compare (hmac.compare_digest, crypto.timingSafeEqual, crypto/subtle.ConstantTimeCompare, MessageDigest.isEqual, CryptographicOperations.FixedTimeEquals, hash_equals, CRYPTO_memcmp); equalize lengths before compare or reject length mismatches with a fixed-cost dummy path; avoid secret-dependent branches, table indexes and integer division on key material (Intel SIR/SIC/SID; OWASP ASVS 11.2.4); prefer vetted crypto libraries over hand-rolled loops. Distinct from store-and-verify-passwords (hash scheme and login enumeration) and from microarchitectural Spectre mitigations. Python lab proves early-exit byte oracle vs compare_digest."
metadata:
  version: "1.0.4"
  tags: "timing-side-channel, timing-attack, constant-time, constant-time-compare, fixed-time-compare, timing-safe-equal, compare-digest, hmac.compare_digest, crypto.timingSafeEqual, ConstantTimeCompare, MessageDigest.isEqual, FixedTimeEquals, hash_equals, CRYPTO_memcmp, sodium_memcmp, early-exit-comparison, short-circuit-compare, memcmp, secret-comparison, mac-verification, hmac-verify, authentication-tag, api-key-compare, session-token-compare, csrf-token, length-oracle, padding-oracle, lucky-thirteen, kyberslash, asvs-11.2.4, secret-independent-runtime, data-oblivious, side-channel"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our webhook verifier does if hmac.new(secret, body, sha256).hexdigest() == header, the session middleware uses == on raw token strings, and a JWT library falls back to Arrays.equals for the signature. A pen test asked for constant-time comparison everywhere a secret meets attacker bytes. Inventory every secret compare, replace with the language primitive, close length oracles, and add regression tests that prove early-exit equals is gone."
  resources: "references/timing-side-channel-tables.md"
  status: "verified"
  verified-by: "compared Intel's guidance, OWASP ASVS 5.0 11.2.4 and 11.2.5, the documentation of the comparison functions in Python, Node, Go, Java, C#, PHP, Ruby, OpenSSL and libsodium, the KyberSlash and BearSSL pages and PortSwigger's timing research, and measured early exit against fixed-time comparison in Python and Node"
  sources-checked: "2026-12-25"
  not-checked: "the papers by Kocher, Boneh and Brumley and the Lucky Thirteen paper were not opened; the author's lab files are not in this library"
---

# Prevent timing side channels

Use when verifying any secret-bearing value against attacker-controlled
input: HMAC or MAC tags, API keys, session ids, CSRF tokens, password
hashes, encrypted-token digests, webhook signatures, or comparison helpers
inside crypto code. Also use when a review, ASVS finding or pen test
mentions timing attacks, constant-time compare, early-exit `memcmp`,
Lucky Thirteen-style padding timing, or KyberSlash-style secret division.
Inputs are the languages and crypto libraries on every verify path, every
place `==` / `equals` / `memcmp` touches secrets, whether lengths are
attacker-visible, and whether failure responses differ by path. Produce
the sink inventory, the fixed-time primitive per language, the length and
dummy-work rules, and tests that would fail on early-exit equality.

**Cross-skill ownership.** Password *hashing*, PHC format, peppers and
login user-enumeration (dummy hash on unknown user) are
`store-and-verify-passwords`; this skill owns the *comparison* of any
secret bytes and the broader constant-time rules for crypto ops. JWT
structure and algorithm choice are `verify-jwt-tokens`; still compare
signature bytes with a fixed-time helper. Session cookie *lifecycle* is
`secure-session-management`. Hand-rolled crypto algorithms belong in a
vetted library, not application code — prefer that over rewriting AES or
RSA yourself.

## Knowledge that changes decisions

- **Three constant-time principles (Intel software security guidance).**
  For every operation that touches a secret: (1) runtime independent of
  secret values (SIR), (2) code access patterns independent of secrets —
  no secret-dependent branches or jump targets (SIC), (3) data access
  patterns independent of secrets — no secret-indexed table loads (SID).
  Early-exit equality violates (1) and (2); AES S-box lookups indexed by
  key material violate (3). Compilers may re-introduce branches from
  "safe looking" C; verify the emitted code or use a library primitive
  the vendor documents as fixed-time.

- **Early-exit comparison is the common application bug.** A loop that
  returns on the first mismatched byte leaks how many leading bytes
  matched. Against an n-byte MAC that is enough to forge byte-by-byte
  (Intel's worked MAC example: four bytes recovered by scanning each
  position). Language builtins that early-exit include C `memcmp` /
  `strcmp`, Java `Arrays.equals`, C# `SequenceEqual`, Python `==` on
  `bytes`/`str`, and naive `for` loops. OWASP ASVS 5.0 **11.2.4** (Level
  3) requires cryptographic operations to be constant-time with no
  short-circuit comparisons, calculations or returns.

- **Use the language's fixed-time primitive; do not invent the XOR loop
  in application code.** Preferred APIs (Trail of Bits / library docs):

  | Language | Primitive |
  | --- | --- |
  | Python | `hmac.compare_digest` (uses OpenSSL `CRYPTO_memcmp` when available) |
  | Node.js | `crypto.timingSafeEqual` (same length required or it throws) |
  | Go | `crypto/subtle.ConstantTimeCompare` |
  | Rust | `subtle::ConstantTimeEq` |
  | Java / Kotlin | `MessageDigest.isEqual` |
  | C# | `CryptographicOperations.FixedTimeEquals` |
  | PHP | `hash_equals` |
  | Ruby | `OpenSSL.fixed_length_secure_compare` for digests, `OpenSSL.secure_compare` (hashes both sides first) for other secrets |
  | C / C++ | `CRYPTO_memcmp` (OpenSSL) or `sodium_memcmp` |

  Instrumented early exit needs 1, 2 and 4 comparisons after 0, 1 and 3
  correct prefix bytes of a 32-byte tag; `hmac.compare_digest` always walks
  both buffers for equal lengths. Measured on 1 MB buffers (Python 3.14.5,
  Node 26.2.0, December 2026): `==` took 0.1 µs when the first byte differed
  and 28 µs when only the last did, `Buffer.equals` 0.2 and 32 µs;
  `compare_digest` and `timingSafeEqual` took about 620 µs in both cases.

- **Length is part of the oracle.** Python's docs warn that different
  lengths (or errors) can theoretically leak type/length though not
  values. Node `timingSafeEqual` throws on unequal lengths — catching
  and mapping that to "invalid" without a same-cost path still leaks
  length via exception timing. Mitigations: store and compare fixed-width
  digests (HMAC-SHA256 = 32 bytes); hash variable-length secrets to a
  fixed digest before compare; or on length mismatch run a dummy
  compare against a buffer of the expected length and then reject.
  Never advertise secret length in error messages. This is about secrets
  whose length is unknown. The length of a fixed-size MAC or digest is
  public (32 bytes for HMAC-SHA256), so rejecting a wrong length at once
  leaks nothing there; just do it in one uniform error path.

- **String and encoding pitfalls.** Comparing hex or Base64 *strings*
  with `==` is still early-exit on characters; decode to bytes first,
  then fixed-time-compare the raw digests. Do not lowercase or normalize
  only one side mid-compare. `KeyObject.equals` in Node is explicitly
  *not* constant-time — do not use it for MAC/tag checks.

- **Crypto math beyond compare.** Secret-dependent integer division
  leaked ML-KEM keys (KyberSlash, 2023). Variable-time modular
  exponentiation leaked RSA keys (Kocher 1996; Boneh–Brumley remote
  2003). CBC padding checks that skip the MAC on bad padding enabled
  Lucky Thirteen (2013); TLS guidance is to MAC even on bad padding so
  record processing time does not encode padding validity (BearSSL /
  Adam Langley pattern; ASVS 11.2.5 fail-secure). Application code should
  not reimplement RSA/AES/GHASH — use libraries that document
  constant-time modes (BearSSL, vetted OpenSSL paths, libsodium).

- **Remote web timing is noisy but not imaginary.** PortSwigger's 2024
  timing research, built on the single-packet attack, exploited differences
  down to 0.2 ms on live sites (different code paths, caches, hidden
  parameters). It puts one character comparison at about 5 ns and does not
  expect that to be exploitable remotely, yet the fix cost of
  `compare_digest` is near zero, so always use it for secret equality.
  Do not treat "probably not exploitable remotely" as permission to use
  `==` on MACs.

- **The author's own lab (Python 3): 12 of 12 checks passed.** Early-exit
  prefix oracle, equal-length `compare_digest`, length-mismatch policy,
  hex-string trap, dummy-path cost alignment. The test files are not part of
  this library.

## Method

1. Inventory every compare where one operand is secret or derived from a
   secret (MAC tag, API key, session token, CSRF secret, password hash,
   signature bytes). Include helpers and third-party middleware.
2. Classify each sink: equality of fixed-width digests; equality of
   variable-length secrets; crypto algorithm internals (prefer library
   upgrade over local patches).
3. Replace equality with the language primitive from the table; decode
   encodings before compare; keep both sides the same length.
4. Close length oracles: fixed-width storage, pre-hash to fixed digest,
   or dummy compare of expected length on mismatch; uniform error
   responses.
5. For login / unknown-user paths, keep dummy verification work in
   `store-and-verify-passwords`; ensure the *hash compare* itself uses
   the library verify (already fixed-time) rather than `==` on digests.
6. Ban secret-dependent branches and secret-indexed lookups in any
   local crypto; reject `/` or `%` on key material in hand-rolled code
   (KyberSlash class). Prefer AEAD (AES-GCM, ChaCha20-Poly1305) over
   CBC+HMAC constructions you must harden yourself.
7. Prove with tests: a harness that fails if production code calls
   early-exit equals on fixtures; property that prefixes of a wrong MAC
   do not change observed comparison work for the safe helper; unequal
   length handled without leaking via distinct exceptions alone;
   webhook/session fixtures using the safe API.

Read [the tables](references/timing-side-channel-tables.md) for the fixed-time function
of each language with its length rule, and a checklist of the places to look at.

## Boundaries and failure modes

Common failures: `==` or `Arrays.equals` on HMAC hex digests; catching
`timingSafeEqual` length errors without a dummy path; comparing secrets
as strings; using `KeyObject.equals` or non-crypto `memcmp` for tags;
length check that returns before any compare; different HTTP status or
body for "bad length" vs "bad MAC"; hand-rolled XOR loops that compilers
turn back into early-exit (Intel: `volatile` is a hint, not a guarantee);
assuming password hashing alone fixed all timing (enumeration and compare
are separate); treating Spectre/cache attacks as solved by
`compare_digest` (they are not — this skill's scope is traditional
timing and API-level oracles). Fixed-time compare does not replace
rate limits, lockout or authentication design.

Completion means every secret-equality sink uses a documented fixed-time
primitive, length policy is explicit and tested, crypto math is left to
vetted libraries, and regression tests fail if early-exit equality
returns on those paths.
