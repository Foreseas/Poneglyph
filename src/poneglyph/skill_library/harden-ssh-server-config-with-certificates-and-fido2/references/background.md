# Harden SSH server config with certificates and FIDO2: background

## Notes
OpenSSH user certificates eliminate `~/.ssh/authorized_keys` sprawl and expire automatically without key rotation toil; FIDO2 `-sk` keys require physical touch (and PIN with `verify-required`), stopping silent key theft.

## Result format
Validated `/etc/ssh/sshd_config.d/99-hardening.conf`, clean `sshd -t` / `sshd -T` output, and verified new login session.

## Failure cases
- Cloud image has `/etc/ssh/sshd_config.d/50-cloud-init.conf` enabling `PasswordAuthentication yes`—keep your hardening drop-in early (`01-hardening.conf`), remove/disable conflicting cloud-init overrides if appropriate, and confirm the final effective config with `sshd -T -C`.
- Hardware token lost—maintain a second backup FIDO2 key enrolled in `authorized_keys` or an emergency console break-glass procedure.
- Certificate rejected with 'not valid for principal'—inspect `ssh-keygen -L -f id_ed25519-cert.pub` and verify the Unix username matches a listed principal or `AuthorizedPrincipalsFile`.

## Sources (checked 2026-12-23)
- OpenSSH sshd_config(5) Manual Page: https://man.openbsd.org/sshd_config
- OpenSSH ssh-keygen(1) FIDO2 and Certificates Manual: https://man.openbsd.org/ssh-keygen
- Mozilla OpenSSH Server Security Guidelines: https://infosec.mozilla.org/guidelines/openssh
