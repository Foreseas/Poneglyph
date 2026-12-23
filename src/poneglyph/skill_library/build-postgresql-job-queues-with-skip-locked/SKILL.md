---
name: build-postgresql-job-queues-with-skip-locked
description: "use this when building a PostgreSQL-backed background job queue or singleton cron leader without adding Redis/RabbitMQ and needing concurrent workers to claim rows cleanly via `FOR UPDATE SKIP LOCKED` or coordinate singleton runs via `pg_try_advisory_lock` without deadlocks or double-processing. Not for ultra-high-throughput (>50k msg/s) streaming."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "databases, postgresql, queues, concurrency, locking, backend"
  example-task: "Write a concurrent PostgreSQL job-claimer query using `SELECT ... FOR UPDATE SKIP LOCKED` with visibility timeouts so 10 workers never process the same job twice."
---
# Use advisory locks or SELECT FOR UPDATE SKIP LOCKED for job queues

## When to use / not
- Use for moderate-throughput relational job queues (tens to a few thousand jobs/sec) or singleton scheduled tasks when you already run PostgreSQL.
- Not for massive event streaming (use Kafka/NATS) or holding a DB transaction open while calling a 60-second external HTTP API.

## Steps
1. **Claim jobs atomically with a lease token inside a SHORT transaction (at-least-once delivery):** select the next eligible row (`WHERE status = 'pending' AND run_at <= now() ORDER BY run_at LIMIT 1 FOR UPDATE SKIP LOCKED`), `UPDATE` it to `status = 'running', lease_token = gen_random_uuid(), locked_until = now() + interval '5 minutes', attempts = attempts + 1`, and **`COMMIT` immediately** — never hold the row lock during business logic.
2. **Add a partial index matching the queue predicate:** create `CREATE INDEX idx_jobs_pending ON jobs (run_at) WHERE status = 'pending';` so polling stays O(log N) even when millions of completed jobs sit in the table.
3. **Require the claim token for heartbeats and completion, and deduplicate side effects:** reclaim expired rows (`status = 'running' AND locked_until < now()`) by issuing a **new `lease_token`** (up to `max_attempts`, then `status = 'dead'`); require `WHERE id = $1 AND lease_token = $2` on heartbeats and completion updates, deduplicate external side effects, and test a stalled worker resuming after lease reassignment.
4. **Use `pg_try_advisory_lock(key)` for singleton cron/leader jobs:** for tasks that must run on only ONE replica at a time, acquire a non-blocking session advisory lock (or `pg_try_advisory_xact_lock` inside a transaction), run the task if true, and release cleanly in `finally` (note: do NOT use session-level advisory locks through PgBouncer in **transaction** pooling mode — use transaction-scoped locks or a direct session connection).
5. **Avoid busy-spin polling:** sleep with jittered backoff (e.g. 200 ms -> 2 s) when no rows are returned, or wake workers gently via `LISTEN/NOTIFY` as a hint only.

## Pitfalls
- Holding a `SELECT ... FOR UPDATE SKIP LOCKED` transaction open for 30 seconds while processing a job — blocks autovacuum, exhausts connection pools, and causes table bloat.
- Using session-level `pg_advisory_lock` behind PgBouncer transaction pooling — locks leak onto random pooled backends.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
