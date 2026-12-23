---
name: add-covering-and-partial-postgresql-indexes
description: "use this when hot PostgreSQL queries still perform expensive heap fetches or bloat indexes with inactive rows and you want to speed them up using partial (`WHERE`) indexes and covering (`INCLUDE`) indexes for Index-Only Scans without locking production writes. Not for full-text GIN or vector indexes."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "databases, postgresql, indexing, performance, sql"
  example-task: "Create a `CONCURRENTLY` partial covering index `ON orders (customer_id, created_at) INCLUDE (total_cents) WHERE status = 'open'` aiming for a measured ~90% index-size reduction and Index-Only Scans."
---
# Add covering and partial PostgreSQL indexes

## When to use / not
- Use on large tables where queries repeatedly filter a small active subset (e.g., `status = 'pending'`, `deleted_at IS NULL`) or read 1–2 extra non-key columns that force random heap lookups.
- Not on small tables where `EXPLAIN (ANALYZE, BUFFERS)` shows a Sequential Scan is already cheaper, or on high-churn columns where autovacuum cannot keep the visibility map current (Index-Only Scans degrade back to heap fetches if pages are not marked all-visible).

## Steps
1. **Inspect the actual query plan with `EXPLAIN (ANALYZE, BUFFERS)` first:** check for high `Heap Fetches` on existing indexes or large B-tree scans over rows filtered out by a selective predicate.
2. **Shrink index footprint with a partial index (`WHERE` predicate):** when 90 %+ of rows are archived/completed, add `WHERE status = 'pending'` (or `WHERE deleted_at IS NULL`)—the query's `WHERE` clause MUST logically imply the index predicate for the planner to use it.
3. **Eliminate heap fetches with `INCLUDE (col1, col2)` covering columns:** put filter/sort columns in the key list `(tenant_id, created_at DESC)` and read-only payload columns in `INCLUDE (amount, currency)` so B-tree inner pages stay compact while leaf pages satisfy Index-Only Scans.
4. **Always build production indexes with `CREATE INDEX CONCURRENTLY`:** run outside a transaction block so writes are not blocked by `SHARE` locks (note: `CONCURRENTLY` is not supported directly on partitioned parent tables—create `ON ONLY` parent, build concurrently on each partition, then `ALTER INDEX ... ATTACH PARTITION`). If your build fails, verify no build is still active in `pg_stat_progress_create_index` before running `DROP INDEX CONCURRENTLY` on your specific `INVALID` index.
5. **Verify `Index Only Scan` and low `Heap Fetches` after `VACUUM ANALYZE`:** re-run `EXPLAIN (ANALYZE, BUFFERS)`—Index-Only Scans rely on PostgreSQL's visibility map, so ensure autovacuum keeps the table's pages marked all-visible.

## Pitfalls
- Running `CREATE INDEX` without `CONCURRENTLY` on a busy table, locking out all `INSERT`/`UPDATE`/`DELETE` traffic for minutes.
- Writing a query with a parameterized or differently phrased `WHERE` predicate that PostgreSQL's planner cannot prove matches the partial index condition.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
