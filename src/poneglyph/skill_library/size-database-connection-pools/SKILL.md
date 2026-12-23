---
name: size-database-connection-pools
description: "Use this when choosing database connection pool sizes, adding PgBouncer or a cloud proxy, scaling app instances or serverless functions against PostgreSQL or MySQL, or debugging too many connections errors, pool acquire timeouts and latency spikes under load. Covers instance-count multiplication, why bigger pools are slower, nested-acquire deadlocks, holding connections across remote calls, max lifetime vs network idle timeouts, and what breaks in PgBouncer transaction mode (SET, advisory locks, LISTEN, temp tables, prepared statements)."
metadata:
  version: "0.1.0"
  tags: "connection-pool, pool-size, hikaricp, pgbouncer, transaction-pooling, rds-proxy, max-connections, too-many-connections, pool-exhaustion, acquire-timeout, serverless, autoscaling, prepared-statements, idle-timeout, postgres, mysql"
  requires: "code-reading"
  example-task: "After moving to Kubernetes with 3-30 pods at pool size 50 each, Postgres hits too many connections and latency spikes; someone wants max_connections 2000 and PgBouncer transaction mode."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  sources: "PostgreSQL docs (max_connections, reserved_connections, idle_in_transaction_session_timeout), PgBouncer docs and 1.21 changelog (max_prepared_statements), HikariCP wiki About Pool Sizing"
  not-checked: "MySQL thread-pool plugin behaviour; vendor proxy limits beyond RDS Proxy basics"
---

# Size database connection pools

Inputs: max instances (autoscaling max, not today's count), processes and pools
per instance, the database's max_connections and cores, other clients (cron,
migrations, BI), and per-request query pattern. Output: pool sizes, a proxy
decision, timeouts, and the metrics that prove it.

## Budget first

`total = max_instances x processes_per_instance x pools_per_process x max_pool_size`

It must stay below `max_connections - reserved - admin/migration headroom`
(PostgreSQL reserves `superuser_reserved_connections`, default 3, and since 16
`reserved_connections`). Use the autoscaler maximum plus the
configured `maxSurge` (rounded up) and terminating pods that still hold
connections, because old and new pods overlap during deploys. Behind a
pooler keep two budgets: client connections to the pooler, and server
connections summed over every database/user pool (plus reserve pools, pooler
replicas and direct connections).

## Decision table

| Situation | Choice |
| --- | --- |
| Few long-lived instances, total fits | App-side pool only, small (start near 2 x DB cores total, then measure) |
| Autoscaling or many processes exceed the budget | Shrink pools, then add PgBouncer or a cloud proxy |
| Serverless functions | Pool size 1 per function instance plus a proxy (PgBouncer, RDS Proxy); never a large pool per invocation |
| Session features needed (SET, LISTEN, advisory locks, temp tables) | Session pooling, or a separate direct pool for that code |

## Rules

- Raising `max_connections` is not capacity: each PostgreSQL backend costs memory and adds lock and snapshot contention. More active connections than cores usually lowers throughput.
- Pool wait time is the signal. Measure acquire wait, active count and usage time per pool; a full pool with short usage is healthy, long usage means slow queries or held connections.
- Never hold a connection (or an open transaction) across an HTTP call, a queue wait or user think time; fetch, release, call, then reacquire.
- Nested acquire deadlock: code that holds one connection and asks the same pool for another can stall the whole pool. Fix the code; if not possible, size at least threads x (connections per task - 1) + 1.
- Acquire timeout short (1-5 s) and surfaced as a clear 503, not a hung request.
- Keep three timers apart: absolute max lifetime, idle retirement and keepalive, each a little shorter than the matching cutoff in between (database, proxy, NAT, load balancer); a pool can only retire an in-use connection after it is returned; enable TCP keepalive where firewalls drop idle flows.
- Set `idle_in_transaction_session_timeout` and a statement timeout so leaked transactions are killed.

## PgBouncer transaction mode breaks

| Feature | Why | Instead |
| --- | --- | --- |
| `SET` / `search_path` | next transaction may get another server connection, and untracked settings can leak to another client (no reset query between transactions by default) | `SET LOCAL` or `set_config(..., true)` inside the transaction; test with alternating tenants |
| Session advisory locks, `LISTEN`, `ON COMMIT PRESERVE/DELETE ROWS` temp tables, cursors WITH HOLD | tied to a server session | transaction-level locks, `ON COMMIT DROP` temp tables, a direct connection |
| SQL `PREPARE` | session state | protocol-level prepared statements with a nonzero `max_prepared_statements` (check your PgBouncer version); disabling driver statement caching does not help SQL-level `PREPARE` |

## Verify

- Load test at the autoscaler maximum with a rolling deploy in progress; count server connections (`SELECT count(*) FROM pg_stat_activity WHERE backend_type = 'client backend'`) against the budget and account for other consumers separately.
- Kill the database briefly: pools must recover without restarting the app.
- Alert on acquire wait p99 and on idle-in-transaction sessions.

## Pitfalls

- Sizing from the current pod count; each worker process (gunicorn, Puma, PHP-FPM) having its own pool.
- Background jobs and migrations sharing the request pool and starving it.
- Retrying on acquire timeout in a tight loop, which multiplies the overload.
