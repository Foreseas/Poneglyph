---
name: configure-linux-pam-faillock-for-brute-force-lockout
description: "use this when configuring `pam_faillock` on modern Linux servers (replacing deprecated `pam_tally2`) to temporarily lock accounts after repeated failed login attempts while protecting admin access from lockout DoS. Not for SSH key-only servers where passwords are already disabled."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "security, linux, pam, faillock, authentication"
  example-task: "Configure `/etc/security/faillock.conf` for 5-attempt lockout with a 15-minute auto-unlock and safe root/admin handling."
---
# Configure Linux PAM faillock for brute-force lockout

## When to use / not
- Hardening interactive console, sudo, or password-authenticated Linux services against online brute-force password guessing.
- Assuming SSH key login is completely unaffected by PAM: SSH key auth skips PAM `auth` password checks (when `PasswordAuthentication no` and `KbdInteractiveAuthentication no` are both disabled), but still passes through PAM `account` checks if `UsePAM yes` is enabled.

## Steps
1. Keep an active root shell open before editing any `/etc/pam.d/*` file—a typo in PAM configuration can lock out every user immediately.
2. Configure parameters centrally in `/etc/security/faillock.conf`: set `deny = 5`, `fail_interval = 900` (15-min window), `unlock_time = 900` (15-min auto-unlock—avoid `unlock_time = 0` permanent lockout unless you want easy lockout DoS), and `audit`.
3. Decide root policy carefully and secure a break-glass console before testing: by default `even_deny_root` is OFF to prevent attackers from locking out root; note that `admin_group` INHERITS root's lockout/unlock policy (it is NOT an exemption when `even_deny_root` is enabled). Test automatic unlock after `unlock_time` separately before closing your verified admin session.
4. On RHEL/Fedora/Rocky, enable via `sudo authselect enable-feature with-faillock` rather than hand-editing PAM; on Debian/Ubuntu, configure `pam_faillock` (`preauth`, `authfail`, `authsucc`) cleanly via `pam-auth-update` profiles.
5. Test in a SECOND terminal with a disposable test user: fail 5 logins, confirm `sudo faillock --user testuser` shows 5 failures and blocks login #6, then verify `sudo faillock --user testuser --reset` unlocks it.
6. Verify `sudo` and SSH logins for your primary admin account still succeed cleanly before closing your safety shell.

## Pitfalls
- Hand-editing `/etc/pam.d/system-auth` on RHEL/Fedora without `authselect`—future package updates overwrite manual edits or break PAM ordering.
- Setting `unlock_time = 0` (permanent lockout) on an internet-exposed service, letting any attacker permanently lock out every valid username.
- Placing `pam_faillock.so authfail` in the wrong order relative to `pam_unix.so`, so failures are never recorded or successful logins still fail.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
