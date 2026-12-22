---
name: test-database-concurrency-and-deadlocks
description: "use this when testing and hardening relational database code against lost updates, race conditions, double-spends and deadlocks under concurrent traffic: reproducing anomalies deterministically with parallel transactions and synchronization barriers, choosing READ COMMITTED vs SERIALIZABLE or SELECT FOR UPDATE / SKIP LOCKED, enforcing consistent lock ordering and handling serialization retries cleanly. Not for query index tuning."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "databases, concurrency, deadlocks, sql, testing, transactions"
  example-task: "Write a deterministic parallel-transaction test proving a wallet transfer endpoint prevents negative balances and deadlocks when two transfers run concurrently."
---
# Test database concurrency and deadlocks

## When to use / not
- Use for reproducing and preventing SQL concurrency bugs, double-spends and deadlocks in transactional services.
- Not for optimizing single-query execution plans and indexes (see tune-sql-indexes-and-query-plans) or seed fixtures (see write-safe-database-seeds-and-fixtures).

## Steps
1. **Identify the exact concurrency hazard**: map which invariants can break under overlapping transactions — lost update (read-modify-write), double-spend/over-booking (check-then-insert), phantom rows or AB/BA circular deadlocks.
2. **Reproduce deterministically using two real DB connections + a bounded barrier**: open two independent database sessions in an integration test, synchronize them with a threading `Barrier(2, timeout=5)` (always bound barrier waits so a failing worker never hangs CI!) right between `SELECT` and `UPDATE`, and assert exact affected row counts plus final conserved balances.
3. **Pick the simplest correct concurrency control (and validate positive amounts)**: validate `amount > 0` before debiting, then use atomic conditional SQL (PostgreSQL example: `UPDATE accounts SET balance = balance - $1 WHERE id = $2 AND $1 > 0 AND balance >= $1 RETURNING balance`), unique constraints, optimistic locking (`WHERE version = $expected`), `SELECT ... FOR UPDATE`, or `SELECT ... FOR UPDATE SKIP LOCKED` for job queues.
4. **Prevent AB/BA deadlocks by sorting lock order**: whenever a transaction locks multiple rows (e.g. transferring between `account_a` and `account_b`), always lock them in deterministic ascending primary-key order (`MIN(a,b)` then `MAX(a,b)`).
5. **Handle serialization failures and deadlocks with bounded retries**: under `SERIALIZABLE` / `REPEATABLE READ` (or unavoidable lock cycles), catch PostgreSQL SQLSTATE `40001` (serialization failure) and `40P01` (deadlock detected; MySQL/other RDBMS use their own deadlock/lock-wait codes) and retry the entire transaction cleanly with short jittered backoff — never swallow them.
6. **Keep transactions short and free of network calls**: never hold a row lock open while calling an external HTTP API or waiting on user input.
7. **Verify lock behavior in RDBMS diagnostics**: on PostgreSQL inspect `pg_locks` and `deadlock_timeout` logs (`log_lock_waits = on`; on MySQL use `performance_schema.data_locks` / `SHOW ENGINE INNODB STATUS`) and confirm concurrent integration tests pass cleanly under CI.

## Pitfalls
- Testing concurrency with SQLite in-memory mocks instead of the real target RDBMS (lock semantics differ completely).
- Assuming `READ COMMITTED` prevents read-modify-write lost updates without `FOR UPDATE` or atomic `UPDATE ... WHERE`.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
