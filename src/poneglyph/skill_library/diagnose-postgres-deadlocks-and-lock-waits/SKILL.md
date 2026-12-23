---
name: diagnose-postgres-deadlocks-and-lock-waits
description: "Use this when PostgreSQL reports 'deadlock detected', queries hang waiting on locks, or a migration blocks all traffic. Covers reading pg_locks with pg_blocking_pids, log_lock_waits, consistent row lock ordering, lock_timeout for DDL, FOR UPDATE SKIP LOCKED for queues, and foreign key lock effects."
metadata:
  version: "1.0.1"
  tags: "postgres-locks, deadlock, lock-wait, pg-locks, lock-timeout, skip-locked, postgresql"
  example-task: "Nightly we get 'deadlock detected' between two order update jobs and occasional 30s stalls on the accounts table. Find the cause and fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Diagnose postgres deadlocks and lock waits

## Decision table

| Situation | Do |
| --- | --- |
| Who blocks whom | pg_blocking_pids(pid) on pg_stat_activity |
| Deadlocks between batch updates | lock rows in a deterministic order (ORDER BY id FOR UPDATE) before updating |
| DDL behind a long query blocks everyone queued after it | SET lock_timeout = '3s' and retry the DDL |
| Work queue workers block each other | SELECT ... FOR UPDATE SKIP LOCKED LIMIT n |

## Commands and code

```sql
SELECT pid, pg_blocking_pids(pid) AS blocked_by, wait_event_type, state, left(query, 80)
FROM pg_stat_activity WHERE cardinality(pg_blocking_pids(pid)) > 0;
ALTER SYSTEM SET log_lock_waits = on;  -- not in a transaction; then SELECT pg_reload_conf(); logs waits > deadlock_timeout
SELECT id FROM orders WHERE id = ANY(:ids) ORDER BY id FOR UPDATE;  -- same transaction as the updates
SET lock_timeout = '3s'; ALTER TABLE accounts ADD COLUMN note text;
```

## Pitfalls

- Inserting a child row takes FOR KEY SHARE on the parent; concurrent parent updates of key columns can deadlock with it.
- UPDATE with a join or IN list locks rows in plan order, which differs between runs.
- The deadlock log shows only the statements at detection time; earlier statements in the transactions took the first locks.
- Retrying on deadlock (SQLSTATE 40P01) is correct, but fix the ordering too.
