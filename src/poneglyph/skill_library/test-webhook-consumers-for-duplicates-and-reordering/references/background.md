# Test webhook and queue consumers for duplicate and out-of-order delivery: background

## Notes
Every production webhook and queue system eventually delivers duplicates, concurrent bursts, mid-handler crashes, and out-of-order messages; five small automated tests catch those bugs before deploy.

## Result format
An automated consumer test suite covering all five cases: sequential duplicates, synchronized concurrent race duplicates, out-of-order stale events, crash recovery after an external side effect, and poison payloads under the provider's real retry policy.

## Failure cases
- Concurrent duplicate test flakes intermittently: replace the application-level `EXISTS` check with a database `UNIQUE` constraint on `(provider, event_id)` inside the same transaction as the state update.
- Upstream webhook omits a monotonic version number: fetch the authoritative current object state from the provider API on receipt or enforce an explicit forward-only state machine.

## Sources (checked 2026-12-23)
- Stripe Docs: Webhooks Overview, Retries & Idempotency (https://docs.stripe.com/webhooks)
- AWS SQS Developer Guide: At-Least-Once Delivery & Idempotent Consumers (https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues.html)
