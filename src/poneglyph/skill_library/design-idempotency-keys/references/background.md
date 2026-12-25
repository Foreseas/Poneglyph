# Background, evidence and failure modes

Use when clients retry **non-idempotent** HTTP writes (POST/PATCH create,
charge, capture, subscribe, notify) after timeouts, connection drops, or
hedged requests and must not apply the side effect twice; when an API must
publish safe-retry semantics; when implementing a server-side dedup store
(DynamoDB/Redis/SQL) that caches the first response; or when reviewing code
that regenerates a key on every retry, scopes keys globally without tenant
isolation, or treats "idempotent" as "ignore the body." Inputs are which
operations are side-effecting, who generates the key (client vs SDK), key
format and TTL, multi-tenant scope attributes known only to the server, what
constitutes "same request" (full body vs subset fingerprint), concurrent-
retry policy, and whether failed responses are cached. Produce: header/field
contract, store schema (key, fingerprint, status, expiry, response),
replay/conflict/mismatch rules, TTL and prune policy, client retry guidance,
and tests that prove one side effect under retry storms.

Timeouts, jitter, and retry budgets for *already-allowed* calls are
`design-backoff-and-timeouts`. Dual-write (DB then broker) reliability is
`design-transactional-outbox` — that skill owns outbox+relay; consumers still
need **this** skill's keys or inbox ids for exactly-once *effects*. Multi-step
compensating workflows are `design-saga-compensation`. Webhook delivery and
signature verification are `deliver-and-verify-webhooks`. Row-level lost
updates and compare-and-swap are `prevent-database-race-conditions`.
The general retry-safety method for operations and message handlers (atomic
claim, crash windows, consumer dedup) is in
[idempotent operations](idempotent-operations.md);
this skill specializes it for HTTP Idempotency-Key contracts.
**This skill owns client/server idempotency keys, request dedup stores,
replay semantics, key scope/TTL, and response caching for retries.** Combine
them; do not merge knobs.

## Knowledge that changes decisions

- **Idempotency-Key makes POST/PATCH retry-safe.** RFC 9110: GET/PUT/DELETE
  are idempotent by method; POST/PATCH are not. Client supplies a unique key;
  server recognizes retries of the *same* request (Stripe Idempotent Requests;
  IETF `draft-ietf-httpapi-idempotency-key-header`; Adyen; Shopify). Lab 1–2,
  9–10.
- **Client generates; server stores.** Prefer UUID v4 (122 random bits) or ≥128-bit random;
  max length commonly 64–255 chars; never PII as the key (Stripe). Server
  binds the key to a **composite** store key (e.g. account / API-key id +
  client key) so clients cannot read each other's cached responses (IETF
  Security Considerations). Lab 6, 14.
- **Save after execution begins; replay status + body.** Stripe API v1: after
  the endpoint starts, save status code and body — **including 500s** — and
  return that on matching retries. Do not save when validation fails before
  execution (client may fix and reuse). Powertools: COMPLETE record holds
  JSON result; unhandled exceptions **delete** the IN_PROGRESS lock so a
  clean retry can run. Lab 2, 11–12.
- **Fingerprint the payload.** Same key + different parameters is misuse:
  Stripe `idempotency_error`; IETF recommends **422**; Powertools
  `payload_validation_jmespath` / validation hash. Compare canonical body
  (or selected fields) — not "key alone." Lab 3, 15, 18.
- **IN_PROGRESS is a lock.** Concurrent retry while the first attempt is
  still running must not double-execute: return **409 Conflict** (IETF;
  Shopify Payment Service; Adyen transient / 409–422) and let the client
  retry shortly. Powertools raises `IdempotencyAlreadyInProgressError`.
  Expire in-progress with a shorter TTL than the result TTL so a timed-out
  worker does not deadlock the key forever. Lab 5, 13, 16.
- **Publish TTL; prune then treat as new.** Stripe removes keys after ≥24h
  and will execute a *new* request if the key is reused after prune. Adyen
  7–14 days company-scoped. Powertools default `expires_after_seconds=3600`.
  Document the window; clients must not assume infinite memory. Lab 4.
