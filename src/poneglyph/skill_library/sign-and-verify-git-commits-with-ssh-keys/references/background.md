# Sign and verify Git commits with SSH keys: background

## Notes
SSH commit signing reuses `ssh-agent` and FIDO2 `ed25519-sk` hardware keys seamlessly, avoiding GPG agent and subkey expiry friction.

## Result format
Cryptographically signed commits and tags verified both locally and on Git forges.

## Failure cases
- `ssh-keygen` fails during commit: ensure `ssh-agent` is running (`ssh-add -l`) or that `user.signingkey` points to the `.pub` file whose private key is loaded.
- Signature verified on forge but untrusted locally: distinguish **local `allowed_signers` trusted principals** (which validate the key against your local principal list) from **GitHub/GitLab forge email checks** (which require the commit email to match a verified email on the forge account).

## Sources (checked 2026-12-23)
- Git Documentation: `git-config` (`gpg.format`, `gpg.ssh.allowedSignersFile`) (https://git-scm.com/docs/git-config)
- OpenSSH 8.1 Release Notes & GitLab SSH Commit Signing Docs (https://www.openssh.org/txt/release-8.1 ; https://docs.gitlab.com/user/project/repository/signed_commits/ssh/)
