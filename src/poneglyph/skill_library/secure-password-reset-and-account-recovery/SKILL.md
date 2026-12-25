---
name: secure-password-reset-and-account-recovery
description: "Design, review or hunt bugs in forgot-password, password reset links and codes, email change and account recovery (lost MFA, recovery codes) so they cannot become account takeover. Covers reset poisoning via Host / X-Forwarded-Host links, CSPRNG tokens stored as hashes and bound to one user, one purpose, a short lifetime and atomic single use, token leaks via Referer, logs and link scanners, user enumeration by message or timing, throttling of short codes, recipient confusion (GitLab CVE-2023-7028 array emails, Django CVE-2019-19844 Unicode case folding), MFA bypass by auto-login after reset, email-change and pre-hijack chains, and revoking sessions and sibling tokens after recovery (OWASP Forgot Password, ASVS 5.0 V6.3/V6.4, NIST SP 800-63B-4 recovery codes). Python lab 21/21."
metadata:
  version: "1.0.2"
  tags: "password-reset, forgot-password, reset-password, account-recovery, password-reset-token, reset-link, reset-code, password-reset-poisoning, host-header-injection, x-forwarded-host, account-takeover, ato, user-enumeration, account-enumeration, reset-token-leak, referer-leak, referrer-policy, token-expiry, single-use-token, token-binding, recovery-codes, saved-recovery-code, issued-recovery-code, lost-mfa, mfa-reset, mfa-bypass, email-change, change-email, email-verification, pre-hijacking, unexpired-session, account-notification, cve-2023-7028, cve-2019-19844, cve-2012-4520, gitlab-password-reset, django-password-reset, laravel-password-reset, rails-generates-token-for, owasp-forgot-password, asvs-6.4, wstg-athn-09, nist-800-63b-recovery"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our forgot-password endpoint builds the reset link from request.host, returns 'no account with that email' for unknown addresses, stores the raw token in a resets table with no expiry, logs the user in after the new password is set even when TOTP is enabled, and lets a logged-in user change their email without confirmation. Map the takeover paths, redesign request, token, landing page, completion and email change, and write tests that prove each fix."
  resources: "references/password-reset-recovery-tables.md"
  status: "verified"
  verified-by: "compared the ASVS 5.0.0 V6 requirements, the NIST SP 800-63B-4 recovery, binding-code and notification rules, the OWASP Forgot Password cheat sheet, the current source of Django, Laravel, Rails and Devise, the GitLab 16.7.2 and Django 2012 and 2019 security releases, PortSwigger and the pre-hijacking paper"
  sources-checked: "2026-12-25"
  not-checked: "the lab results are the author's own measurements and were not repeated"
---

# Secure password reset and account recovery

Use when building or reviewing forgot-password, reset-by-link or reset-by-code,
"change email", "lost my authenticator" or support-driven recovery, and when a
hunt or pen test mentions password reset poisoning, reset token leakage,
account enumeration on the reset form, or takeover through email change.
Inputs are the request and completion handlers, how the reset URL and email
are built (framework helpers, Host handling behind proxies/CDN), the token
format and storage, which pages the token reaches (third-party scripts,
analytics, redirects), what happens to sessions and MFA after the reset, and
how contact addresses change. Output is a list of takeover paths with their
preconditions, the fixed flow per step, and tests that fail on each bug.

**Cross-skill ownership.** Hashing the new password, password rules and
login enumeration are `store-and-verify-passwords`; session regeneration,
cookie flags and server-side revoke mechanics are `secure-session-management`;
fixed-time comparison primitives are `prevent-timing-side-channels`; Host /
X-Forwarded-Host as a *cache key* problem is
`prevent-web-cache-poisoning-and-deception`; a `next=` parameter on the reset
page is `prevent-open-redirect`; request quotas are `design-rate-limits`;
passkey-specific recovery strength is `secure-passkey-webauthn-authentication`.
This skill owns the reset and recovery *flow*: who receives the secret, how
the secret is bound and consumed, and what the account looks like afterwards.

## Knowledge that changes decisions

