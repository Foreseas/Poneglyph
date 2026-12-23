---
name: debug-deadlocks-in-mysql-innodb-using-show-engine-status
description: "use this when diagnosing recurring MySQL Error 1213 (ER_LOCK_DEADLOCK) failures by inspecting InnoDB lock graphs, gap/next-key locks, and transaction ordering. Not for diagnosing long non-deadlock lock-wait timeouts (Error 1205) alone."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "databases, mysql, innodb, deadlocks, troubleshooting"
  example-task: "Parse `LATEST DETECTED DEADLOCK` in `SHOW ENGINE INNODB STATUS` to fix a gap-lock deadlock on concurrent upserts."
---
# Debug deadlocks in MySQL InnoDB using SHOW ENGINE STATUS

## When to use / not
- Application logs show MySQL Error 1213 (`Deadlock found when trying to get lock; try restarting transaction`) and you need the root cause.
- Queries are simply slow from missing indexes without mutual lock cycles (use `EXPLAIN ANALYZE` and slow query log first).

## Steps
1. Capture the most recent deadlock graph via `SHOW ENGINE INNODB STATUS\G` under `LATEST DETECTED DEADLOCK`; for recurring deadlocks, temporarily enable `innodb_print_all_deadlocks = ON` so every cycle is recorded in the MySQL error log (disable afterward and protect error-log access because logged SQL statements may contain sensitive values).
2. Read Transaction (1) and Transaction (2) carefully: identify the exact SQL statements, the index name involved, and the lock mode (`X` exclusive, `S` shared, `rec but not gap`, `gap`, `insert intention`).
3. Check the two most common root causes: (a) two code paths updating the same rows in OPPOSITE order (fix by sorting target primary keys deterministically before updating), or (b) `REPEATABLE READ` gap/next-key locks colliding on secondary indexes or `INSERT ... ON DUPLICATE KEY UPDATE`.
4. Ensure WHERE clauses use selective/unique indexes (note: a covering index alone does not guarantee single-row locking under REPEATABLE READ gap/next-key locks) to minimize locked ranges, and keep transactions short (never hold locks across external HTTP calls).
5. In application code, ALWAYS implement bounded retry-with-backoff on SQLSTATE `40001` / Error `1213` (deadlocks are normal in high-concurrency OLTP), and evaluate switching to `READ COMMITTED` only after verifying your app does not rely on repeatable-read snapshots or statement-based replication.

## Pitfalls
- Assuming `SHOW ENGINE INNODB STATUS` shows ALL deadlocks—it always displays ONLY the single most recent deadlock (even when `innodb_print_all_deadlocks = ON`, which writes full history to the MySQL error log instead).
- Ignoring missing indexes on foreign-key child columns or UPDATE filters, which forces full table/index scans that lock thousands of unrelated rows.
- Retrying only the failed statement instead of restarting the ENTIRE rolled-back transaction.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
