---
name: configure-pgbouncer-transaction-pooling-safely
description: "use this when putting PgBouncer in `pool_mode = transaction` in front of PostgreSQL to multiplex thousands of app connections and needing to configure protocol-level prepared statements (`max_prepared_statements` in PgBouncer 1.21+ or driver disable flags), avoid session-state traps (`SET`, `LISTEN`, temp tables), and size pools sanely. Not for basic PostgreSQL setup."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "databases, postgresql, pgbouncer, connection-pooling, backend, performance"
  example-task: "Deploy PgBouncer 1.22 in transaction pooling mode in front of a 400-worker Python/Go service without triggering `prepared statement already exists` errors."
---
# Configure PgBouncer transaction pooling without breaking prepared statements

## When to use / not
- Use when scaling PostgreSQL client connections beyond a few hundred concurrent app workers using PgBouncer transaction pooling.
- Not for workloads heavily dependent on `LISTEN/NOTIFY`, session-level `CREATE TEMP TABLE`, or session-level `pg_advisory_lock` (route those to a dedicated session-mode pool or direct connection).

## Steps
1. **Budget `default_pool_size` per database/user pair across all PgBouncer instances:** size total PostgreSQL backends across every PgBouncer replica and `(database, user)` pool to stay safely below `max_connections` (and aligned with CPU/I/O capacity), while keeping `max_client_conn` high to absorb spikes.
2. **Handle prepared statements explicitly (the #1 trap):** on **PgBouncer 1.21–1.23**, raise `max_prepared_statements` above `0` (e.g., `100`–`200`; **PgBouncer 1.24+** raised the default to `200`). On **older PgBouncer (<1.21)** or when disabling client prepared statements, configure the driver explicitly (e.g., `prepare_threshold=None` in psycopg3, `statement_cache_size=0` in asyncpg, `default_query_exec_mode=exec` in pgx v5, `prepareThreshold=0` in JDBC).
3. **Eliminate session-scoped SQL features from transaction-pooled paths:** audit code for `SET search_path`/`SET TIME ZONE` (use `SET LOCAL` inside a transaction instead), session `pg_advisory_lock` (use `pg_advisory_xact_lock`), `WITH HOLD` cursors, `LISTEN/NOTIFY`, and `CREATE TEMP TABLE` (use `ON COMMIT DROP` inside an explicit transaction or route to a separate session pool).
4. **Configure clean health/timeout hygiene:** note that `server_reset_query = DISCARD ALL` does **not** normally run between transactions in `transaction` pooling mode (only on session return unless `server_reset_query_always` is enabled); tune `server_idle_timeout` and `query_wait_timeout` so stuck clients fail fast, and use `scram-sha-256` authentication with `auth_query`.
5. **Verify live with `SHOW POOLS;` and `SHOW STATS;` on the `pgbouncer` admin DB:** watch `cl_waiting` (waiting clients) and `maxwait` under load — sustained non-zero `maxwait` signals slow queries or an undersized pool.

## Pitfalls
- Leaving `max_prepared_statements = 0` (the default on PgBouncer 1.21–1.23; raised to 200 in 1.24) while using asyncpg/psycopg/Prisma — causes `prepared statement "..." does not exist / already exists` errors under load.
- Setting `default_pool_size = 500` on an 8-core PostgreSQL server — defeats the entire purpose of connection pooling.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
