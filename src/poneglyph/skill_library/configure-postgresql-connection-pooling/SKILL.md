---
name: configure-postgresql-connection-pooling
description: "use this when sizing application and proxy connection pools (PgBouncer, Odyssey, RDS Proxy, HikariCP/SQLAlchemy) for PostgreSQL to prevent connection exhaustion, context-switching thrash and idle-in-transaction locks: choosing transaction vs session pooling, sizing server connections relative to CPU cores, handling prepared statements and setting strict pool/statement timeouts. Not for HTTP client pooling."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "databases, postgresql, connection-pooling, pgbouncer, performance, backend"
  example-task: "Configure PgBouncer in transaction pooling mode in front of a 4-vCPU PostgreSQL 16 primary serving 20 serverless/container app replicas."
---
# Configure PostgreSQL connection pooling

## When to use / not
- Use for designing and tuning PostgreSQL connection pooling across app replicas, workers and proxy layers.
- Not for tuning HTTP outbound client connection reuse (see configure-http-client-connection-reuse) or SQL query indexing (see tune-sql-indexes-and-query-plans).

## Steps
1. **Keep active PostgreSQL backend connections small**: each PostgreSQL backend is an OS process consuming RAM and snapshot-lock overhead; optimal active server connections are usually small (`~2× to 4× CPU cores` for OLTP, often 20–100 total, NOT 1,000+), even when serving thousands of app clients.
2. **Choose the right pooling mode**: use **Transaction pooling** (`pool_mode = transaction`) for high-fan-out stateless web/serverless apps (server connection returned after every `COMMIT`/`ROLLBACK`); use **Session pooling** (or direct connections) for session-bound features (`LISTEN`, advisory session locks, `SET` session variables, temp tables—whereas one-shot `NOTIFY` can run in transaction mode).
3. **Handle prepared statements explicitly in transaction mode**: PgBouncer ≥1.21 supports protocol-level prepared statements (`max_prepared_statements > 0`), or disable client-side server-prepared statements (e.g. `prepare_threshold=None` in psycopg3 / `preferQueryMode=simple` or driver settings) to avoid `prepared statement already exists` errors.
4. **Separate pool budgets by workload**: give latency-sensitive web APIs, slow background workers and admin/migration jobs separate PgBouncer pools (or direct bypass for migrations) so a batch storm never starves user requests.
5. **Set defensive timeouts on BOTH Postgres and pooler**: configure `idle_in_transaction_session_timeout` (e.g. `15s–60s`), `statement_timeout` (e.g. `10s–30s` for web), `lock_timeout` (`2s–5s`) and pooler `query_wait_timeout` so wedged transactions fail fast instead of piling up.
6. **Budget total `max_connections` across every pooler instance, database and user**: `(sum of max backend connections across all pooler instances × databases × users) + superuser_reserved_connections + reserved_connections + replication/monitoring <= max_connections` with ≥20 % headroom.
7. **Monitor pool saturation metrics**: track `cl_waiting`, `maxwait` (`SHOW POOLS` in PgBouncer), active vs idle-in-transaction counts (`pg_stat_activity`) and alert before wait queues spike.

## Pitfalls
- Setting every one of 30 microservices to `pool_size = 50` directly against Postgres (1,500 connections!), crashing the DB during traffic spikes.
- Using session-level `SET search_path` or `LISTEN` behind a transaction-mode pooler, leaking state across tenants or breaking notifications.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