- **The reset flow is an authentication path.** Whoever completes it owns the
  account, usually with less proof than login. ASVS 5.0 6.4.3 requires a reset
  that does not bypass enabled MFA; 6.3.4 forbids undocumented authentication
  pathways; 6.4.2 forbids security questions and hints. NIST SP 800-63B-4
  treats replacing a forgotten password while another authenticator still
  works as *binding a new authenticator*, and recovery after losing the
  factors needed for the account's AAL as *account recovery* with stricter
  rules (below). Logging the user straight in after the new password is set
  turns "controls the inbox" into "fully authenticated"; OWASP's Forgot
  Password Cheat Sheet advises against it and lab 20 shows the MFA skip.

- **Reset poisoning: the email link must not come from the request.** If the
  link host is taken from `Host`, `X-Forwarded-Host`, `X-Host`, `Forwarded`
  or a framework helper fed by them, an attacker requests a reset for the
  victim with `Host: evil.test`; the real site mails a genuine token pointing
  at the attacker, and one click or a mail scanner fetch delivers it
  (PortSwigger, Kettle 2013). Variants: an override header honoured by the
  framework (`USE_X_FORWARDED_HOST`), duplicate Host headers, absolute-URI
  request lines, and the userinfo trick `Host: site.com:x@evil.test`, which
  URL parsers resolve to `evil.test` (Django CVE-2012-4520, lab 9). Fix: build
  links from a configured base URL (OWASP: hard-code or allow-list), and keep
  framework host allow-lists (`ALLOWED_HOSTS`, trusted proxies) strict so
  other absolute URLs and email HTML are not injectable either (labs 8-10).

- **Send only to the address on record.** Two critical CVEs had the right
  user but the wrong recipient. GitLab CVE-2023-7028 (CVSS 10): the email
  parameter accepted an array, lookup matched the victim, and the mail went
  to every supplied address including the attacker's. Django CVE-2019-19844:
  a case-insensitive lookup matched `m` + U+0131 (dotless i) + `ke@` to
  `mike@`, and the mail went to the submitted string. Fixes: reject non-scalar input,
  compare identifiers with NFKC + casefold (Unicode TR36 2.11.2(B)(2), as
  Django does) and address the message to the stored, verified address (labs 11-12).

- **Token requirements are concrete.** CSPRNG output (`secrets.token_urlsafe(32)`
  = 256 bits); stored as a hash so a DB read does not yield live links
  (SHA-256 is enough for >=112-bit random values, ASVS 6.5.2; Laravel stores
  it through the app hasher, bcrypt by default; Django avoids storage by an
  HMAC over user state); bound to
  one user taken from the token record, never from a `uid`/`email` request
  field (lab 6); bound to one purpose so an email-verification or invite
  token is not a reset token (lab 7); expiring (NIST issued recovery codes:
  at most 24 h by email, 10 min by SMS/voice; Laravel default 60 min; Django
  `PASSWORD_RESET_TIMEOUT` default 3 days); and consumed exactly once with a
  conditional write. Check-then-set lets two parallel requests both use one
  token (lab 5). Issuing a new token should invalidate older ones (Laravel
  deletes existing rows per email).

- **Stateless HMAC tokens invalidate themselves by hashing state.** Django
  signs `pk | password hash | last_login | timestamp | email` with a secret
  and `salted_hmac`, compares with `constant_time_compare`, and checks
  `SECRET_KEY_FALLBACKS` during key rotation; Rails 7.1 `generates_token_for
  :password_reset, expires_in: 15.minutes do password_salt&.last(10) end` does
  the same (write `do ... end`: a `{ }` block would bind to `15.minutes`), and
  since Rails 8.0 `has_secure_password` defines `password_reset_token` that way
  by default. Changing the password or the email kills every outstanding link
  (lab 15). Trade-off: no server-side list to revoke one token early, and the
  secret key becomes a reset-forging key if it leaks.

- **Tokens leak in transit, not only by guessing.** URL tokens travel through
  mail scanners, browser history, proxy and CDN logs, analytics and tag
  managers on the landing page, and the `Referer` of any third-party
  request. OWASP: `Referrer-Policy: no-referrer` on the reset page and
  HTTPS-only links. Django's `PasswordResetConfirmView` validates the token,
  stores it in the session and redirects to `/set-password/` so the token is
  no longer in the address bar (lab 16). Because link scanners and previews
  issue GETs, consume the token on the POST that sets the password, not on
  the GET (lab 17). Never return the token in the API response or log it.

