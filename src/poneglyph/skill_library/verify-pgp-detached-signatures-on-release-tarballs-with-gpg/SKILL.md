---
name: verify-pgp-detached-signatures-on-release-tarballs-with-gpg
description: "use this when cryptographically verifying downloaded open-source release tarballs, binaries, or checksum manifests against a maintainer's OpenPGP detached signature (`.asc`/`.sig`) using GnuPG. Not for generating or managing corporate CA X.509 certificates."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; reviewed against cited RFC 9580, Kernel & GnuPG gpgv docs on 2026-12-23"
  resources: "references/background.md"
  tags: "security, gpg, pgp, verification, supply-chain"
  example-task: "Verify a downloaded Linux kernel or PostgreSQL release tarball against its `.asc` signature and maintainer fingerprint."
---
# Verify PGP detached signatures on release tarballs with GPG

## When to use / not
- You download an executable, ISO, or source tarball from a mirror and want cryptographic proof it was signed by the genuine project maintainer.
- Not when the project signs releases exclusively with Sigstore Cosign or Minisign instead of OpenPGP.

## Steps
1. Download the release artifact (`app-1.2.tar.gz`), its detached signature (`app-1.2.tar.gz.asc` or `.sig`), and—if signed indirectly—the signed `SHA256SUMS` + `SHA256SUMS.asc`.
2. Fetch the maintainer's FULL OpenPGP fingerprint (40 hex characters for v4 keys, or 64 hex characters for v6 keys per RFC 9580) from an independent authoritative channel—never trust a short 8-char Key ID or an untrusted mirror.
3. Export ONE isolated `export GNUPGHOME=$(mktemp -d)` (chmod 700) and run import, fingerprint check, AND verification inside that SAME `GNUPGHOME`: `gpg --import maintainer.asc && gpg --fingerprint` confirming exact character-for-character fingerprint match.
4. Run `gpg --verify app-1.2.tar.gz.asc app-1.2.tar.gz` (note Linux kernel signatures cover the UNCOMPRESSED `.tar` after decompressing `.tar.xz`) or `gpgv --keyring ./maintainer.kbx` in scripts, confirming the exact expected primary/subkey signer fingerprint.
5. If the signature covers a `SHA256SUMS` manifest, run `sha256sum --ignore-missing -c SHA256SUMS` AFTER `gpg --verify` passes and confirm the exact target filename prints `<target-file>: OK` (exit 0).

## Pitfalls
- Running `gpg --verify file.asc` in a script and only checking for the word 'Good signature' without verifying WHICH key signed it—any attacker can sign a trojan with their own imported key and get 'Good signature'!
- Verifying `sha256sum` against a checksum file downloaded from the same mirror WITHOUT verifying the GPG signature on the checksum file itself.
- Using `gpg --verify` without passing the data filename explicitly when the `.asc` file could be a clearsigned/inline spoof; always pass both `<sig>` and `<data>` arguments.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
