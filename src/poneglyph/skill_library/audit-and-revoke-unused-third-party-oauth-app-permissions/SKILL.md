---
name: audit-and-revoke-unused-third-party-oauth-app-permissions
description: "use this when your Google, Microsoft, Apple, GitHub, or Slack account has accumulated years of 'Sign in with Google/Microsoft' grants and third-party app tokens and you need a quarterly 15-minute cleanup to revoke stale, over-privileged, or forgotten integrations safely. Not for enterprise IAM SSO migrations."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "productivity, security, privacy, oauth, accounts, digital-hygiene"
  example-task: "Audit connected third-party apps across your Google, Microsoft, and GitHub accounts and safely revoke 20 stale OAuth grants without breaking active calendar sync."
---
# Audit and revoke unused third-party OAuth app permissions

## When to use / not
- Use every 3-6 months, after leaving a job/project, or whenever a third-party SaaS vendor suffers a data breach.
- Not for dismantling corporate identity-provider SSO configurations managed by an IT department.

## Steps
1. **Open the official third-party connections page on each primary identity provider:** visit Google (`myaccount.google.com/connections`), Microsoft (`account.live.com/consent/Manage`), Apple (`account.apple.com -> Sign in with Apple`), GitHub (`github.com/settings/applications`), and any key workspace apps.
2. **Sort by risk — inspect high-scope permissions FIRST:** flag any app with **Read/Send Email**, **Full Drive/OneDrive file access**, **Calendar write**, or **Repo write** permissions before worrying about basic 'Sign in only (name + email)' links.
3. **Classify every entry into Keep, Downgrade, or Revoke:** **immediately revoke** any unrecognized or suspicious grant; for routine cleanup of idle/trial apps, check recovery methods and dependencies first, and keep only actively used tools whose scope matches their job.
4. **Check account recovery and downstream dependencies before routine revocation:** confirm you have an independent login/password and recovery method set up before revoking 'Sign in with Google/Apple' or disconnecting calendar sync, backup tools, or automation.
5. **Log the audit date and enable security alerts:** verify 2FA/passkeys are active on the root account and set a semi-annual calendar reminder to repeat the 10-minute sweep.

## Pitfalls
- Revoking 'Sign in with Google' on an app you still need when you never set a standalone email/password login there — verify access first if you still use the service.
- Assuming deleting an app from your phone revokes its cloud OAuth grant — short-lived access tokens expire on their own, but durable OAuth grants and refresh tokens can keep issuing new tokens until explicitly revoked at the provider.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
