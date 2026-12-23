---
name: write-deterministic-database-migration-rollbacks
description: "use this when structuring forward-and-backward SQL schema migrations using expand-and-contract patterns so failed deployments roll back cleanly without dropping production data or blocking live traffic. Not for full point-in-time database disaster recovery."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "databases, migrations, sql, expand-contract, rollback"
  example-task: "Split a column rename and type change into safe expand, backfill, switch, and contract migrations with reversible steps."
---
# Write deterministic database migration rollbacks

## When to use / not
- Shipping schema changes in production relational databases (PostgreSQL, MySQL, SQLite) under zero-downtime or fast-rollback requirements.
- Recovering from accidental `DROP TABLE` or storage corruption (use PITR backup restoration instead).

## Steps
1. Separate destructive changes from releases using the Expand-and-Contract pattern: Release 1 ADDS the new column/table (nullable or with safe default) and dual-writes; Release 2 backfills and switches reads; Release 3 drops the obsolete column only after rollback is no longer needed.
2. Make every forward migration and its corresponding rollback script deterministic and idempotent where possible, avoiding reliance on live wall-clock timestamps or non-deterministic app state.
3. Separate transactional behavior by database engine: wrap DDL in transactions on PostgreSQL/SQLite EXCEPT operations that forbid transactions (e.g., PostgreSQL `CREATE INDEX CONCURRENTLY` must run OUTSIDE a transaction block); on MySQL/MariaDB (implicit DDL commit), keep each file to one atomic statement.
4. Set engine-appropriate lock timeouts (e.g., PostgreSQL `SET lock_timeout = '3s'` and `statement_timeout`; MySQL `lock_wait_timeout`) so a migration aborts cleanly instead of queuing behind long queries.
5. Never write a 'down' migration that drops newly populated customer data—for destructive contract steps, mark them explicitly as irreversible and rely on forward-fix migrations plus verified backups.
6. Test reversible `up -> seed realistic rows -> down -> up` cycles automatically in CI against the exact production DB version, and test irreversible/destructive steps separately with an explicit backup-and-restore verification run.

## Pitfalls
- Assuming an auto-generated `down` script that runs `DROP COLUMN` is a safe production rollback—it permanently destroys data written after the deploy.
- Running PostgreSQL `CREATE INDEX` without `CONCURRENTLY` (or running `CONCURRENTLY` inside a transaction), or `ALTER TABLE ... ADD COLUMN ... NOT NULL` with a volatile default on a large table, blocking live traffic.
- Combining schema DDL and massive million-row backfills in a single migration transaction.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
