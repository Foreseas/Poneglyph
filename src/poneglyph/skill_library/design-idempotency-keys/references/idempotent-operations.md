# Idempotent operations and message handlers

Covers retry safety beyond the HTTP Idempotency-Key contract: queue
consumers, scheduled jobs, webhook receivers and non-HTTP handlers. Merged
from a former general idempotent-operations skill; the HTTP header contract
is in the design-idempotency-keys SKILL.md and idempotency-key-tables.md.

## What a timeout means

A timeout means the caller does not know the outcome. The operation might not
have started, might be in progress, or might have committed before its response
was lost. Retrying must preserve the effect of the same logical request.

Idempotency is about observable effects, not merely returning the same status.
A key is useful only if all competing executions consult a shared authority and
claim it atomically. Recording the key after performing the effect leaves a crash
window. Recording it before the effect without recovery can permanently suppress
unfinished work.

## Method for any operation or handler

1. Define what counts as the same operation. Scope a stable key to the caller or
   tenant and operation type. Preserve it across retries; generate a new key for
   genuinely new intent. For consumers, use a producer-assigned message or event
   id that stays the same across redeliveries; a delivery id only if the provider
   documents it as stable across redeliveries (GitHub's `X-GitHub-Delivery` is),
   never a receive count or timestamp.
2. Bind the key to the request's meaning. Store a fingerprint of canonical,
   semantically relevant input. Reject reuse with different input rather than
   returning an unrelated old result. Leave nondeterministic fields (timestamps,
   trace ids, retry counters) out of the fingerprint.
3. Use an atomic claim, commonly a uniqueness constraint on the scoped key.
   Define how concurrent duplicates observe in-progress work: a bounded wait or
   an explicit retryable response is preferable to starting a second execution.
4. Where possible, commit the business mutation, deduplication record, and
   replayable outcome in one transaction. Return the stored outcome for a
   completed duplicate.
5. Identify effects outside that transaction. A transactional outbox can make the
   handoff durable, but delivery can still repeat. The receiver needs a stable
   deduplication key or a reconciliation process. Do not promise exactly-once
   external effects when the receiver cannot enforce them.
6. Set retention and recovery rules. Retain keys for the supported retry horizon;
   expiry makes an old retry eligible to execute again unless a permanent unique
   constraint on the resource still blocks it (keep both consistent). For
   abandoned in-progress records, determine the actual outcome before permitting
   another effect: reclaim only with a lease and fencing token, and reconcile an
   uncertain external effect first (see the background reference).

## Failure modes specific to handlers

- A local cache is insufficient when workers do not share it or it can evict
  records within the retry horizon.
- Deduplication does not serialize different operations that compete for a
  scarce resource; that needs a race-safe write (prevent-database-race-conditions).
- Replaying a stored result must still respect caller identity and
  authorization; check the caller's scope before returning a cached response.
- Acknowledging a message before its dedup record and effect are committed loses
  work on a crash; acknowledge after commit.

Completion means sequential and simultaneous duplicates have one intended effect,
conflicting key reuse is rejected, and each crash boundary has a stated recovery
behavior. State assumptions where a remote system prevents that guarantee.

## Use an isolated fixture with observable effect counts and stored operation state.
Exercise the boundaries present in the actual design rather than introducing
infrastructure solely to reproduce this table.

| Case | Expected behavior |
| --- | --- |
| Same scoped key and same input after success | Replay the stored outcome; effect count stays one. |
| Same scoped key and different input | Reject the conflict; do not execute the new input. |
| Two simultaneous first attempts | Only one owns execution; the other waits within bounds or receives in-progress status. |
| Commit succeeds but response is lost | Retry reads the committed outcome. |
| Local transaction rolls back before commit | No partial business effect or completed deduplication record remains. |
| Worker dies after a durable claim | Recovery reconciles state instead of blindly clearing the claim. |
| External receiver succeeds but acknowledgement is lost | Redelivery uses the same downstream key; otherwise report the reconciliation limitation. |
| Same key under a different tenant | No cross-tenant result disclosure; keys are scoped to identity. |
| Retry arrives after retention expires | Behavior matches the documented retry horizon; no unbounded guarantee is claimed. |

For a create-order API, a unique `(tenant, operation, key)` record can refer to the
resulting order. In a single transaction, reserve that identity, create the order,
and store the response fields needed for replay. A separate unique order ID alone
does not help if each retry generates a new ID.