- **Scope is part of the mechanism.** Adyen: keys unique per company
  account. Powertools: hash includes function name / prefix so similar
  handlers do not collide. Always include tenant/account in the store key.
  Lab 6.
- **Optional vs required.** AIP-155: `request_id` should be optional but
  *providing it must guarantee idempotency*. If the operation requires a
  key, missing key → **400** with docs link (IETF). If optional and absent,
  run without dedup (Powertools `raise_on_no_idempotency_key=False`). Lab
  7–8.
- **Stale success responses.** AIP-155: if the historical response cannot be
  reconstructed, returning current resource state is acceptable — still one
  create. Prefer storing the original response when cheap.
- **Not the same as etag / optimistic concurrency.** Etag aborts a retry
  after a successful update (AIP-154); request_id **replays success** so the
  client that never saw the first response gets OK. Use both when freshness
  and retry-safety both matter.
- **Measured lab (Python 3.13.5, the author's own, files not included):
  19/19** — execute, replay, mismatch, TTL, concurrent 409, scope,
  missing/optional, GET/DELETE, error replay, exception unlock, in-progress
  reclaim, entropy, fingerprint, concurrent single side-effect, multi-replay.

## Reclaiming claims, uncertain outcomes and expiry (engineering rules)

These rules are not in the HTTP drafts, which stop at "respond with a
conflict while the first request runs"; they follow from the crash windows in
[idempotent operations](idempotent-operations.md).

- **An expired IN_PROGRESS claim is not proof that the first attempt died.**
  A slow worker, a paused process or a network partition can still finish
  after another worker reclaimed the key. Reclaiming by "delete the lock
  and run again" can therefore execute the effect twice at the same time.
  Use a lease with a fencing token: the claim row carries an `attempt` (or
  version) counter; reclaim is one conditional update (`SET attempt = attempt
  + 1, locked_until = now() + lease WHERE key = :k AND status = 'IN_PROGRESS'
  AND locked_until < now() AND attempt = :seen`) so only one worker wins; the
  completion write and every effect are conditional on the attempt the worker
  holds (`WHERE attempt = :mine`), so a stale worker's write affects zero rows
  and it must abort. Make the lease longer than the maximum request time plus
  clock skew, and take time from the database, not from application hosts.
- **When the effect is in the same database transaction as the key record,**
  a crashed or stale attempt left no effect, the fenced completion is
  enough, and reclaiming is safe.
- **When the effect is an external call (a payment provider, an email),**
  the crash window is between the call and the record. Do not reissue blindly.
  Derive a downstream idempotency key from the client's key (stable across
  attempts, never from the attempt number) and send it with every try, so the
  provider deduplicates; and mark the record `UNKNOWN` (not `FAILED`) after a
  timeout or an expired claim. A reconciliation step then asks the provider
  by that key or merchant reference whether the charge exists, and settles
  the record to COMPLETE or FAILED before any new attempt runs. The client
  sees 409 with Retry-After or a pending status for an UNKNOWN record,
  never a second charge. A provider without lookup or key support means you
  cannot promise exactly-once; say so and route to manual reconciliation.
- **Key-record expiry and business uniqueness must agree.** The dedup
  record is pruned after the published TTL (Stripe v1: at least 24 hours,
  then the key is treated as new). If the resource also has a permanent
  unique constraint such as `UNIQUE (customer_id, client_order_id)`, a retry
  after the record expired hits the constraint: return the existing resource
  (or a documented conflict), not a duplicate and not a raw 500. Pick one
  semantics and write it down: either the key is bound to the resource
  forever (constraint permanent, TTL only trims cached responses), or the
  key is reusable after the TTL (no permanent constraint on the key; any
  uniqueness is bounded by the same window, for example by pruning the key
  column together with the record). Never combine a reusable-after-expiry
  claim with a permanent constraint on the same key.
- **Test the reclaim.** A deterministic race test: worker A claims and stalls
  past the lease, worker B reclaims and completes, A resumes and tries to
  complete; assert exactly one effect and that A's write affected zero rows.

