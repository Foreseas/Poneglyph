---
name: run-safe-postgresql-schema-migrations
description: "use this when altering live production PostgreSQL tables (adding columns, NOT NULL constraints, indexes, renames, drops) without blocking traffic behind long exclusive locks or breaking rolling deploys. Not for SQLite migrations (see write-safe-sqlite-schema-migrations) or PostgreSQL vacuum/replication tuning."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-22"
  resources: "references/background.md"
  tags: "dev, postgresql, database, migrations, reliability"
  example-task: "Add a NOT NULL constraint and a new index on a 50M-row PostgreSQL table online without stalling incoming API queries."
---
# Run safe PostgreSQL schema migrations

## When to use / not
- Use for production PostgreSQL schema changes during zero-downtime or rolling application deployments.
- Not for SQLite file rebuilds (see write-safe-sqlite-schema-migrations) or initial empty-database bootstrapping.

## Steps
1. Set explicit **operation-specific** timeouts inside every migration session (e.g. short `SET lock_timeout = '2s'` for fast metadata DDL, and an appropriately sized `statement_timeout`—never a tiny 10s `statement_timeout` on a multi-minute `CREATE INDEX CONCURRENTLY` or `VALIDATE CONSTRAINT`, which would abort it mid-run!).
2. Create indexes without blocking writes using `CREATE INDEX CONCURRENTLY` (outside an explicit transaction block); if it fails, query `pg_index` (`SELECT indexrelid::regclass FROM pg_index WHERE NOT indisvalid;` — `pg_indexes` does not expose `indisvalid`!), drop it concurrently and retry.
3. Add `NOT NULL` safely on large tables: FIRST ensure all app writers stop inserting/updating `NULL`s (because `ADD CONSTRAINT ... NOT VALID` immediately enforces the check on every new/updated row!), THEN run `ADD CONSTRAINT chk_col_nn CHECK (col IS NOT NULL) NOT VALID`, backfill historical `NULL`s in small batches, run `VALIDATE CONSTRAINT chk_col_nn`, and on PG 12+ add `SET NOT NULL`.
4. Use expand-and-contract for renames, type changes or column removals: add new column -> dual-write -> backfill -> switch reads -> drop old column in a later deploy so old and new app pods coexist safely.
5. Check PostgreSQL version behavior (e.g. PG 11+ adds columns with non-volatile DEFAULT without rewriting the table) and test the exact migration + rollback plan on a realistic-size staging copy before production.

## Pitfalls
- Running plain CREATE INDEX or ALTER TABLE ... SET NOT NULL on a busy large table without lock_timeout: causes cascading site outages from lock queueing.
- Renaming a column directly during a rolling deploy: crashes every older running container immediately.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
