# Configure Linux PAM faillock for brute-force lockout: background

## Notes
Modern Linux distributions removed `pam_tally2` in favor of `pam_faillock`. Remember that PAM lockout protects against password guessing; disabling SSH passwords entirely remains the stronger primary control.

## Result format
Configured `/etc/security/faillock.conf`, enabled PAM profile, tested 5-failure lockout + `faillock --reset` on a test user, and verified admin login.

## Failure cases
- PAM typo locks out new logins—use your open root safety shell (or rescue console) to revert `/etc/pam.d/*` immediately.
- Legitimate user locked out by a misconfigured script—inspect `sudo faillock --user <name>` to see the source IP/TTY, stop the script, and run `sudo faillock --user <name> --reset`.
- Lockout never triggers on SSH—confirm `UsePAM yes` in `sshd_config` (and note key-only logins bypass password auth as intended).

## Sources (checked 2026-12-23)
- pam_faillock(8) Official Linux-PAM Manual Page: https://man7.org/linux/man-pages/man8/pam_faillock.8.html
- faillock.conf(5) Configuration Manual Page: https://man7.org/linux/man-pages/man5/faillock.conf.5.html
- Red Hat Documentation — Configuring User Authentication Using authselect (pam_faillock): https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/configuring_authentication_and_authorization_in_rhel/configuring-user-authentication-using-authselect_configuring-authentication-and-authorization-in-rhel
