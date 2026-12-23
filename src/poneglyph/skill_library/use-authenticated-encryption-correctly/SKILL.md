---
name: use-authenticated-encryption-correctly
description: "Use this when encrypting data in application code (fields, files, cookies, tokens) with AES or ChaCha20. Covers choosing an AEAD, nonce rules and limits for GCM, associated data for binding context, key derivation from passwords vs keys, versioned ciphertext format, and the ECB/CBC-without-MAC mistakes."
metadata:
  version: "1.0.0"
  tags: "authenticated-encryption, aead, aes-gcm, chacha20-poly1305, nonce, encryption, cryptography"
  example-task: "Encrypt the ssn column with a key from KMS; current code uses AES-CBC with a fixed IV and no MAC. Make it safe and allow future key rotation."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Use authenticated encryption correctly

## Decision table

| Situation | Do |
| --- | --- |
| General field encryption | AES-256-GCM or XChaCha20-Poly1305 from a vetted library (libsodium, Tink, cryptography) |
| Random nonces and many messages per key | XChaCha20 (192-bit nonce) or rotate GCM keys well before 2^32 messages |
| Ciphertext must not be swappable between rows | pass row id and column name as associated data |
| Key from a password | Argon2id or scrypt to derive, store salt and params; never use the password as the key |

## Commands and code

```python
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import os
def enc(key, kid, plaintext, aad):
    nonce = os.urandom(12)
    return b'v1' + kid + nonce + AESGCM(key).encrypt(nonce, plaintext, aad)
# store version + key id so rotation can re-encrypt lazily
# aad = f'{table}:{row_id}:{column}'.encode()
```

## Pitfalls

- GCM nonce reuse under one key reveals XOR of plaintexts and lets attackers forge tags; never use counters reset on restart or fixed IVs.
- CBC without a MAC is malleable and enables padding-oracle attacks; do not build encrypt-then-MAC by hand when an AEAD exists.
- Encryption is not hashing: values you only compare (passwords) should be hashed.
- Decrypt failure must be a single generic error; do not leak which step failed.
- Deterministic encryption for searchable columns leaks equality; prefer a separate HMAC blind index.
