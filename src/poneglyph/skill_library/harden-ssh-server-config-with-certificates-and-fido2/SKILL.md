---
name: harden-ssh-server-config-with-certificates-and-fido2
description: "use this when tightening an OpenSSH `sshd` configuration with drop-in files, disabling password/root login, and adopting short-lived OpenSSH user certificates or hardware FIDO2 (`ed25519-sk`) keys without locking yourself out. Not for building a full PKI CA."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "security, ssh, openssh, fido2, linux-hardening"
  example-task: "Harden `/etc/ssh/sshd_config.d/99-hardening.conf` for FIDO2 hardware keys and SSH user certificates while preserving safe rollback."
---
# Harden SSH server config with certificates and FIDO2

## When to use / not
- Hardening Linux servers or bastion hosts running OpenSSH 8.2+ against credential stuffing and stolen static SSH keys.
- Legacy appliances stuck on OpenSSH <8.2 without FIDO2 (`-sk`) support or Windows WinRM administration.

## Steps
1. Keep an active root/sudo SSH session open AND verify out-of-band console access (cloud serial console or IPMI) BEFORE changing any `sshd` settings.
2. Generate hardware-backed FIDO2 keys (`ssh-keygen -t ed25519-sk -O verify-required`) or configure a Trusted User CA (`TrustedUserCAKeys /etc/ssh/user_ca.pub`) for short-lived certificates, install the public key / CA on the server, and verify a fresh key-based SSH login BEFORE disabling password authentication.
3. Write overrides in an early-sorting drop-in file such as `/etc/ssh/sshd_config.d/01-hardening.conf` (since OpenSSH uses FIRST-match semantics and cloud images often ship `50-cloud-init.conf`), then verify effective settings—including any `Match` blocks—for your target user via `sudo sshd -T -C user=<user>,host=...,addr=...`.
4. Set strict directives: `PermitRootLogin no`, `PasswordAuthentication no`, `KbdInteractiveAuthentication no`, `PubkeyAuthentication yes`, `AuthenticationMethods publickey`, `PermitEmptyPasswords no`, `MaxAuthTries 3`, `X11Forwarding no`, and `AllowUsers` or `AllowGroups`.
5. Validate syntax and effective resolved config with `sudo sshd -t` and `sudo sshd -T | grep -E 'permitrootlogin|passwordauthentication|trustedusercakeys|authenticationmethods'`.
6. Reload (`sudo systemctl reload sshd` or `ssh`) and TEST a brand-new SSH login in a second terminal before closing your original admin session.

## Pitfalls
- Placing a hardening drop-in file at the bottom of `sshd_config`—OpenSSH applies the FIRST matching directive, so earlier defaults silently win.
- Closing your only active SSH session before testing a new login with the new FIDO2 key or certificate.
- Using `PubkeyAcceptedAlgorithms` too restrictively and accidentally blocking `sk-ssh-ed25519@openssh.com` or `ssh-ed25519-cert-v01@openssh.com`.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
