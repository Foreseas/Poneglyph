---
name: verify-downloads-with-checksums-and-signatures
description: "use this when you download installers, ISOs, release binaries or datasets and need to verify integrity and authenticity with SHA-256 checksums and GPG, minisign or Sigstore signatures before running them. Not for package-manager internals."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "checksums, gpg, supply-chain, downloads, security"
  example-task: "Verify a Linux ISO with its SHA256SUMS file and the detached GPG signature."
---
# Verify downloads with checksums and signatures

## When to use / not
- Use for manual downloads of software and data.
- Not for distro repository signing setup.

## Steps
1. Download the file, the checksum list and its signature from the official project site, not a random mirror page.
2. **Authenticate the checksum manifest FIRST**: verify the signature (`gpg --verify SHA256SUMS.gpg SHA256SUMS`) and confirm "Good signature" from a known trusted key BEFORE trusting any hash inside it.
3. **Verify the exact requested file** (do not rely blindly on `--ignore-missing`, because another file in the directory can satisfy `-c` and mask that your requested file was absent from `SHA256SUMS`): e.g. `grep -F "  app.tar.gz" SHA256SUMS | sha256sum -c -` and confirm `app.tar.gz: OK`.
4. Confirm the signing key fingerprint from a second trusted source (project docs over HTTPS, keyserver plus website).
5. For other schemes: minisign -Vm file -P <pubkey>; cosign verify-blob with the documented identity and issuer.
6. On any mismatch, delete the file and download again from another source; never run it.

## Pitfalls
- Taking the checksum from the same compromised mirror: proves integrity, not authenticity.
- Relying on MD5 or SHA-1: collision-prone.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
