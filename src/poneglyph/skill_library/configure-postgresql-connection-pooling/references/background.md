# Configure PostgreSQL connection pooling: background

## Notes
A well-tuned PgBouncer transaction pool lets 10,000 client connections share 40 hot PostgreSQL backends cleanly with lower tail latency than 500 direct connections.

## Result format
PgBouncer/app-pool configuration snippet, connection-budget math, prepared-statement compatibility notes, timeout settings and key monitoring alerts.

## Failure cases
- App uses `LISTEN/NOTIFY` or schema migrations that fail in transaction mode: route migrations and long-lived listener workers to a dedicated small session-mode pool or direct connection.
- Pool wait queue (`cl_waiting`) climbs while DB CPU is low: check `pg_stat_activity` for `idle in transaction` sessions or lock contention holding server connections hostage.

## Sources (checked 2026-12-20)
- PgBouncer Documentation, Configuration & Transaction Pooling Features (pgbouncer.org/config.html)
- PostgreSQL Documentation, Resource Consumption & Runtime Config (`max_connections`, timeouts) (postgresql.org/docs/current)
- Primary guidance reference: https://www.pgbouncer.org/features