## Method

1. List side-effecting endpoints (POST/PATCH charges, creates, captures).
   Skip GET (safe) for keys; DELETE is idempotent by definition (RFC 9110) so a key is optional, but it still has an effect.
2. Contract: `Idempotency-Key` header (or AIP-155 `request_id` / body field).
   Document format (UUID4), max length, TTL, and error codes (400/409/422).
3. Client: mint one key per logical user action; **persist and reuse** across
   retries and process restarts; never regenerate on timeout.
4. Server store schema: composite `scope#client_key`, payload fingerprint,
   status `IN_PROGRESS|COMPLETE`, `expires_at`, `in_progress_expires_at`,
   cached status+body (+ optional validation hash).
5. Flow: validate key entropy → conditional put IN_PROGRESS → execute →
   write COMPLETE with response. On COMPLETE+match → replay. On COMPLETE+
   mismatch → 422. On IN_PROGRESS+match → 409. On expired → treat as new.
6. On handler crash before COMPLETE: delete IN_PROGRESS (or let in-progress
   TTL expire) so retries are not wedged, but only when no effect can have
   happened; otherwise mark UNKNOWN and use fenced reclaim or reconciliation.
7. Size TTL ≥ max client retry window (often 24h for payments); prune with
   TTL index (DynamoDB TTL is eventually consistent — also check timestamps
   in application code, per Powertools).
8. Observe: first-executions, replays, mismatches, in-progress conflicts,
   store errors. Alert on mismatch spikes (client bugs) and conflict storms.
9. Prove in CI: double-charge under retry; mismatch; concurrent 409; TTL
   reclaim (this lab).
10. Cross-link outbox/saga/webhook paths: derive payment API keys from event
    ids when the effect cannot share the consumer transaction.

## Failure modes

- **New key on every retry** — every attempt is a first request; double
  charge (client bug).
- **Key without payload check** — same key changes amount; silent wrong
  replay or wrong charge (lab 3).
- **No IN_PROGRESS lock** — concurrent retries both execute (lab 5, 16).
- **Global key space** — tenant A replays tenant B's response (IETF data
  leak); fix with composite scope (lab 6).
- **TTL too short vs retry window** — prune then second charge (lab 4).
- **IN_PROGRESS never expires** — worker death deadlocks the key; clients
  spin on 409. The opposite error is equally real: reclaiming an expired
  claim without a fencing token lets the slow first worker and the new
  worker both run the effect.
- **Cache only 2xx** — timeout after 500 left client retrying into a new
  side effect; Stripe v1 caches errors too (lab 11).
- **Low-entropy keys** — enumeration / injection against the dedup store
  (IETF); reject short keys (lab 14).
- **Treating outbox event_id as HTTP Idempotency-Key without a store** —
  at-least-once relay still duplicates effects at the edge.
- **Regenerating Powertools key from full event including timestamps** —
  every retry looks unique; use stable subset / explicit header field.

## Application rules

- Prefer **design-idempotency-keys** when the bug is *retried POST/PATCH
  applying a side effect more than once* or *missing response replay*.
- Prefer **design-transactional-outbox** when the bug is *DB commit and
  broker publish diverge*.
- Prefer **design-saga-compensation** when the bug is *multi-step business
  transaction needing undo*.
- Prefer **deliver-and-verify-webhooks** when the bug is *untrusted inbound
  callbacks / signature / replay of webhook deliveries*.
- Prefer **prevent-database-race-conditions** when the bug is *concurrent
  row updates without version/CAS*.
- Prefer **design-backoff-and-timeouts** when the bug is *when/how often to
  retry*, not *whether retry is safe*.
- Use [idempotent operations](idempotent-operations.md) when the
  duplicate comes from a queue consumer, job, or non-HTTP handler rather than
  an HTTP key contract.
- English identifiers and docs in repo skills; keep cross-links to sibling
  skill ids exact.

## References

Primary mechanisms, ownership matrix, status codes, and counterexamples:
`references/idempotency-key-tables.md`.
