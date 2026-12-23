---
name: set-up-mail-filter-rules-to-triage-newsletters-and-alerts
description: "use this when creating deterministic server-side email filter rules (Gmail, Outlook, IMAP/Sieve) to auto-route newsletters, receipts, and automated notifications out of your primary inbox without burying human messages. Not for corporate spam-gateway administration."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "productivity, email, filters, inbox-triage, automation"
  example-task: "Create 4 clean server-side mail filters to route newsletters, order receipts, and CI alerts into dedicated folders."
---
# Set up mail filter rules to triage newsletters and alerts

## When to use / not
- Automated notifications, receipts, and newsletters drown out real human emails in your primary inbox.
- Enterprise Exchange transport rules, DKIM/DMARC authentication setup, or bulk phishing remediation.

## Steps
1. Keep your folder/label taxonomy minimal—start with 4 high-value buckets: `01-Receipts`, `02-Newsletters`, `03-Notifications`, and `04-Finance-Admin`.
2. Audit the last 7 days of inbox noise to list the top 10–15 recurring automated senders or header patterns before writing rules.
3. Use each provider's native structural filter syntax rather than brittle subject guesses: in Gmail use the supported `list:` operator (or `unsubscribe` with non-direct checks); in Outlook/Exchange create server-side rules matching sender/header conditions; in Sieve (RFC 5228) test `exists "List-Id"` / `header :contains "List-Unsubscribe"` explicitly.
4. For low-urgency buckets (`Newsletters`, routine `Notifications`), apply the label/folder AND 'Skip the Inbox / Move to folder' so they wait cleanly for your scheduled reading window.
5. Put explicit safety exceptions BEFORE any auto-archive rule (never auto-archive messages from real contacts, bank/security alerts, or invoices with due dates)—label those for visibility while keeping them in the inbox.
6. Test every new filter against existing matching messages before saving, and review your filter list quarterly to delete dead rules.

## Pitfalls
- Writing an overly broad rule like `body contains 'invoice'` that silently archives an urgent client email.
- Creating 60 hyper-specific single-sender folders that you forget to check.
- Auto-deleting messages with a filter instead of archiving—one false positive loses an important receipt permanently.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
