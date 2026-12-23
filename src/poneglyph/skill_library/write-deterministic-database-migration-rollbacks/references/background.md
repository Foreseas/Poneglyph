# Write deterministic database migration rollbacks: background

## Notes
In continuous delivery, 'rollback' of application code must work safely against the newly expanded schema—backward-compatible schema changes make code rollback instant without touching the database.

## Result format
Expand/backfill/contract migration files with lock timeouts, documented reversibility classification, and a passing CI `up -> down -> up` test.

## Failure cases
- Migration aborts on `lock_timeout`—retry during lower traffic or inspect `pg_stat_activity` for idle-in-transaction blockers before re-running.
- MySQL DDL fails midway in a multi-statement file—split into single-statement migrations so migration history stays accurate.
- App v1 crashes when reading a new `NOT NULL` column added for v2—add the column nullable first; on PostgreSQL <=17 add a `CHECK (col IS NOT NULL) NOT VALID`, run `VALIDATE CONSTRAINT`, then `SET NOT NULL` (on PostgreSQL 18+, direct `NOT NULL NOT VALID` + `VALIDATE CONSTRAINT` is supported).

## Sources (checked 2026-12-23)
- PostgreSQL 17 & 18 Documentation — ALTER TABLE Constraints & Lock Levels: https://www.postgresql.org/docs/17/sql-altertable.html and https://www.postgresql.org/docs/18/sql-altertable.html
- PostgreSQL Documentation Explicit Locking and Lock Modes: https://www.postgresql.org/docs/current/explicit-locking.html
- MySQL Reference Manual Statements That Cause an Implicit Commit: https://dev.mysql.com/doc/refman/8.4/en/implicit-commit.html
