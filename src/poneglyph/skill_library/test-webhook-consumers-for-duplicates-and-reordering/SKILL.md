---
name: test-webhook-consumers-for-duplicates-and-reordering
description: "use this when testing background job workers or webhook handlers (Stripe, SQS, RabbitMQ, Kafka) that run under at-least-once delivery and needing automated tests proving duplicate deliveries, concurrent redeliveries, and stale out-of-order events never corrupt state or double-charge users. Not for load/stress testing."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "testing, webhooks, queues, distributed-systems, idempotency, reliability"
  example-task: "Write integration tests verifying a billing webhook consumer safely ignores a duplicate `invoice.paid` event and does not overwrite a `canceled` subscription with a delayed `active` event."
---
# Test webhook and queue consumers for duplicate and out-of-order delivery

## When to use / not
- Use on every consumer of asynchronous webhooks, message queues, or event buses where at-least-once delivery is the norm.
- Not for synchronous single-request unit tests that do not touch persistence or state transitions.

## Steps
1. **Test sequential duplicate delivery (idempotency):** scope deduplication keys by `(provider, account_id, event_id)` (not bare `event_id`), deliver the exact same event twice in a row, and assert the consumer returns the provider's ACK status (typically `2xx`) both times while database state and external side effects run **only once**.
2. **Test CONCURRENT duplicate delivery (race condition):** synchronize 2–5 workers at a barrier to fire the exact same event simultaneously, verifying deduplication relies on an atomic `UNIQUE(provider, account_id, event_id)` constraint or `INSERT ... ON CONFLICT DO NOTHING`—never a racy `SELECT` then `INSERT`.
3. **Test out-of-order event arrival (stale overwrite):** deliver a newer state transition first (e.g. `order.shipped` or `version=5` / `t=10:05`), then deliver an older delayed event (`order.paid` or `version=4` / `t=10:01`), and assert the consumer refuses to regress state (using monotonic version checks, timestamps, or a strict state machine).
4. **Test mid-handler crash after an external side effect:** simulate a crash **after** executing an external API call (or DB write) and **before** recording completion/ACKing, then redeliver the event and verify the retry reconciles idempotently without duplicating the external side effect or leaving orphaned records.
5. **Test malformed poison messages against the provider's real retry rules:** inject a schema-invalid payload and verify how your actual provider treats non-`2xx` responses (note: many webhook senders such as Stripe retry `400` responses too!)—route permanently invalid events to a Dead-Letter Queue or explicit quarantine table rather than assuming `400` stops retries.

## Pitfalls
- Only testing the happy path (`created -> paid -> shipped` once each in perfect order) — misses the exact production failures at-least-once brokers guarantee.
- Checking `if (!seen.has(id))` in process memory instead of durable DB storage — breaks instantly across multiple worker replicas or restarts.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
