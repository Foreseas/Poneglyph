---
name: configure-postgresql-statement-and-lock-timeouts-safely
description: "use this when setting PostgreSQL statement_timeout, lock_timeout, and idle_in_transaction_session_timeout on application roles and DDL migrations so runaway queries or blocked ALTER TABLE statements cannot cascade into production outages. Not for MySQL or SQLite."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, postgresql, databases, migrations, reliability, timeouts"
  example-task: "A schema migration queued behind a long reporting query blocked every subsequent SELECT on the orders table for 15 minutes."
---
# Configure PostgreSQL statement and lock timeouts safely

## When to use / not
- Use on production PostgreSQL roles, connection pools, and migration scripts to bound query runtime and prevent lock-queue pileups.
- Not for MySQL (`innodb_lock_wait_timeout`) or SQLite (`busy_timeout`), which use different locking models.

## Steps
1. Set a sane **per-role** `statement_timeout` (e.g. `10s`–`30s` for OLTP web roles, higher for dedicated analytics roles) via `ALTER ROLE app_user SET statement_timeout = '15s';` rather than a single global value.
2. Set `idle_in_transaction_session_timeout` (e.g. `30s`–`60s`) to terminate abandoned transactions that hold locks and block `VACUUM`.
3. In every **transactional DDL migration** (`ALTER TABLE`, etc.), wrap `SET LOCAL lock_timeout = '2s';` and the DDL inside **one explicit `BEGIN ... COMMIT` transaction** so lock waits abort cleanly instead of queueing traffic. For non-transactional `CREATE INDEX CONCURRENTLY`, use a **dedicated session** with session-level `SET lock_timeout` / `SET statement_timeout` followed by `RESET`.
4. Wrap lock-sensitive transactional migrations in a retry loop with backoff (e.g., 3–5 attempts); if a `CREATE INDEX CONCURRENTLY` fails or times out, inspect `pg_index.indisvalid` and `DROP INDEX CONCURRENTLY` any **invalid index** before retrying.
5. Verify effective settings per role with `SHOW statement_timeout; SHOW lock_timeout;` and monitor `pg_stat_activity` for `wait_event_type = 'Lock'`.

## Pitfalls
- Setting `statement_timeout` globally in `postgresql.conf` without overriding it for `pg_dump` or backup roles, causing nightly backups to fail mid-stream.
- Running `ALTER TABLE` with a long `statement_timeout` and `lock_timeout = 0`: the lock request queues and blocks every normal `SELECT` behind it.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
