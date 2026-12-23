# Audit and revoke unused third-party OAuth app permissions: background

## Notes
Third-party OAuth tokens bypass your password and 2FA once granted, so pruning forgotten high-scope grants shrinks your personal attack surface dramatically.

## Result format
A cleaned list of verified minimal-scope third-party connections across primary cloud accounts.

## Failure cases
- An unfamiliar app has full Gmail/Drive access: revoke it immediately, check Gmail forwarding/filter rules and recent account activity logs, and rotate your root account password if suspicious activity appears.
- A legitimately needed app broke after revocation: simply sign back into that app and re-approve only the minimum requested scopes.

## Sources (checked 2026-12-23)
- Google Account Help: Manage Third-Party Apps & Services with Access to Your Account (https://support.google.com/accounts/answer/13533235)
- Google Developers: OAuth 2.0 Authentication, Access Tokens & Refresh Tokens (https://developers.google.com/youtube/data/guides/authentication)