- **Enumeration lives in text, status, timing and side effects.** OWASP and
  ASVS 6.3.8 (L3) want one message and one timing for known and unknown
  accounts. Sending mail inline only for existing users leaks existence by
  latency (lab 14: ~30 ms delta with a 30 ms send); enqueue a job for every
  request and let the worker decide. Registration and email-change forms
  leak the same fact ("address already in use"), so a consistent reset form
  alone does not stop enumeration.

- **Short codes need throttles, lifetimes alone do not save them.** A
  6-digit code is 20 bits (ASVS 6.5.4 minimum for out-of-band codes). With 5
  attempts per code the success chance is ~5e-6; unthrottled at 50 guesses/s
  it is ~16% per hour and ~99% over a 24 h lifetime (lab 18). Count failures
  per code and per account, invalidate the code after the budget, and do not
  lock the account itself (OWASP: lockout on forgot-password is a DoS lever).
  Per-account resend limits also stop inbox/SMS flooding and SMS cost abuse.

- **Recovery after lost MFA follows assurance rules.** NIST SP 800-63B-4:
  saved recovery codes carry at least 64 bits, are stored hashed, throttled,
  invalidated after use and replaced; issued codes go to verified recovery
  addresses; recovering an AAL2 account needs two recovery codes from
  different methods, or one code plus a still-bound single-factor
  authenticator, or repeated identity proofing; every recovery and every new
  authenticator triggers notifications to all notification addresses with a
  way to repudiate. ASVS 6.4.4: lost-MFA recovery proves identity at the
  enrollment level. "Email link removes 2FA" collapses MFA to email (ASVS
  6.3.6 L3 forbids email as an authentication factor).

- **Email and phone changes are recovery-channel changes.** Whoever controls
  the address controls every future reset. Changing it without
  reauthentication and confirmation at the new address turns CSRF, XSS or a
  borrowed session into persistent takeover (lab 21). Notify the old address
  (ASVS 6.3.7 L3) and keep the old address able to revert for a while. NIST
  requires confirmation codes before a new recovery address is used.

- **Finish recovery by evicting the attacker.** A reset alone may not restore
  control (OWASP "Account Recovery After Suspected Compromise"). Pre-hijacking
  research (Sudhodanan and Paverd, USENIX Security 2022) describes
  "unexpired session" and "unexpired email change" attacks: an attacker
  session or a pending email-change confirmation survives the victim's later
  reset. On completion: revoke all sessions or offer to, burn every other
  reset and recovery token, cancel pending email/phone changes, do not
  auto-restore superseded contacts, and notify (lab 19).

## Method

1. Draw the flow: request -> mail/SMS -> landing GET -> set-password POST ->
   post-reset state; plus email change, MFA reset, support/admin reset and
   any API/mobile variant. List every input that influences *who* gets the
   secret and *which account* it unlocks.
2. Request step: same response and enqueue-for-all; type-check the
   identifier (scalar string, length cap); resolve the user server-side
   with strict Unicode comparison; address the stored verified contact;
   build the link from configured base URL; throttle per account and per
   client without locking the account.
3. Token: CSPRNG >=128 bits for links (>=64 for saved recovery codes,
   >=6 digits plus throttling for typed codes); store hash; columns for user,
   purpose, created_at/expires_at, used_at; invalidate older tokens on issue.
4. Landing GET: verify without consuming; move the token out of the URL
   (session or POST body); `Referrer-Policy: no-referrer`,
   `Cache-Control: no-store`; no third-party scripts on the page.
5. Completion POST: atomic conditional consume (`UPDATE ... WHERE used_at IS
   NULL AND expires_at > now RETURNING user_id`); user from the token row;
   apply the normal password policy; do not log in automatically, or if a
   session is created, require the remaining factors first.
6. Afterwards: revoke sessions and other tokens, cancel pending contact
   changes, notify all addresses with a "this was not me" path, write an
   audit event.
7. Email/phone change and MFA reset: reauthenticate at the account's AAL,
   confirm the new address with a code, notify the old one, apply the NIST
   recovery combinations for lost MFA; admin-initiated reset sends a link
   and never sets a known password (ASVS 6.4.6).
