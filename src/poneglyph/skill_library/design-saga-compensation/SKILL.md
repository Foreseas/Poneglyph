---
name: design-saga-compensation
description: "Keep a business operation that spans several services or databases consistent without a distributed transaction: model it as a saga of local steps classified as compensable, pivot or retryable, drive it from a durable log or workflow engine, and make compensations idempotent, non-aborting and safe when they arrive before or without their forward step. Use for checkout, booking, onboarding or payment flows that half-complete, refunds after failures, or a review of Temporal, Step Functions or hand-rolled orchestration. Gives rules models usually miss: authorize-then-capture instead of charge-then-refund, query status after a timeout before compensating, tombstones for early cancels, semantic locks for isolation, engine retry defaults."
metadata:
  version: "1.0.1"
  tags: "saga, sagas, saga-pattern, distributed-saga, long-running-transaction, long-lived-transaction, compensation, compensating-transaction, compensating-action, compensating-request, semantic-undo, rollback-across-services, cross-service-transaction, multi-service-workflow, distributed-transaction-without-2pc, no-2pc, orchestration, choreography, saga-orchestrator, saga-execution-coordinator, saga-log, saga-state-machine, process-manager, workflow-engine, durable-execution, temporal-saga, step-functions-saga, pivot-transaction, point-of-no-return, compensable-step, retryable-step, forward-recovery, backward-recovery, semantic-lock, pending-state, commutative-updates, pessimistic-view, reread-value, version-file, by-value, dirty-read, isolation-anomaly, stuck-saga, compensation-fails, double-refund, refund-after-timeout, cancel-before-book, order-payment-inventory-shipping, trip-booking, reservation-hold, abandoned-reservation, temporal, step-functions, authorize-capture, semantic-lock, tombstone"
  requires: "code-reading, test-execution"
  example-task: "Checkout reserves stock in the inventory service, charges the card through the payment service and then books shipping; when shipping fails we sometimes keep the money without stock held, and a timeout once left a customer charged with the order marked failed. Make the whole flow end consistently."
  resources: "references/compensation-matrix.md, references/background.md"
  status: "unverified"
  verified-by: "previous library text (Garcia-Molina and Salem sagas, McCaffrey distributed sagas); engine defaults from general knowledge of Temporal and AWS Step Functions docs, not re-read in this pass"
  not-checked: "exact current Temporal SDK retry defaults per language; Step Functions Express delivery semantics per invocation type"
---

# Design saga compensation

Inputs: every step with its owning service, what becomes visible outside
after it, which effects cannot be undone (captured money, sent email,
shipped goods), timeouts and retry behaviour of each call, and the engine or
messaging in use. Output: step table, orchestration design, compensation
contracts, isolation countermeasures, failure tests.

## Decision rules

- Order steps so that holds and reservations come first, one pivot (the point of no return) in the middle, and only retryable steps after it. Business refusals belong in forward steps before the pivot, never in a compensation.
- Prefer reversible forms over compensations: authorize the card (hold) before the pivot and capture after it; a void before capture is cheaper and cleaner than charge then refund. Same for stock: reserve, then commit.
- Forward steps carry an operation id and are idempotent; compensations are idempotent, retried until done, and cannot fail for business reasons.
- Cancel may arrive before or without its forward step: the participant stores a tombstone for that operation id, so a late forward request is rejected and the end state stays cancelled.
- A timeout is not a failure: query the participant's status by operation id (or retry the idempotent forward call) before deciding to compensate; compensating a step that actually succeeded later is the classic double effect.
- Isolation is gone: other transactions see intermediate states. Use a semantic lock (status PENDING that other flows respect), commutative updates, or re-read and verify values before the pivot.
- Drive the saga from durable state: a workflow engine or a saga log written in the same transaction as each local step (outbox), never from in-memory callbacks.
- Temporal: activities retry by default without an attempt limit; set `MaximumAttempts` and non-retryable error types deliberately, and run compensations in a context that survives workflow cancellation (Go `workflow.NewDisconnectedContext`). Step Functions: model compensation with `Catch` paths; Express workflows can run a state more than once, so activities must be idempotent.
- Irreversible effects (emails, notifications) go after the pivot, or get a follow-up message as their "compensation", decided with the business.
- Every saga instance has an owner-visible state and an alert when it is stuck past its deadline; humans need a repair action, not a database edit.

## Method

1. Write the step table (step, service, forward, visible effect, compensation, kind); use [the compensation matrix](references/compensation-matrix.md).
2. Reorder around one pivot; convert charges into authorize and capture where possible.
3. Define each participant's contract: operation id, idempotent forward, idempotent non-aborting compensation, tombstones, status query.
4. Choose orchestration (engine or saga log with outbox) and set retry policies per step.
5. Add isolation countermeasures and stuck-saga alerts.
6. Test: crash after each step, duplicate and reordered messages, cancel before forward, timeout then late success, compensation retried many times; the final state is always complete or fully compensated.

Theory and failure cases: [background](references/background.md).

## Boundaries

Publishing events reliably: transactional outbox skill. Retry timing:
backoff and timeouts skill. Duplicate requests: idempotency keys skill.
Done when every step and compensation has a contract and the failure tests
end in a consistent state.
