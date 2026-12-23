---
name: implement-totp-two-factor-authentication
description: "Use this when adding authenticator-app (TOTP, RFC 6238) second factor to a login. Covers secret enrollment with QR provisioning URIs, verification windows, replay prevention, recovery codes, rate limiting, and where in the login flow the second factor must be enforced."
metadata:
  version: "1.0.1"
  tags: "totp, 2fa, mfa, rfc6238, authenticator, recovery-codes, otp"
  example-task: "Add optional TOTP 2FA to our Flask app: enrollment with QR code, login challenge, recovery codes, and make sure a stolen password alone cannot get a session."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Implement totp two factor authentication

## Decision table

| Situation | Do |
| --- | --- |
| Enrollment | generate 160-bit secret, show otpauth:// QR, require one valid code before enabling |
| Verification | accept current step plus at most one step either side; store last used step per user to block replay |
| Recovery | 8-10 single-use codes, hashed like passwords, shown once |
| Login flow | issue a short-lived pre-auth state after password; full session only after 2FA succeeds |

## Commands and code

```python
import pyotp
secret = pyotp.random_base32()  # store encrypted
uri = pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name='Acme')
totp = pyotp.TOTP(secret)
ts = totp.verify_and_get_timecode(code, valid_window=1)  # matched time step, or None
# accept only if ts > user.last_totp_step, saved atomically (UPDATE ... WHERE last_totp_step < ts)
```

## Pitfalls

- Without a last-used-step check, a shoulder-surfed code works again within its window.
- Rate-limit 2FA attempts per account; 6 digits is only 1e6 possibilities.
- Do not set the authenticated session cookie before the second factor; endpoints reachable with pre-auth state are a bypass.
- Disabling 2FA or changing the email must require re-authentication with the second factor.
- Server clock drift breaks TOTP; run NTP rather than widening the window.
