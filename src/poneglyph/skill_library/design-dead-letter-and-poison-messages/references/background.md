# Design dead-letter and poison-message handling: background

Longer explanation kept from the previous version of this skill (1.0.1). The SKILL.md rules take precedence where they differ.

Use when **queue or stream consumers** must absorb durable failures without
blocking healthy work, and when operators need a **controlled path to inspect
and redrive** exhausted messages. Inputs are the broker (SQS, RabbitMQ, Kafka,
Redis Streams, …), whether **ordering / FIFO groups / partitions** matter, how
failures are classified (validation, schema, dependency outage, handler bug),
how attempt and age are stored, DLQ retention and bound, and whether effects
are idempotent. Produce: a **classification policy** (permanent → quarantine
fast; transient → bounded retry), a **durable budget** (count and/or age that
survives restarts), an **atomic dead-letter path** into a bounded sink, an
**order/partition policy** (quarantine unblocks vs exact-order halt), and a
**replay checklist** (fix cause → sample → poison gate → idempotency →
rate limit → re-quarantine).

**Cross-skill ownership.** Spacing and jitter for *RPC/HTTP client* calls,
attempt budgets on outbound APIs, and deadline propagation are
`design-backoff-and-timeouts` — that skill does not own broker receive-count
caps, DLQ sinks, or poison-pill offset advance. Signing, verifying, and
retrying *webhook HTTP deliveries* over days is
`deliver-and-verify-webhooks`. Compensating multi-service business steps is
`design-saga-compensation`. Queue depth, reject-on-full, and CoDel-style
delay management are `design-backpressure-and-bounded-queues`. Consumer
stop-claim on shutdown is `design-graceful-shutdown-and-health-checks`.
Outbox relay at-least-once and consumer inbox dedup are
`design-transactional-outbox` / `design-idempotency-keys`. **This skill owns
terminal policy for messages that keep failing:** permanent vs transient
classification, durable delivery budgets, dead-letter / quarantine as a
bounded sink, Kafka deserialization poison pills, FIFO/order vs quarantine
trade-offs, death metadata, atomic relocate, and safe redrive.

## Knowledge that changes decisions

- **A poison message fails for a durable reason; time and backoff do not heal
  it.** Malformed payload, unsupported schema version, deleted tenant,
  impossible state transition, or a handler bug triggered only by that shape
  will fail again after exponential backoff. Without a **terminal policy**,
  the message consumes delivery capacity forever and can **block later work**
  on the same FIFO group or Kafka partition (lab poison-loop). Transient
  failures (timeouts, 429/503, dependency blips) still need a bounded reclaim policy
  with backoff spacing — then the same terminal path if the budget exhausts.

- **Attempt and age budgets must be durable, not process-local.** A counter
  in worker memory resets on crash or rolling deploy, so a crash-looping
  worker **rearms the budget** and retries poison forever — the stall shape
  the cap exists to end. Prefer broker-native counts (SQS receive count /
  `maxReceiveCount`, RabbitMQ quorum `delivery-limit`, stream pending-entry
  delivery count) or **persisted** attempt / `first_seen_at` on the message
  or in a side store read on every reclaim (lab durable-budget). Cap both
  **count** and **age** when possible so a message that fails slowly still
  terminates.

- **Dead-letter is a quarantine sink, not a second hot lane.** Exhausted
  messages move to a DLQ/DLT/graveyard for diagnosis and controlled redrive.
  Do not attach the primary consumer group to the DLQ. **Bound** the sink
  (MAXLEN / retention / alarm on depth): a schema-drift flood dead-letters at
  ingest rate and an unbounded graveyard is a platform OOM vector (lab
  bounded-dlq). SQS: set DLQ **retention longer than the source** — for
  standard queues the enqueue timestamp is unchanged on move, so a short DLQ
  retention deletes messages that still had source life left.

- **Classify before you burn the budget.** Permanent/validation/schema
  failures should dead-letter **immediately** (or after one confirm) rather
  than spending `maxReceiveCount` on inevitable failure. Unknown or transient
  errors spend the budget. Republished retry-queue messages must carry
  immutable original id, `first_seen_at`, and accumulated attempts so the
  budget is not reset by hop (lab classify).

- **Kafka poison pills block the partition until the offset advances.** A
  record that cannot be deserialized (or always throws before commit) leaves
  the consumer seeking the same offset in a tight loop; **all later records
  on that partition stall**. Handle deserialization *before* the listener
  (e.g. ErrorHandlingDeserializer + DeadLetterPublishingRecoverer / DLT) so
  the poison is logged or published to `<topic>.DLT` and the offset moves
  (Confluent / Spring Kafka poison-pill guidance; lab kafka-pill). Processing
  failures after deserialize still need retry-then-DLT with a finite attempt
  count; infinite in-place retry without DLT recreates the stall for handler
  bugs.

- **FIFO / ordered lanes: quarantine unblocks the group but breaks exact
  sequence.** SQS FIFO: while messages from a message group are in flight,
  later messages in that group are held; moving poison to a DLQ **unblocks**
  the group but **removes that item from the original order**. AWS cautions
  against a DLQ when the application must preserve exact FIFO order without
  interruption (e.g. edit decision lists). Decide explicitly: **quarantine
  and continue** (accept a gap) vs **halt the group** until an operator
  fixes or skips (lab fifo-policy).

- **Relocate to the DLQ must be atomic.** Non-atomic “publish to DLQ then
  ack source” copies into the DLQ on crash between the two steps;
  “ack then publish” loses the message. Prefer broker redrive policies,
  single Lua/script moves, or transactional outbox-style relocate so a
  relocate either fully happened or never started (lab atomic-move).

