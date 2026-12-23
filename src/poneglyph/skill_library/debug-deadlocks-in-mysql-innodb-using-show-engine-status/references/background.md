# Debug deadlocks in MySQL InnoDB using SHOW ENGINE STATUS: background

## Notes
InnoDB uses a heuristic (typically rolling back the smaller transaction with fewer inserted/updated/deleted rows) to break a deadlock cycle immediately.

## Result format
Annotated deadlock graph (Tx1 vs Tx2 held/waiting locks & index), root cause classification (lock-order inversion vs gap/next-key vs missing index), schema/query fix, and app-level full-tx retry verification.

## Failure cases
- Error is 1205 (`Lock wait timeout exceeded`), NOT 1213—query `performance_schema.data_lock_waits` and `information_schema.innodb_trx` to find the long-running idle-in-transaction blocker.
- Deadlock involves `AUTO-INC` or foreign-key parent `S` locks—inspect `innodb_autoinc_lock_mode` (default 2 interleaved in MySQL 8) and ensure parent rows aren't concurrently updated while child rows insert.
- Deadlock still occurs rarely after ordering fixes—confirm application retries the full transaction cleanly up to 3 times with jitter.

## Sources (checked 2026-12-23)
- MySQL 8.4 Reference Manual InnoDB Deadlock Example and Analysis: https://dev.mysql.com/doc/refman/8.4/en/innodb-deadlock-example.html
- MySQL 8.4 Reference Manual How to Minimize and Handle Deadlocks: https://dev.mysql.com/doc/refman/8.4/en/innodb-deadlocks-handling.html
- MySQL 8.4 Reference Manual InnoDB Locking (Record, Gap, and Next-Key Locks): https://dev.mysql.com/doc/refman/8.4/en/innodb-locking.html
