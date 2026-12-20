---
name: manage-email-login-addresses
description: "use this when signing in to an online service or account by email and it is unclear which of several email addresses is linked to the account: checking which address received past messages from the service, confirming the account email before requesting password resets, and avoiding duplicate accounts. Not for account recovery after compromise."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "household, account-login, email-address, password-reset, accounts, troubleshooting"
  example-task: "Find out which email address is linked to an online shop account before resetting the password."
---
# Choose the right login email address

## Steps
1. **Search mailboxes** for messages from the service (sender domain, service name) in each email account; note the recipient address.
2. **Treat emails as clues, not proof**: order confirmations, invoices and welcome emails suggest a candidate address, but check for aliases, forwarding rules or federated sign-in (Sign in with Google/Apple/SSO) and confirm the actual login username before saving it.
3. **Check password manager** entries for the service; they often store the username/email.
4. **Try sign-in** with the most likely address; avoid repeated failed attempts that lock accounts.
5. **Password reset**: request only after identifying the address; check spam folders.
6. **Avoid creating a new account** when login fails; it can split orders and data.
7. **Record** the correct address in the password manager.
8. **If none works**: contact support with identifying information (order number), not passwords.

## Pitfalls
- Aliases or forwarding addresses causing confusion.
- Changed email addresses not updated in the account.
- Phishing emails pretending to be password resets (see recognize-phishing-messages).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
