---
name: enforce-foreign-key-and-not-null-migrations-without-table-locks
description: "use this when adding FOREIGN KEY, CHECK, or NOT NULL constraints to large live PostgreSQL tables without holding long ACCESS EXCLUSIVE locks that stall reads and writes. Not for brand-new empty tables."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, postgresql, databases, migrations, zero-downtime, sql"
  example-task: "You need to add a NOT NULL constraint and a foreign key to a 50-million-row `orders` table in production without downtime."
---
# Add foreign key and NOT NULL constraints without table locks

## When to use / not
- Use when adding constraints to large, actively queried PostgreSQL tables where a full-table scan under `ACCESS EXCLUSIVE` would cause an outage.
- Not necessary for brand-new or tiny tables (<10k rows) during offline maintenance.

## Steps
1. **Fence new violations first** (deploy app validation or add a `NOT VALID` constraint right away) or recheck after backfill, then backfill existing `NULL` or orphaned rows in small batches (e.g., 5,000 rows per transaction) until zero violations remain.
2. For a **foreign key**, commit in its own transaction with `SET LOCAL lock_timeout = '2s'`: `ALTER TABLE orders ADD CONSTRAINT fk_orders_user FOREIGN KEY (user_id) REFERENCES users(id) NOT VALID;` — this acquires `SHARE ROW EXCLUSIVE` on both tables (allowing ordinary `SELECT` reads while blocking concurrent writes briefly) without scanning existing rows.
3. In a separate transaction, run `ALTER TABLE orders VALIDATE CONSTRAINT fk_orders_user;` — validation scans existing rows under `SHARE UPDATE EXCLUSIVE`, allowing concurrent reads and writes.
4. For **NOT NULL** on large tables, commit each lock-sensitive step in a **separate transaction** with `SET LOCAL lock_timeout`: (a) add `CHECK (col IS NOT NULL) NOT VALID`, (b) run `VALIDATE CONSTRAINT`, (c) on PostgreSQL 12+, run `ALTER TABLE ... ALTER COLUMN col SET NOT NULL` (reusing the validated check to skip a full scan), then drop the redundant check.
5. Ensure a matching index exists on the referencing foreign-key column (`CREATE INDEX CONCURRENTLY`) so parent-row deletes/updates do not trigger sequential scans.

## Pitfalls
- Running `ADD CONSTRAINT ... FOREIGN KEY` or `SET NOT NULL` directly on a multi-gigabyte table — `SET NOT NULL` takes `ACCESS EXCLUSIVE` (blocking reads and writes), while `ADD FOREIGN KEY` takes `SHARE ROW EXCLUSIVE` on both tables (blocking concurrent writes during the full scan).
- Forgetting `SET LOCAL lock_timeout = '2s'` before the brief metadata-only `ALTER TABLE` step.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
