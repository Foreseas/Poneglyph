---
name: set-up-redis-sorted-set-delayed-job-scheduling
description: "use this when scheduling delayed retries, reminders, or future background jobs in Redis using a Sorted Set (`ZSET`) keyed by Unix execute-at timestamp and atomic Lua/function claiming for safe at-least-once dispatch across concurrent workers. Not for strict financial audit ledgers requiring ACID disk durability or exactly-once guarantees."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "databases, redis, queues, scheduling, backend"
  example-task: "Claim up to 50 due delayed jobs atomically from a Redis ZSET via a Lua script (`ZRANGEBYSCORE` + `ZREM` + `RPUSH`) into an active worker queue."
---
# Set up Redis sorted-set delayed job scheduling

## When to use / not
- Use for lightweight delayed retries, webhook backoff timers, or reminder scheduling when Redis is already in your stack and sub-second precision is enough.
- Not when losing a few seconds of queued jobs during an un-replicated Redis crash is unacceptable (use PostgreSQL transactional queues or durable brokers with AOF `fsync everysec`/replication) or for massive >10M unsharded single-key ZSETs.

## Steps
1. **Store job IDs (not giant payloads) in a ZSET scored by UTC Unix epoch milliseconds:** keep job payloads in a separate Hash (`job:{id}`) and run `ZADD delayed:jobs <run_at_ms> <job_id>` so the ZSET stays tiny and fast (`O(log N)`).
2. **Claim due jobs ATOMICALLY with a Redis Lua script (or Redis Function):** never run separate `ZRANGE` then `ZREM` from app code; inside one Lua script, call `ZRANGE key -inf now_ms BYSCORE LIMIT 0 batch_size`, `ZREM` each returned ID, and `RPUSH`/`XADD` into the ready queue (on Redis Cluster, co-locate all keys touched by the script in the same hash slot using hash tags like `{jobs}:delayed` and `{jobs}:ready`).
3. **Bound every poll batch and sleep cleanly when empty:** cap `LIMIT 0 100` per script execution so Lua never blocks the single-threaded Redis event loop for long, and poll every 100–500 ms (or peek the next head timestamp with `ZRANGE key 0 0 WITHSCORES`).
4. **Handle worker crashes with atomic lease, ack, requeue, and idempotency:** claim from `ready` via `LMOVE` into a `processing` list paired with a lease-expiry ZSET, remove/ack only after work completes, have a sweeper requeue expired leases, make every handler idempotent (atomic claiming prevents double-claim, NOT retries after a crash), and test a crash occurring after side-effect execution before ack.
5. **Configure persistence and TTL hygiene:** enable Redis AOF (`appendonly yes`, `appendfsync everysec`) if delayed jobs must survive restarts, and `DEL` or `EXPIRE` completed job payload hashes so memory never leaks.

## Pitfalls
- Doing `ZRANGEBYSCORE` in Python/Node followed by `ZREM` in a second network round-trip—two concurrent scheduler pods will pop and execute the exact same job twice.
- Executing an unbounded `ZRANGE ... BYSCORE` after an outage when 200,000 jobs are overdue, freezing Redis for seconds.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
