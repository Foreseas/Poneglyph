# Dead-letter and poison-message tables

Companion to `design-dead-letter-and-poison-messages`. Numbers and behaviors
follow Amazon SQS DLQ docs, RabbitMQ DLX docs, Confluent/Spring Kafka poison-pill
guidance, and bounded-delivery ADRs. "Lab n" maps to checks in
`labs/dlq-lab/lab_dead_letter_poison.py` (45/45).

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Permanent vs transient classification; durable attempt/age budget; DLQ/quarantine sink; Kafka poison-pill offset advance; FIFO quarantine vs halt; atomic relocate; safe redrive | **this skill** |
| RPC/HTTP retry spacing, jitter, deadlines | `design-backoff-and-timeouts` |
| Webhook sign/verify and sender delivery retries | `deliver-and-verify-webhooks` |
| Multi-service semantic undo | `design-saga-compensation` |
| Queue depth, reject-on-full, CoDel | `design-backpressure-and-bounded-queues` |
| Consumer stop-claim on SIGTERM | `design-graceful-shutdown-and-health-checks` |
| Effect dedup / idempotency keys | `design-idempotency-keys` |
| Outbox relay at-least-once | `design-transactional-outbox` |

## Failure classification

| Class | Examples | First action | Terminal |
| --- | --- | --- | --- |
| Permanent | schema invalid, validation, deleted tenant, invariant | Dead-letter / quarantine (fast) | DLQ |
| Transient | timeout, 429, 503, brief dependency down | Retry with backoff + durable count | DLQ after budget |
| Poison-by-shape | always throws on this payload; deserialize fail | Skip/DLT so lane advances; quarantine | Quarantine (no auto-replay) |
| Overload | queue full, bulkhead reject | Backpressure / shed; do not burn poison budget as if payload-bad | Depends |

## Durable budget knobs

| Knob | Role | Anti-pattern |
| --- | --- | --- |
| Broker receive/delivery count | Survives worker restart | Memory `attempts++` only |
| `maxReceiveCount` / `delivery-limit` | Cap before DLQ move | `maxReceiveCount=1` on flaky deps |
| Message age / `first_seen_at` | Caps slow repeated failure | Age reset on every republish hop |
| Immutable original message id | Ties hops to one budget | New id per retry hop |

Invariant: restarted worker must see **accumulated** attempts (lab durable-budget).

## Broker cheat sheet

| Broker | Terminal mechanism | Order note | Retention / bound |
| --- | --- | --- | --- |
| SQS | Redrive policy `maxReceiveCount` → DLQ | FIFO: DLQ unblocks group but breaks exact sequence | DLQ retention **>** source (standard keeps original enqueue time) |
| RabbitMQ | DLX on reject / TTL / maxlen / quorum delivery-limit | Cycle detection drops looped msgs | Prefer policies over hardcoded x-args; quorum at-least-once DL |
| Kafka | App/handler DLT; deserialize via ErrorHandlingDeserializer + recoverer | Poison without skip **stalls partition** | Compact/retain DLT by policy; header original topic/partition/offset |
| Redis Streams | PEL delivery count → dead-letter stream | Claim/reclaim must read durable count | `MAXLEN` on graveyard |

## Safe redrive checklist

| Step | Gate |
| --- | --- |
| 1. Fix root cause | Consumer/schema/dep healthy; DLQ growth stopped or understood |
| 2. Sample | 20–50 msgs; class mix (transient / permanent / poison / drift) |
| 3. Poison gate | Schema fail or death-count > threshold → quarantine, never replay |
| 4. Idempotency gate | Completed business key → drop |
| 5. Rate-limited publish | Start ~1–5% throughput; ramp with holds |
| 6. Observe | Error class rates, dep saturation, **DLQ re-entry**; stop on re-poison |
| 7. Audit | `replay_run_id` on every republish |

## Counterexamples (lab-backed)

| Bad design | What happens | Lab |
| --- | --- | --- |
| Retry forever, no DLQ | Poison owns the worker/partition | poison-loop |
| `attempts` in RAM | Restart rearms budget | durable-budget |
| Unbounded DLQ | Drift flood fills broker memory/disk | bounded-dlq |
| Deserialize throw, no DLT | Kafka partition lag stuck | kafka-pill |
| Blind `publish all from DLQ` | Duplicates + poison ping-pong + thundering herd | safe-replay |
| Ack then DLQ publish | Crash loses message | atomic-move |