- **RabbitMQ DLX is not only “rejected.”** Messages dead-letter on reject
  without requeue, per-message TTL, queue length overflow, or quorum
  **delivery-limit**. Recorded `x-death` / `x-opt-deaths` history is the
  durable attempt trail for replay gates. Classic DLX republish without
  confirms can lose messages; quorum queues can provide **at-least-once**
  dead-lettering. Detect **dead-letter cycles** (same queue twice without a
  rejection in the cycle) and drop rather than loop forever.

- **Blind redrive is a side-effect reinjection.** Many dead-lettered jobs
  failed *after* partial work (encode uploaded, ACK never reached). Naive
  `for msg in dlq: publish(msg)` re-fires completed work, walks poison straight
  back into the DLQ, and can slam a just-recovered dependency at line rate.
  Safe replay: **fix root cause first** → sample failure classes →
  **poison gate** (schema + death-count threshold → quarantine, never
  replay) → **idempotency / completed-key gate** → **rate-limited**
  re-enqueue with `replay_run_id` labels → monitor DLQ **re-entry** and
  stop (lab safe-replay). Resetting attempt to 0 on intentional replay is
  fine only after the gate; never reset on automatic reclaim.

## Method

1. **Name the failure classes** — permanent (validation, schema, invariant),
   transient (timeout, 429/503), poison-by-shape (always throws), overload.
2. **Pick the durable budget** — broker receive/delivery count and/or
   persisted attempt + `first_seen_at` age; never memory-only.
3. **Wire terminal routing** — permanent → DLQ/quarantine fast; transient →
   reclaim with backoff (spacing from `design-backoff-and-timeouts`) until
   budget; then DLQ.
4. **Make relocate atomic and bound the sink** — redrive policy / scripted
   move; retention > source (SQS standard); MAXLEN + depth alarms.
5. **Unblock ordered lanes deliberately** — Kafka: deserialize-safe path +
   DLT so offsets advance; FIFO: document quarantine-vs-halt.
6. **Preserve death metadata** — receive count, x-death, original id,
   first_seen, last error class for operators and replay gates.
7. **Ship a redrive runbook** — fix → sample → poison gate → idempotency →
   ramp 1–5% → watch re-entry; quarantine repeat failures.
8. **Prove with tests** — poison without DLQ stalls; durable budget survives
   restart; permanent skips retry burn; atomic move; safe replay drops
   completed and poison; FIFO policy explicit.

## Failure modes

- **No terminal policy** — poison is reclaimed forever; CPU and lag burn (lab
  poison-loop).
- **Process-local attempt counter** — restart resets budget; poison never
  dies (lab durable-budget).
- **DLQ with primary consumers attached** — graveyard becomes a second
  production lane; failures cascade.
- **Unbounded DLQ** — schema-drift flood OOMs the broker (lab bounded-dlq).
- **SQS DLQ retention ≤ source (standard)** — messages expire in DLQ while
  still “owed” diagnosis time.
- **Kafka deserialize failure without DLT / skip** — partition stuck; lag
  grows on one partition only (lab kafka-pill).
- **FIFO DLQ without order decision** — silent gap in sequence or surprise
  unblock (lab fifo-policy).
- **Non-atomic DLQ move** — double-enqueue or loss (lab atomic-move).
- **Blind redrive** — repeated side effects, poison ping-pong, thundering
  herd (lab safe-replay).
- **Treating all failures as transient** — burns `maxReceiveCount` on
  invalid payloads and delays quarantine (lab classify).
- **Dead-letter cycle** — TTL/DLX misconfig loops until drop or resource
  exhaustion.

## Application rules

- Prefer **design-dead-letter-and-poison-messages** when the bug is *one
  message / partition stuck retrying, DLQ missing or overflowing, blind
  redrive re-firing completed work, or FIFO/Kafka order vs quarantine*.
- Prefer **design-backoff-and-timeouts** when the bug is *how long and how
  often to retry an RPC*, not where exhausted queue messages go.
- Prefer **deliver-and-verify-webhooks** when the bug is *HTTP webhook
  signing, verification, or sender-side delivery retries*.
- Prefer **design-saga-compensation** when the bug is *undoing committed
  multi-service steps*, not quarantining a queue item.
- Prefer **design-backpressure-and-bounded-queues** when the bug is *queue
  depth / admit vs reject under load*, not poison terminal policy.
- Prefer **design-idempotency-keys** / **design-transactional-outbox** when
  the bug is *deduping at-least-once effects*, which redrive still needs
  but does not replace DLQ design.

## References

Classification matrix, budget knobs, broker cheat sheet, replay checklist,
and ownership map: `references/dead-letter-poison-tables.md`.

## Sources

- Amazon SQS — Using dead-letter queues (maxReceiveCount, FIFO order caution, retention) —
  https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html
- RabbitMQ — Dead Letter Exchanges (reasons, x-death, cycles, quorum at-least-once) —
  https://www.rabbitmq.com/docs/dlx
- Confluent — Spring Kafka poison pills / ErrorHandlingDeserializer + DLT —
  https://www.confluent.io/blog/spring-kafka-can-your-kafka-consumers-handle-a-poison-pill/
- Confluent Developer — Kafka Streams dead-letter queue (KIP-1034) —
  https://developer.confluent.io/confluent-tutorials/kafka-streams-dead-letter-queue/kstreams/
- Curie ADR 0039 — Bounded delivery and a dead-letter graveyard (durable count, bounded sink) —
  https://github.com/curie-eng/curie/blob/bec1ca1f/docs/adr/0039-bounded-delivery-and-a-dead-letter-graveyard.md
- Safe DLQ replay checklist (sample, rate ramp, poison re-quarantine) —
  https://joshuasorrell.com/notes/safe-dlq-replay-checklist/
