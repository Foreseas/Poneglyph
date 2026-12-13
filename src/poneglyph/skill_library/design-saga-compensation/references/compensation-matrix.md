# Compensation matrix and failure cases

Use this when classifying saga steps and deciding what the coordinator does
for each outcome. The core skill is usable without it.

## Classifying a step

| Question | If yes |
| --- | --- |
| Can a later action restore an equivalent business state? | Compensable; define the compensation now. |
| Does it move money, ship goods, notify a person or call a provider that cannot reverse? | Irreversible; make it the pivot or move it after the pivot. |
| Can it fail for a business reason (rule, stock, limit, fraud)? | Must sit before the pivot. |
| Can it only fail transiently (network, overload, deploy)? | May sit after the pivot as a retryable step. |
| Does it mix a reversible and an irreversible effect? | Split it into two steps. |
| Can the real action be replaced by a hold with expiry? | Prefer the hold before the pivot and the confirm after it. |

Typical order for checkout: validate order, reserve stock (hold with expiry),
authorize payment (hold), create shipment draft, capture payment (pivot),
confirm stock, book carrier, send confirmation email (retryable steps).

## Coordinator outcome table

| Step outcome | Meaning | Coordinator action |
| --- | --- | --- |
| Not started | Nothing happened | No compensation for this step; compensate earlier completed steps if aborting. |
| Business rejection | Participant refused and did nothing | Abort; compensate completed steps in reverse order. |
| Transient failure before effect | Safe to repeat | Retry with backoff using the same operation id. |
| Timeout or lost reply | Effect may exist | Retry idempotently with the same operation id until a definite answer, or abort and run the compensation, which must no-op if the effect is absent. |
| Completed | Effect exists | Record completion; continue or, on later abort, compensate. |
| Started logged, completion not logged (coordinator crash) | Unsafe state | Resolve as timeout: retry or compensate, never assume nothing happened. |
| Compensation failed transiently | Undo still owed | Retry with backoff; after a bounded time alert and park in a manual queue with full context. |
| Compensation target missing | Forward never happened or already undone | Treat as success and record a tombstone. |
| Forward request arrives after its compensation | Late or duplicate delivery | Participant sees the tombstone and rejects it; final state stays compensated. |

## Participant contract per operation id

- Store the operation id with the effect in the same local transaction.
- A repeated forward request with the same id returns the stored result.
- A compensation with an unknown id writes a tombstone and succeeds.
- A forward request whose id has a tombstone is rejected without effect.
- A compensation never fails for business reasons; if undo is impossible
  (goods already shipped), the step was misclassified and belongs after the pivot.

## Isolation countermeasure picker

| Anomaly risk | Countermeasure |
| --- | --- |
| Others act on data a saga may still undo | Semantic lock: explicit pending state; readers show it as pending, writers refuse or queue. |
| Compensation overwrites concurrent change | Commutative updates: apply deltas (release 2 units) instead of setting absolute values. |
| Dirty read would cause real harm | Pessimistic view: move that update after the pivot so it is never undone. |
| Value may change between read and write within the saga | Reread value: version check before update; restart the step on mismatch. |
| Operations on a record can arrive out of order | Version file: record operations per record and apply them in a defined order. |
| Some requests are too risky for saga semantics | By value: route high-risk requests through stronger coordination. |

## Failure-injection checklist

For every step i: business rejection at i; transient failure at i;
timeout after the effect at i; coordinator crash after "started i" and after
"completed i"; duplicate delivery of request i and of compensation i;
compensation i delivered before request i; compensation i failing three times
then succeeding; two sagas touching the same record concurrently. Expected
end state for each: complete, or fully compensated with no double effect and
no orphaned hold.
