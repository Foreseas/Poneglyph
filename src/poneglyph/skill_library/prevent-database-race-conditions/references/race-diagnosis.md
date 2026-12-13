# Diagnosing races and a worked inventory schedule

Merged from a former race-diagnosis skill. Use it to find and prove a race
before choosing the mechanism from the prevent-database-race-conditions
SKILL.md.

## Output of a diagnosis

A concrete invariant, a failing interleaving, the smallest suitable
enforcement change, and a verification case that would fail before the fix.
If execution is unavailable, produce a reasoned schedule and clearly
distinguish it from a reproduced failure.

## Why races hide

A check and the write it permits are one logical decision. If another request can
change the checked state between them, both requests may pass individually while
their combined result is invalid. For example, both read `remaining = 1`, both
approve a purchase, and both write `remaining = 0`; a plausible final counter can
hide two successful purchases.

Atomicity belongs at the authority shared by all writers. A process-local mutex
cannot coordinate separate workers or app instances. A transaction alone does not
prove the invariant: its isolation level, predicates, locks, and constraints
determine which interleavings remain possible. An idempotency key deduplicates
the same logical operation; different keys, or different users, can still compete
for the same inventory.

## Diagnosis steps

1. Express the invariant independently of code: at most one successful consume,
   no negative balance, or no more confirmed sales than available stock.
2. Find every writer and the authoritative state. Mark the read, check, write,
   commit, and external side effects for each request.
3. Construct the shortest overlapping schedule that violates the invariant.
   Correlate accepted operations with persisted state; response codes alone are
   insufficient evidence.
4. Enforce the decision atomically: a conditional update whose affected-row count
   decides success, a uniqueness constraint, or locking the shared record within
   a transaction.
5. Verify with synchronized concurrent attempts in an isolated test environment.
   Check both successes and final state, plus rejection and retry paths. Prefer
   explicit barriers at the suspected window over timing-dependent sleeps.

Do not use a retry loop as the fix for an operation that is unsafe to repeat.
Locks that expire before a write finishes may require fencing at the state owner.
Transactions cannot roll back an already sent external effect; identify that
boundary separately. Reproduce against local fixtures or within an authorized
environment only.

A diagnosis is complete when the proposed fix excludes the demonstrated schedule
and the verification checks the business invariant, not merely the absence of
exceptions.

## Initial state: one item remains. Each purchase reads availability, creates an
order, then writes the decremented value.

| Step | Request A | Request B |
| --- | --- | --- |
| 1 | Reads remaining = 1 | |
| 2 | | Reads remaining = 1 |
| 3 | Creates order A | |
| 4 | | Creates order B |
| 5 | Writes remaining = 0 | |
| 6 | | Writes remaining = 0 |

The counter is nonnegative, yet confirmed orders exceed stock. Both measurements
must appear in the regression test.

A possible enforcement point is a conditional update:

```sql
UPDATE inventory
SET remaining = remaining - 1
WHERE item_id = :item_id AND remaining > 0;
```

Require exactly one affected row before creating the order. Keep the update and
order creation in the same transaction so a failed order does not consume stock.
Confirm the actual database's concurrency and isolation behavior; this sketch is
not a portable proof for every engine. An external fulfillment call belongs after
a durable handoff and needs its own duplicate handling.

Run two attempts with different operation IDs against the same item. Assert one
confirmed order, one rejected attempt, and remaining = 0. Then retry the successful
operation using its original ID and verify that it creates no second order.
