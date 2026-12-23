# Verify PGP detached signatures on release tarballs with GPG: background

## Notes
Prefer `gpgv` (or Sequoia `sqv`) in CI/build scripts because it verifies strictly against an explicit trusted keyring file without relying on ambient user `~/.gnupg` trustdb state.

## Result format
Verified 40-char fingerprint match, exit-0 `gpgv`/`gpg --verify` confirmation on the exact artifact (or signed `SHA256SUMS` + `sha256sum -c` OK).

## Failure cases
- `gpg --verify` prints `Good signature` PLUS `WARNING: This key is not certified with a trusted signature!`—this warning is normal when you haven't locally signed the key in your web-of-trust; what matters is that the printed primary key fingerprint matches the authoritative 40-hex fingerprint.
- `Can't check signature: No public key`—import the maintainer's key via WKD (`gpg --locate-external-keys maintainer@project.org`) or official keyfile URL and re-verify fingerprint.
- `BAD signature`—DO NOT run or extract the file; re-download from the official mirror and inspect for tampering or truncated download.

## Sources
- IETF RFC 9580 — OpenPGP v4 (40-hex) & v6 (64-hex) Fingerprints: https://www.rfc-editor.org/rfc/rfc9580.pdf#page=61
- Linux Kernel Release Signature Verification Guide (Uncompressed .tar): https://www.kernel.org/signature.html
- GnuPG `gpgv(1)` Man Page (Script-Safe Signature Verification): https://gnupg.org/documentation/manuals/gnupg/gpgv.html
