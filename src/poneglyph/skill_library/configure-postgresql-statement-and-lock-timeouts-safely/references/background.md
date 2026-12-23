# Configure PostgreSQL statement and lock timeouts safely: background

## Notes
In PostgreSQL, a waiting `ACCESS EXCLUSIVE` lock blocks all new `ACCESS SHARE` (`SELECT`) requests queued after it, turning one slow report into a full site outage if `lock_timeout` is unset.

## Result format
Bounded query execution, self-aborting contended DDL, and no cascading lock-queue outages.

## Failure cases
- Migration fails with `canceling statement due to lock timeout`: inspect `pg_locks` / `pg_stat_activity` for the blocking PID and retry during lower traffic.
- Pooler resets session settings: use role-level `ALTER ROLE ... SET` or transaction-scoped `SET LOCAL` under PgBouncer transaction pooling.

## Sources (checked 2026-12-23)
- PostgreSQL Documentation: Client Connection Defaults (https://www.postgresql.org/docs/current/runtime-config-client.html)
- PostgreSQL Documentation: `SET` & `CREATE INDEX CONCURRENTLY` (https://www.postgresql.org/docs/current/sql-set.html ; https://www.postgresql.org/docs/current/sql-createindex.html)
