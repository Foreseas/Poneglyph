# Verify downloads with checksums and signatures: background

## Notes
A checksum detects corruption; a signature also proves who published it.

## Result format
File, hash result, signature result, key fingerprint source.

## Failure cases
- "Can't check signature: No public key": import the project key and verify fingerprint.
- Key expired: check the project for a rotated key announcement.

## Sources (checked 2026-12-21)
- GnuPG manual, Verifying signatures (gnupg.org)
- Sigstore documentation, cosign verify-blob (docs.sigstore.dev)
