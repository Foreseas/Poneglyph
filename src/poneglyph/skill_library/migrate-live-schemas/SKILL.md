---
name: migrate-live-schemas
description: "Change a production database schema while old and new code run side by side, without locking tables or breaking either version: expand, dual-write, backfill, verify, cut over, contract. Use when renaming or dropping a column, changing a type, adding NOT NULL, unique, foreign-key or check constraints, adding an index or a column with a default, or backfilling a large table on Postgres or MySQL. Gives the engine rules models usually miss: lock_timeout plus the lock queue, CREATE INDEX CONCURRENTLY outside a transaction and its INVALID leftovers, NOT VALID then VALIDATE, NOT NULL via a validated check (scan skipped only on PostgreSQL 12+), old-column NOT NULL and trigger direction during cutover, volatile defaults that rewrite the table, MySQL ALGORITHM and LOCK clauses, ORM column caches."
metadata:
  version: "1.0.3"
  tags: "schema-migration, database, migration, schema-change, expand-contract, parallel-change, zero-downtime, backfill, dual-write, rename-column, not-null, online-ddl, lock-timeout, deploy, postgres, mysql, create-index-concurrently, not-valid, validate-constraint, strong-migrations, gh-ost, ignored-columns"
  requires: "code-reading"
  example-task: "Rename users.email_address to email and make it NOT NULL on a 200 million row Postgres table without downtime while the app keeps serving traffic."
  resources: "references/phase-plan.md, references/engine-ddl-pitfalls.md"
  status: "verified"
  verified-by: "PostgreSQL current docs for ALTER TABLE (SET NOT NULL scan skip, NOT VALID, VALIDATE CONSTRAINT lock) and the PostgreSQL 12 release notes; ankane/strong_migrations README; read 2026-12-12; blind paired evaluation 2026-12-13: 1 probe, with-skill 19/20 vs 17/20 without"
  not-checked: "MySQL and MariaDB instant-DDL coverage per exact server version; trigger templates not run against a live database"
---

# Migrate live schemas

Inputs: current and target shape, every reader and writer (services, jobs,
reports, triggers, caches, clients you do not deploy), engine and version,
table size and write rate, replication, deploy style. Output: an ordered
phase plan; each phase names its deploy, the locks it takes, its rollback
and the check that gates the next phase ([phase plan](references/phase-plan.md)).

## Decision rules

- Every step must work with the code version before and after it (rolling deploys and rollbacks run both). Renames, type changes, new NOT NULL or unique rules and drops need expand, migrate, contract; never expand and contract in one deploy.
- Every DDL statement runs with a short `lock_timeout` (for example 5 to 10 s, Postgres; `lock_wait_timeout` in MySQL) and a retry with backoff. Even an instant ALTER waits for an ACCESS EXCLUSIVE lock behind one long transaction, and every later query queues behind it.
- Postgres indexes: `CREATE INDEX CONCURRENTLY` (and `DROP INDEX CONCURRENTLY`). It cannot run inside a transaction block, so disable the migration tool's wrapping transaction. On failure it leaves an INVALID index that still costs writes (and an invalid unique index keeps enforcing uniqueness): check `pg_index.indisvalid`, drop and retry. On a partitioned table build it on each partition, then create the parent index non-concurrently.
- Postgres unique constraint: build the unique index concurrently, then `ADD CONSTRAINT ... UNIQUE USING INDEX`.
- Postgres foreign key or check: `ADD CONSTRAINT ... NOT VALID`, then `VALIDATE CONSTRAINT` in a separate step (it takes a weaker lock and allows writes). Run the two steps in separate transactions: a lock is held until the transaction ends, so the strong lock of the first step would otherwise last through the validation scan.
- Postgres NOT NULL on a big table: `ALTER TABLE t ADD CONSTRAINT c CHECK (col IS NOT NULL) NOT VALID` (brief lock, no scan), `VALIDATE CONSTRAINT c` (SHARE UPDATE EXCLUSIVE, writes continue), then `SET NOT NULL` in its own statement, then drop the check in a later statement. The scan-skipping `SET NOT NULL` exists only on PostgreSQL 12 and later and only when a valid check proves it and the check is not dropped in the same command. On PostgreSQL 11 or earlier `SET NOT NULL` scans the whole table under ACCESS EXCLUSIVE: keep the validated CHECK as the permanent rule, or schedule a window or the upgrade. Check `SHOW server_version` first; do not assume the shortcut.
- Postgres defaults: a constant default on ADD COLUMN is metadata-only (11+); a volatile default (`gen_random_uuid()`, `clock_timestamp()`) rewrites the table. Add the column without a default, set the default after, backfill in batches. Type changes usually rewrite: add a new column instead.
- MySQL/MariaDB: state the algorithm so the server errors instead of silently falling back to a blocking COPY: in MySQL `ALGORITHM=INSTANT` alone (only `LOCK=DEFAULT` is permitted with it) or `ALGORITHM=INPLACE, LOCK=NONE`; check the MariaDB matrix separately; for changes that still copy, use gh-ost or pt-online-schema-change and watch replica lag.
- ORM caches: Rails (and similar) cache column lists; before dropping a column, ship `self.ignored_columns += ["col"]` (or the ORM's equivalent), then drop in a later deploy.
- Backfill: separate from DDL, bounded batches by primary-key range, each its own transaction, idempotent, resumable, throttled on replica lag, only filling gaps (never overwriting newer dual-written values), with a kill switch.
- Dual-write before backfill (or rows written in between are lost); verify parity (counts plus shadow reads that compare both paths) before switching reads; switch reads and stop old writes as separate steps.
- Old column's constraints: before any deploy stops writing the old column, drop its NOT NULL (metadata-only, with `lock_timeout`) and any CHECK or default that new-shape rows would violate, or have the trigger keep filling it; otherwise inserts from the new code fail while old instances still run. Restore nothing until the contract step drops the column.
- Cutover trigger rule: one source of truth per phase, written down. Phase A (old code writes old only): trigger derives new from old on every insert and update. Phase B (new code writes new only): trigger derives old from new, so old instances still read valid data. In a trigger that handles both, separate INSERT from UPDATE, decide by which column changed (`IS DISTINCT FROM OLD`), accept an UPDATE that changes both to consistent values, and raise an error only when they conflict. Conversions that can fail (text to integer) are validated up front by the profiling query; the trigger must either reject the row or store NULL and log it, never swallow it.

Statement-level table for Postgres and MySQL with lock levels and safe
forms: [engine DDL pitfalls](references/engine-ddl-pitfalls.md).

## Checks before calling it done

- Each migration ran on a production-sized copy with timings recorded; lock waits measured with `lock_timeout` set.
- No INVALID index left (`SELECT indexrelid::regclass FROM pg_index WHERE NOT indisvalid`).
- Parity checks at zero mismatches over a meaningful window before cutover.
- Constraints validated, NOT NULL set, old column ignored then dropped, old write paths removed.

## Boundaries

The worst state is stopping halfway with two shapes and no source of truth:
schedule the contract when you start. A small table with a maintenance
window may need only one migration. Planning does not authorize running
anything against production. Query tuning: SQL index skill. API and event
schema evolution: API contracts skill.
