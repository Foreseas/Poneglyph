---
name: sign-and-verify-git-commits-with-ssh-keys
description: "use this when setting up cryptographic Git commit and tag signing using an existing Ed25519 SSH key (Git 2.34+) and verifying signatures locally via an allowed_signers file without managing GPG keyrings. Not for legacy GPG-only enterprise policies."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, git, ssh, security, signing, supply-chain"
  example-task: "You want Verified badges on GitHub/GitLab commits and local signature verification using your existing Ed25519 SSH key instead of GPG."
---
# Sign and verify Git commits with SSH keys

## When to use / not
- Use on Git 2.34+ and a **maintained OpenSSH release >= 8.1** (SSH `ssh-keygen -Y` signing arrived in OpenSSH 8.1; avoid OpenSSH 8.7p1, which had a signing regression) for lightweight, hardware-key-friendly commit and tag signing.
- Not when an organization strictly mandates OpenPGP/GPG or X.509 S/MIME commit signatures.

## Steps
1. Verify versions: `git --version` (>= 2.34) and `ssh -V` (maintained OpenSSH **>= 8.1**, avoiding 8.7p1).
2. Configure Git to use SSH signing with your Ed25519 public key (ensuring the matching **private key is loaded in `ssh-agent`** when pointing `user.signingkey` to a `.pub` selector file, or pointing to the private key path): `git config --global gpg.format ssh`, `git config --global user.signingkey ~/.ssh/id_ed25519.pub`, `git config --global commit.gpgsign true`, and `git config --global tag.gpgsign true`.
3. Upload the public key to your Git forge (GitHub/GitLab) specifically as a **Signing Key** (separate from your Authentication Key entry).
4. Create a local `allowed_signers` file (e.g. `~/.config/git/allowed_signers`) with lines formatted as `email@example.com namespaces="git" ssh-ed25519 AAAA...`, and point Git to it with `git config --global gpg.ssh.allowedSignersFile ~/.config/git/allowed_signers`.
5. Make a test commit and verify locally with `git verify-commit HEAD` and `git log --show-signature -1` (expect `Good "git" signature` matching a trusted principal in `allowed_signers`).

## Pitfalls
- Uploading the SSH key only as an Authentication Key on GitHub/GitLab — commits will appear as Unverified until added as a Signing Key.
- Forgetting `allowedSignersFile` — `git log --show-signature` will report `error: gpg.ssh.allowedSignersFile needs to be configured`.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
