---
name: audit-and-rotate-expired-ssh-host-and-user-keys
description: "use this when auditing Linux servers and developer workstations for weak RSA/DSA SSH keys, stale authorized_keys entries, or overdue key rotations and migrating cleanly to Ed25519 keys without locking yourself out. Not for TLS/HTTPS web certificates."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, security, ssh, linux, ops, key-rotation"
  example-task: "A security audit flagged legacy 2048-bit RSA keys and departed-contractor entries in `authorized_keys`; rotate to Ed25519 safely."
---
# Audit and rotate SSH host and user keys safely

## When to use / not
- Use during periodic security hygiene, offboarding, or migrating legacy RSA/ECDSA keys to modern Ed25519 (or FIDO2 hardware-backed `ed25519-sk`) keys.
- Not for X.509/TLS web certificates or GPG code-signing keys.

## Steps
1. Inventory active user keys across `~/.ssh/authorized_keys` (and `/etc/ssh/authorized_keys.d` if configured) and server host keys in `/etc/ssh/ssh_host_*_key.pub`; inspect algorithm and fingerprint with `ssh-keygen -lf <file>`.
2. Flag deprecated `ssh-dss` (DSA), weak RSA keys (<3072-bit), legacy `ssh-rsa` (SHA-1 signature algorithm, disabled by default since OpenSSH 8.8—distinct from `rsa-sha2-256`/`rsa-sha2-512`), unencrypted private keys, or unowned keys.
3. Check that `~/.ssh/new_key` does not already exist, then generate the replacement user key at that exact path with `ssh-keygen -t ed25519 -a 100 -f ~/.ssh/new_key -C "user@host-YYYY-MM"` (or `-t ed25519-sk` for hardware security keys) protected by a strong passphrase.
4. **Append** the new public key to `authorized_keys` first and test login in a **separate terminal** (`ssh -i ~/.ssh/new_key -o IdentitiesOnly=yes user@host`) while keeping your existing admin session open.
5. After confirming the new user key works, remove the old public key and verify `chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys`. If rotating **server host keys**, publish and verify new fingerprints (or SSHFP/DNSSEC or SSH CA certs) via a staged rollout and run `sshd -t` before reloading `sshd`.

## Pitfalls
- Overwriting `authorized_keys` or reloading `sshd` with broken config while closing your only active SSH session — instant lockout.
- Rotating server host keys without notifying clients or publishing updated fingerprints/SSHFP records, causing users to ignore MITM warnings.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
