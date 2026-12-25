---
name: prevent-database-race-conditions
description: "Choose and apply the narrowest database mechanism that closes a concurrent-write anomaly (last item sold twice, double redemption, negative balance, overlapping bookings, lost edits): know what each isolation level and engine really prevents, then use a conditional single-statement write, unique or exclusion constraint, FOR UPDATE in fixed order, version check, advisory lock, or SERIALIZABLE with whole-transaction retry, and prove it with a deterministic reproduction (barrier after both reads, before the writes) plus a stress test with exact assertions (one success, stock 0, one order) that cannot pass when every purchase fails."
metadata:
  version: "1.0.4"
  tags: "database-race, db-race, concurrent-checkout, inventory, race-condition, race-conditions, overselling, double-redemption, lost-updates, concurrent-requests, check-then-act, read-modify-write, toctou, transaction-isolation, isolation-level, isolation-levels, read-committed, repeatable-read, snapshot-isolation, serializable, ssi, serialization-failure, sqlstate-40001, 40001, retry-transaction, select-for-update, for-update, row-lock, pessimistic-locking, optimistic-locking, version-column, conditional-update, atomic-update, unique-constraint, exclusion-constraint, advisory-lock, predicate-lock, gap-lock, hermitage, acidrain, write-skew, phantom-read, barrier-test, postgresql-isolation, mysql-isolation"
  requires: "code-reading, database-access, test-execution"
  example-task: "Postgres at default isolation lets a one-time coupon redeem twice and a wallet go negative under parallel load. Pick the right isolation or constraint per path, implement it, and add a barrier test that fires 20 parallel requests."
  resources: "references/race-tables.md, references/race-diagnosis.md, references/background.md"
  status: "verified"
  verified-by: "compared isolation levels, locking, retries, constraints and attack timing against the PostgreSQL, MySQL, MariaDB, Oracle, CockroachDB and SQLite docs, the Hermitage results row by row, the MariaDB 11.8 release notes, MDEV-39263 and MDEV-35124, Berenson et al. 1995, the ACIDRain paper and James Kettle's 2023 race-condition research"
  sources-checked: "2026-12-25"
  basis: "earlier local measurements in race-tables.md; test design reasoned from the documented READ COMMITTED lock-wait behaviour in the PostgreSQL manual, harness sketches not run in this pass; blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "the local PostgreSQL 17.11 measurements were not repeated; harness sketches not executed against a database; in-process memory-model races; the MariaDB isolation testing blog (page gone) and the two skills cited as counterexamples were not opened"
---
# Prevent database race conditions

Use when code reads shared database state, decides, then writes: redeeming a coupon, spending a balance, reserving stock or seats ("two customers bought the last item, stock is -1"), enforcing "at most N", assigning unique handles, editing a document two people open, moving an object through states; when impossible data appears in production; when a report names race conditions, limit overrun or TOCTOU; or when choosing an isolation level. Inputs: the invariant, the statements of each code path in order, where the transaction starts and ends, database, version and isolation level, ORM save behaviour. Output: per-path verdict (anomaly, mechanism), code and schema change, error handling and retry, tests.

## Decision rules

- Check and write are one decision. A check in application code followed by an atomic write (`balance = balance - 100`) is still a race. If check and write sit in different transactions or requests, no isolation level helps: fix the scope first.
- Isolation levels: READ COMMITTED allows lost update, write skew and phantoms; PostgreSQL REPEATABLE READ aborts lost updates (40001) and has no phantom reads in the SQL sense, but still allows write skew, including over a predicate such as overlapping bookings; MySQL REPEATABLE READ and Oracle "serializable" do not prevent lost update or write skew respectively; SERIALIZABLE prevents all by aborting conflicting transactions (40001); the application must retry the whole transaction so the work still completes. State the engine and version.
- Pick the narrowest mechanism the database enforces for every path: a single conditional statement (`UPDATE items SET stock = stock - 1 WHERE id = :id AND stock > 0`, zero affected rows means refused); a unique, partial unique or exclusion constraint; `CHECK (stock >= 0)` as backstop; `SELECT ... FOR UPDATE` on every row decided on, in a fixed global order, same transaction as the write; a version column in the `WHERE` for long edits; a parent row or advisory lock for absence rules; SERIALIZABLE when invariants span many rows.
- Row locks only lock rows that exist: in PostgreSQL `FOR UPDATE` on an empty result does nothing, so use a constraint, a materialized row, or an advisory lock (InnoDB gap and next-key locks can block inserts into a searched range at REPEATABLE READ, so state engine, level and index).
- Handle the new errors: 40001 and 40P01 retry the whole transaction with jitter and a cap (never the last statement after 25P02); 23505 and 23P01 map to a domain result (after checking the constraint; under REPEATABLE READ/SERIALIZABLE they can be transient, so retry once); lock timeouts to a retryable 409/503.
- Caches, sessions and in-process mutexes do not guard rows across app servers. Idempotency keys dedupe one operation, not different buyers competing for the last item.

## Tests that must exist (real engine, not SQLite or mocks)

- Deterministic reproduction, written first: two connections, stock = 1, a barrier placed AFTER both workers have read and decided and BEFORE either writes. A barrier at the start or a sleep between check and write only makes the overlap likely. On the old code it fails every run (two orders, stock -1).
- Stress test on the fix: N (20) workers released together by a barrier, fresh state per trial, 10 to 20 trials. Barrier after the read is impossible when the read locks (the second worker blocks), so use a barrier timeout there.
- Exact assertions on stored state: exactly one success (success count equals available stock), the other N-1 get the defined refusal, stock equals 0, exactly one order row, and any unexpected exception is a failure. `stock >= 0` or `orders <= stock` also pass when every purchase fails; they are not allowed.
- Prove the test can fail: it must also fail against a deliberately broken fix (unconditional decrement) and against the original code.
- For HTTP endpoints use separate sessions, since some frameworks serialize per session. Keep the constraint in a migration and the tests in CI.

Done when every invariant is written down with all paths that can break it, each path has a named anomaly and a database-enforced mechanism, error codes map to defined outcomes, and the reproduction fails on the old code while the stress test passes on the new.

## Boundaries

Anomaly matrix, engine behaviour, measurements, SQL recipes and harness code: [background](references/background.md), [race tables](references/race-tables.md); diagnosis steps and a worked inventory schedule: [race diagnosis](references/race-diagnosis.md). Retries of the same request are design-idempotency-keys; cross-service locks and fencing are design-distributed-locks; adding constraints to live tables is migrate-live-schemas.
