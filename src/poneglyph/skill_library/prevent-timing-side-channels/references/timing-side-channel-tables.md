# Timing side-channel tables

Reference data for prevent-timing-side-channels. Prefer library
documentation and standards over copying home-grown XOR loops.

## Fixed-time comparison primitives

| Language | API | Length rule (documented) |
| --- | --- | --- |
| Python 3 | `hmac.compare_digest(a, b)` | Same type (`str` ASCII or bytes-like). Different lengths: returns False; docs note theoretical length/type leak, not value leak. Uses OpenSSL `CRYPTO_memcmp` when available (3.10+) |
| Node.js | `crypto.timingSafeEqual(a, b)` | Buffers / TypedArrays of **identical byte length**; otherwise throws |
| Go | `subtle.ConstantTimeCompare(x, y)` | Returns 1 if equal; length mismatch returns 0 without comparing contents |
| Rust | `subtle::ConstantTimeEq` | Constant-time equality traits for crypto types |
| Java | `MessageDigest.isEqual(a, b)` | Digests compared without early exit on content |
| C# | `CryptographicOperations.FixedTimeEquals` | Span/byte equality in fixed time |
| PHP | `hash_equals(known, user)` | Userland fixed-time string compare |
| Ruby | `OpenSSL.secure_compare` | Fixed-time string compare |
| C / C++ | `CRYPTO_memcmp` / `sodium_memcmp` | OpenSSL / libsodium; do not use libc `memcmp` for secrets |

## Intel constant-time principles (summary)

| Code | Rule | Typical violation |
| --- | --- | --- |
| SIR | Runtime independent of secret values | Early-exit compare; variable-time DIV on key material |
| SIC | Code access (branches / jump targets) independent of secrets | `if (secret_bit)`; short-circuit `&&` on secret predicates |
| SID | Data access (addresses / sizes) independent of secrets | `sbox[secret_byte]`; secret-keyed table lookup without scanning all entries |

Source: Intel "Guidelines for Mitigating Timing Side Channels Against
Cryptographic Implementations" (ID 758403, updated 2022).

## Standards and incidents

| Item | Relevance |
| --- | --- |
| OWASP ASVS 5.0 11.2.4 | Cryptographic ops must be constant-time; no short-circuit compares/returns (Level 3) |
| OWASP ASVS 5.0 11.2.5 | Crypto modules fail securely; errors must not enable padding-oracle class bugs |
| Kocher 1996 | Timing attacks on RSA implementations |
| Boneh & Brumley 2003 | Remote timing attacks on SSL servers practical |
| Lucky Thirteen 2013 | TLS CBC padding / MAC timing → plaintext recovery |
| KyberSlash 2023 | Division timing in ML-KEM implementations → key recovery |
| Python `hmac` docs | Recommend `compare_digest` over `==` for digests |
| BearSSL constant-time notes | Memory access, conditional jumps, integer division as primary leak sources; CBC+MAC record processing patterns |

## Application sink checklist

| Sink | Bad pattern | Fix |
| --- | --- | --- |
| HMAC / webhook signature | `computed_hex == header` | Decode both to bytes (or compare digests); `compare_digest` / `timingSafeEqual` |
| API key | `request_key == stored_key` | Fixed-time compare; store hashed keys and compare hashes with fixed-time API |
| Session / CSRF token | string `==` | Fixed-time on raw bytes of equal length |
| Password hash | `hash == stored` | Use library `verify` (Argon2/bcrypt/scrypt); never `==` on PHC strings for the hash check |
| JWT signature | `Arrays.equals(sig, expected)` | `MessageDigest.isEqual` or algorithm verify API |
| Length gate | `if len(a)!=len(b): return False` before any work | Dummy compare of expected length, or only compare after hashing to fixed width |

## Lab claims (local)

Instrumented early-exit on a 32-byte tag (Python lab):

| Correct prefix length | Comparisons until reject |
| --- | --- |
| 0 | 1 |
| 1 | 2 |
| 3 | 4 |

Equal-length `hmac.compare_digest` returns True for identical buffers and
False for a wrong 32-byte buffer without exposing a prefix counter in
application logic.
