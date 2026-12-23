# Configure PgBouncer transaction pooling without breaking prepared statements: background

## Notes
PgBouncer 1.21+ added protocol-level prepared-statement support in transaction mode (requiring explicit `max_prepared_statements > 0` on 1.21–1.23, and defaulting to `200` starting in PgBouncer 1.24).

## Result format
A verified `pgbouncer.ini` transaction-pooling configuration with prepared-statement compatibility and pool monitoring.

## Failure cases
- Errors `ERROR: prepared statement "s1" already exists`: verify PgBouncer version >= 1.21 with `max_prepared_statements > 0`, or disable driver statement caching on older PgBouncer.
- Migration tools (Flyway/Alembic/Prisma Migrate) hang on advisory locks through PgBouncer: point schema migrations at a direct PostgreSQL URL (or session-mode pool), never transaction-mode pooling.

## Sources (checked 2026-12-23)
- PgBouncer Changelog & Configuration Reference (https://www.pgbouncer.org/changelog ; https://www.pgbouncer.org/config.html)
- PgBouncer Configuration Reference: `max_prepared_statements` (https://www.pgbouncer.org/config.html)
