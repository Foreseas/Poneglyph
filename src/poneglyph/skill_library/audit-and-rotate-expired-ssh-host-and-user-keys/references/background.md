# Audit and rotate SSH host and user keys safely: background

## Notes
OpenSSH disabled SHA-1 `ssh-rsa` signatures by default in OpenSSH 8.8; Ed25519 keys are faster, shorter, and avoid weak-parameter pitfalls.

## Result format
Clean, inventoried Ed25519 SSH keys with zero stale access and zero admin lockouts.

## Failure cases
- Permission denied after adding key: check `sshd` logs (`journalctl -u ssh`) for strict-mode errors (`~/.ssh` or home dir writable by group/other).
- Too many authentication failures: pass `-o IdentitiesOnly=yes` when an SSH agent holds many keys.

## Sources (checked 2026-12-23)
- OpenSSH `ssh-keygen(1)` and `sshd_config(5)` Manual Pages (https://man.openbsd.org/ssh-keygen)
- OpenSSH 8.8 Release Notes — SHA-1 ssh-rsa Deprecation (https://www.openssh.org/txt/release-8.8)
