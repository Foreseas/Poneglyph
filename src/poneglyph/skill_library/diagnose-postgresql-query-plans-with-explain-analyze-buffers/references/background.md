# Diagnose PostgreSQL query plans with EXPLAIN ANALYZE BUFFERS: background

## Notes
Counting total `shared hit + read` buffers is far more stable across noisy machines than wall-clock milliseconds alone.

## Result format
An annotated `EXPLAIN (ANALYZE, BUFFERS)` diagnosis pinpointing the dominant node, root cause, and verified index or query fix.

## Failure cases
- Index exists on `(created_at, status)` but `WHERE status = 'open' ORDER BY created_at DESC` still scans: column order is inverted — put equality column `status` BEFORE range/sort column `created_at`.
- Index-Only Scan shows huge `Heap Fetches`: run `VACUUM` on the table so the visibility map updates.

## Sources (checked 2026-12-23)
- PostgreSQL Official Documentation: Using EXPLAIN (https://www.postgresql.org/docs/current/using-explain.html)
- PostgreSQL Wiki: Slow Query Questions & EXPLAIN Checklist (https://wiki.postgresql.org/wiki/Slow_Query_Questions)