8. Test each claim (see the reference table): poisoned Host and
   X-Forwarded-Host produce no foreign link, array and Unicode lookalike
   emails are rejected, reuse and parallel reuse fail, cross-user and
   cross-purpose tokens fail, expired tokens fail, GET prefetch does not
   burn the token, the landing response has no token in `Location` or
   `Referer`, response bodies and latency are equal for known and unknown
   accounts, MFA still applies after reset, sessions die.

## Hunting notes

High-yield probes for a bug hunter on an authorized target: reset request
with `Host`, `X-Forwarded-Host`, `X-Host`, `Forwarded: host=` and duplicate
Host pointed at a collaborator domain, then inspect the mailed link; email
parameter as array, JSON list, comma or `%0a`-separated list, and Unicode
lookalikes (dotless i, fullwidth, combining marks) of a victim address;
token reuse, parallel reuse, cross-account use with your own token and a
changed `uid`/`email` field; token in API response, in `Location` headers or
on pages that load analytics; response, status and timing differences for
existing vs unknown users; code brute force budget per code and per account;
login state and MFA prompt right after reset; whether an existing second
session survives the reset; email change without password or without
confirming the new address. Only test on accounts you own or have explicit
permission for.

## Boundaries and failure modes

Typical failures: link built from request headers; mail sent to the
submitted string; raw tokens in the database or logs; token in the JSON
response; no expiry or days-long expiry on links; check-then-set consume;
token accepted with any `uid`; one token type accepted everywhere; token in
URL on a page with third-party scripts; GET consumes the token so scanners
break the flow; distinct messages or inline mail sending for existing users;
locking the account on forgot-password; 4-6 digit codes without attempt
limits; auto-login that skips MFA; security questions; email or phone change
without reauthentication and confirmation; MFA removed by email link alone;
sessions and pending email changes surviving the reset; no notification.
Out of scope: password hashing parameters, session cookie mechanics,
identity proofing vendors and support-desk social engineering processes.

Completion means every takeover path from the flow diagram has a named
control and a test, the link host and recipient never come from the
request, tokens are random, hashed, bound, expiring and atomically single
use, the landing page cannot leak them, enumeration is closed across reset,
signup and email change, MFA and recovery follow the account's assurance
level, and recovery ends with revoked sessions, burned tokens and
notifications.

Read [the reference tables](references/password-reset-recovery-tables.md)
for the token parameter matrix, framework defaults, the CVE/case table,
the attack-to-test map and lab results. "Lab" numbers name the author's own
local tests; the test files are not part of this library.

## Sources

- OWASP Forgot Password Cheat Sheet -
  https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html
- OWASP ASVS 5.0 V6 Authentication (6.3.4, 6.3.6-6.3.8, 6.4.2-6.4.6, 6.5.x) -
  https://github.com/OWASP/ASVS/blob/master/5.0/en/0x15-V6-Authentication.md
- NIST SP 800-63B-4 Authenticator Event Management (account recovery,
  notifications) - https://pages.nist.gov/800-63-4/sp800-63b/events/
- PortSwigger Web Security Academy, password reset poisoning -
  https://portswigger.net/web-security/host-header/exploiting/password-reset-poisoning
- GitLab 16.7.2 security release, CVE-2023-7028 -
  https://docs.gitlab.com/releases/patches/patch-release-gitlab-16-7-2-released/
- Django security releases: CVE-2019-19844 (2019-12-18), Host poisoning
  CVE-2012-4520 and ALLOWED_HOSTS (2012-10-17, 2013-02-19) -
  https://www.djangoproject.com/weblog/2019/dec/18/security-releases/
- Django `contrib/auth/tokens.py`, `views.py`, `forms.py` (HMAC token,
  session redirect, NFKC+casefold) - https://github.com/django/django
- Laravel `DatabaseTokenRepository` (hashed token, expire 60 min, throttle
  60 s) and Rails 7.1 `generates_token_for` -
  https://github.com/laravel/framework, https://api.rubyonrails.org/
- Sudhodanan and Paverd, "Pre-hijacked accounts", USENIX Security 2022 -
  https://arxiv.org/abs/2205.10174
