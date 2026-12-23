# Use advisory locks or SELECT FOR UPDATE SKIP LOCKED for job queues: background

## Notes
`FOR UPDATE SKIP LOCKED` + short claim-and-commit transactions gives rock-solid transactional job queues right inside PostgreSQL with zero extra infrastructure.

## Result format
An at-least-once PostgreSQL job-claim query with per-lease claim tokens, partial index, visibility-timeout recovery, idempotent side-effect handling, and safe advisory-lock rules.

## Failure cases
- Queue table bloats rapidly under heavy updates: tune per-table autovacuum (`autovacuum_vacuum_scale_factor = 0.01`), use `FILLFACTOR = 80` for HOT updates, and archive/delete completed rows regularly.
- Worker pauses past `locked_until` and resumes after reassignment: fence heartbeats and completion updates with `AND lease_token = $current_token` so stale workers cannot overwrite a newer claim, and deduplicate external side effects.

## Sources (checked 2026-12-23)
- PostgreSQL Official Documentation: Explicit Locking & Advisory Locks (https://www.postgresql.org/docs/current/explicit-locking.html)
- PostgreSQL Official Documentation: SELECT FOR UPDATE SKIP LOCKED (https://www.postgresql.org/docs/current/sql-select.html#SQL-FOR-UPDATE-SHARE)
