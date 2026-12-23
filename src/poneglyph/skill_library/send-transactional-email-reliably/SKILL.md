---
name: send-transactional-email-reliably
description: "Use this when an app sends transactional email (password resets, receipts, notifications) through an ESP or SMTP. Covers sending asynchronously with retries, idempotency to avoid duplicates, bounce and complaint webhooks, suppression lists, separate streams for transactional vs marketing, List-Unsubscribe headers (one-click, RFC 8058), and testing without emailing real users."
metadata:
  version: "1.0.1"
  tags: "transactional-email, email-delivery, bounces, suppression-list, list-unsubscribe, esp, smtp"
  example-task: "Our app sends emails synchronously in request handlers; when the ESP is slow requests time out, some users get duplicates, and we keep emailing hard-bounced addresses. Fix the email pipeline."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Send transactional email reliably

## Decision table

| Situation | Do |
| --- | --- |
| Send path | enqueue a job in the same transaction as the business change (outbox), worker sends |
| Duplicates | idempotency key per logical email (e.g. reset-<token-id>), recorded before/after send |
| Bounces and complaints | ESP webhooks update a suppression table; check it before sending |
| Bulk or marketing mail | separate stream/subdomain, List-Unsubscribe + List-Unsubscribe-Post one-click headers (required by Gmail/Yahoo for bulk senders since 2024) |

## Commands and code

```text
List-Unsubscribe: <https://example.com/u/abc123>, <mailto:unsub@example.com?subject=abc123>
List-Unsubscribe-Post: List-Unsubscribe=One-Click
worker: if suppressed(to) -> skip; send(msg, idempotency_key=key); SMTP 4yz/timeout -> retry with backoff, 5yz -> mark failed; HTTP API 429/5xx -> retry, other 4xx -> mark failed
dev/test: route all mail to a catcher (Mailpit) or the ESP sandbox
```

## Pitfalls

- Retrying after a timeout can send twice if the ESP accepted the first request; use the ESP's idempotency support where available.
- Hard bounces must stop future sends immediately; repeated sends damage sender reputation.
- Staging environments with real user data must never send real email; enforce an allow-list.
- Sender authentication (SPF, DKIM, DMARC) is a prerequisite; see the email sender authentication skill.
