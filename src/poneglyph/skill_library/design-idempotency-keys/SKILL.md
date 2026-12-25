---
name: design-idempotency-keys
description: "Make non-idempotent writes (POST/PATCH create, charge, capture) safe to retry when a client times out and retries: the client mints and persists one high-entropy Idempotency-Key per logical action, the server stores a tenant-scoped record with payload fingerprint and IN_PROGRESS lease and replays the saved response, rejects key reuse with a different payload (422) and concurrent duplicates (409), reclaims expired claims only with a fencing token so two executions cannot run at once, marks uncertain payment outcomes UNKNOWN and reconciles with the provider before retrying, and keeps key expiry consistent with any permanent uniqueness constraint."
metadata:
  version: "1.0.5"
  tags: "idempotency, idempotency-key, Idempotency-Key, request-id, request_id, AIP-155, stripe-idempotency, adyen-idempotency, shopify-idempotency, aws-powertools-idempotency, idempotent-requests, request-dedup, dedup-store, response-replay, payload-fingerprint, in-progress-lock, idempotency-ttl, key-scope, composite-key, uuid4-idempotency, http-409-idempotency, http-422-idempotency, idempotency-error, retry-safe-post, exactly-once-adjacent, at-least-once-client, payment-idempotency, ietf-idempotency-key-header"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Checkout POSTs /charges; clients retry on timeout and we double-charge. Add Idempotency-Key handling with scoped dedup store, payload fingerprint, 24h response replay, 409 while in flight, and 422 on key reuse with different body."
  resources: "references/idempotency-key-tables.md, references/idempotent-operations.md, references/background.md"
  status: "verified"
  verified-by: "compared key scope and lifetime, replay, status codes, fingerprint and in-progress rules against the Stripe v1 and v2 docs, IETF draft-ietf-httpapi-idempotency-key-header-09, Google AIP-155 and AIP-154, Adyen, the Shopify docs and engineering blog, AWS Powertools docs and source, RFC 9562, RFC 9110 and the GitHub webhook docs"
  sources-checked: "2026-12-25"
  basis: "Stripe idempotent requests docs and IETF draft-ietf-httpapi-idempotency-key-header read 2026-12-12; lease and fencing rules are engineering guidance, not from those sources; blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "fenced reclaim not run against a real database; payment provider lookup APIs other than the documented key behaviour; broker-specific delivery id semantics; the lab behind the lab notes was not repeated"
---
# Design idempotency keys

Use when clients retry non-idempotent writes (POST/PATCH create, charge, capture, subscribe) after timeouts, connection drops or hedged requests and the side effect must not apply twice (for example a mobile client times out on "create order", retries, and the customer gets two orders); when an API must publish safe-retry semantics; when building a server-side dedup store; or when reviewing code that regenerates the key per retry, scopes keys globally, or reclaims stuck claims. Inputs: which operations have side effects, who mints the key, key format and TTL, tenant scope, what "same request" means, whether the effect is in the same database transaction or an external call (payment provider). Output: header contract, store schema, replay/conflict/mismatch rules, claim recovery, TTL and uniqueness policy, client guidance, tests.

## Decision rules

- A timeout means the outcome is unknown: it may not have started, still be running, or have committed with the response lost. The retry must preserve the effect of the same logical request.
- Client mints one key per logical action (UUID v4 carries 122 random bits, RFC 9562; or any 128-bit random value; no PII), persists it with the pending action and reuses it across retries and restarts. Never a new key on timeout.
- Server stores `scope#key` (account or API client plus client key), a payload fingerprint (canonical body without transport timestamps and trace ids; keep business fields such as a scheduled-for date), status `IN_PROGRESS|COMPLETE|UNKNOWN`, a lease deadline, an attempt counter plus a per-claim generation id (so a late worker from a deleted and recreated record cannot match), the response, and a retention time.
- Flow: validate key, conditional insert as IN_PROGRESS, execute, store response, mark COMPLETE. Matching COMPLETE replays status and body (errors after execution began too). Same key, different payload: 422. Matching IN_PROGRESS: 409 with Retry-After. Missing key on a required operation: 400. Validation failures before execution are not stored.
- Where possible the effect, the key record and the response commit in one database transaction; then a crash before commit left nothing and the retry runs, while a crash or dropped connection during commit leaves the outcome unknown: the retry finds the committed record and replays it, so always look the record up first.
- Reclaiming an expired IN_PROGRESS claim must not allow two concurrent executions: expiry proves nothing about a slow worker. Reclaim with one conditional update that bumps an attempt number (fencing token) and only if the lease passed; completion and every effect are conditional on the worker's own attempt, so a stale worker's write affects zero rows and it aborts. Lease longer than the maximum request time plus skew, time taken from the database.
- Uncertain outcome of an external call (payment): mark the record UNKNOWN after a timeout or expired claim, not FAILED, and do not reissue blindly. Send a downstream idempotency key derived from tenant, operation and the client's key (stable across attempts) on every try, then reconcile by asking the provider by that key or reference whether the charge exists before settling to COMPLETE or FAILED. While UNKNOWN the client gets a pending/409 answer, never a second charge. No provider lookup or key support means no exactly-once promise: say so and queue manual reconciliation.
- Expiry and uniqueness must agree. Publish the TTL; after it the key is treated as new. If the resource also has a permanent `UNIQUE (customer_id, client_order_id)`, a retry after record expiry must return the existing resource (or a documented conflict), never a duplicate or a raw 500. Choose: key bound to the resource forever (constraint permanent, TTL only trims cached responses) or key reusable after the TTL (uniqueness bounded by the same window). Never combine "reusable after expiry" with a permanent constraint on the same key.
- Scope by tenant so no client reads another's cached response; check the caller's authorization before replaying.
- Idempotency keys do not serialize different operations competing for a scarce resource (use a race-safe write) and do not replace an outbox or a saga.

## Tests that must exist

- Retry storm: N concurrent identical requests produce one effect, one 2xx plus replays/409s.
- Same key with a different body returns 422 and executes nothing; key under another tenant shares nothing.
- Fenced reclaim race: worker A stalls past the lease, B reclaims and completes, A resumes; exactly one effect and A's completion writes zero rows.
- Crash before completion (in-transaction effect): retry runs once; external effect: record goes UNKNOWN, reconciliation settles it, no second charge.
- Retry after TTL with and without the permanent unique constraint behaves as documented.
- Client test: timeout, app restart, retry reuses the stored key.

Done when sequential and simultaneous duplicates have one intended effect, each crash boundary has a stated recovery, and expiry semantics are documented and tested.

## Boundaries

Mechanisms, evidence and the reclaim/reconcile rules: [background](references/background.md); [status codes and counterexamples](references/idempotency-key-tables.md); [queue consumers and jobs](references/idempotent-operations.md). Retry timing is design-backoff-and-timeouts; publish reliability is design-transactional-outbox; undo workflows are design-saga-compensation; row races are prevent-database-race-conditions.
