# Run safe PostgreSQL schema migrations: background

## Notes
In PostgreSQL, waiting for an ACCESS EXCLUSIVE lock blocks all subsequent SELECTs queued behind it—even if the migration itself takes 1 millisecond.

## Result format
Migration SQL + timeouts, PG version check, lock-risk classification, expand-contract phases, rollback steps and staging verification.

## Failure cases
- CREATE INDEX CONCURRENTLY fails leaving an INVALID index: DROP INDEX CONCURRENTLY <idx> and fix duplicate data/timeout before rerunning.
- Migration hits lock_timeout repeatedly during peak hours: inspect pg_stat_activity for long idle-in-transaction queries holding locks, fix/wait for quiet window and retry cleanly.

## Sources (checked 2026-12-22)
- PostgreSQL official ALTER TABLE & CREATE INDEX CONCURRENTLY docs (postgresql.org/docs/current)
- GoCardless / Braintree zero-downtime Postgres migration guides (strong_migrations rules, github.com/ankane/strong_migrations)
- Primary guidance reference: https://www.postgresql.org/docs/current/catalog-pg-index.html
