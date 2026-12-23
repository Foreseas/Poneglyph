# Set up mail filter rules to triage newsletters and alerts: background

## Notes
Server-side filters (Gmail Filters, Exchange/Outlook server-side rules, Fastmail/Dovecot Sieve RFC 5228) run before mail reaches your phone—verify your Outlook rule does not use client-only actions so it actually executes on the server.

## Result format
4–6 tested server-side filter rules routing automated mail cleanly while keeping all human and urgent security mail in the primary inbox.

## Failure cases
- An important transactional email also contains the word 'unsubscribe'—exclude key domains (banks, airlines, employers) or match specific `List-ID` / sender addresses.
- Filter order conflicts in Outlook/Sieve—enable 'Stop processing more rules' on high-priority rules so alerts do not get moved twice.
- You never check the `Newsletters` folder—unsubscribe from anything unread after 30 days rather than hoarding it.

## Sources (checked 2026-12-23)
- Google Support Create Rules to Filter Your Emails in Gmail: https://support.google.com/mail/answer/6579
- Microsoft Support — Manage Email Messages by Using Rules in Outlook: https://support.microsoft.com/en-us/outlook/mail/manage-email-messages-by-using-rules-in-outlook
- IETF RFC 5228 Sieve Email Filtering Language: https://datatracker.ietf.org/doc/html/rfc5228
