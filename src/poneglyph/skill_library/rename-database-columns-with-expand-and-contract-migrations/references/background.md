# Rename database columns with expand-and-contract: background

## Notes
Each step is independently deployable and backward-compatible with the adjacent app version, turning a risky cutover into reversible incremental releases.

## Result format
Zero-downtime column rename with clean rollback safety at every deploy stage.

## Failure cases
- Backfill causes replication lag or table bloat: throttle batch size (e.g. 2,000 rows), sleep briefly between batches, and monitor `VACUUM` / replica lag.
- Forgotten consumer still queries old column: inspect `pg_stat_statements` or query logs before executing Step 5.

## Sources (checked 2026-12-23)
- Martin Fowler: Parallel Change / Expand and Contract Pattern (https://martinfowler.com/bliki/ParallelChange.html)
- PostgreSQL Documentation: `ALTER TABLE` (https://www.postgresql.org/docs/current/sql-altertable.html)
