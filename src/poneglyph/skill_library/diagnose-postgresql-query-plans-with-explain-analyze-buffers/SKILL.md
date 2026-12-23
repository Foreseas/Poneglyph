---
name: diagnose-postgresql-query-plans-with-explain-analyze-buffers
description: "use this when a PostgreSQL query is slow in production or staging and you need to read `EXPLAIN (ANALYZE, BUFFERS)` output accurately — spotting row-estimate mismatches, sequential scans on huge tables, disk spills, and excessive shared buffer reads before adding indexes. Wrap mutating queries in a rolled-back transaction."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "databases, postgresql, sql, performance, indexing, query-tuning"
  example-task: "Analyze a 4-second PostgreSQL reporting query with `EXPLAIN (ANALYZE, BUFFERS)` to identify a 100x row-estimate error and missing composite index."
---
# Diagnose PostgreSQL query plans with EXPLAIN ANALYZE BUFFERS

## When to use / not
- Use whenever tuning slow SELECT, JOIN, or aggregation queries in PostgreSQL before guessing at indexes or rewriting SQL.
- Always run plain `EXPLAIN` first before `EXPLAIN (ANALYZE, BUFFERS)`. Isolate risky or mutating statements (`INSERT`/`UPDATE`/`DELETE`, volatile functions, sequences, external triggers) in a staging/clone database because `BEGIN; ... ROLLBACK;` cannot undo every side effect (such as sequence increments, locks, or WAL/bloat).

## Steps
1. **Inspect plain `EXPLAIN` first, then run `EXPLAIN (ANALYZE, BUFFERS)`** (adding `SETTINGS` on PG 12+) on safe read-only or isolated queries so you see real execution timing, actual row counts, and exact 8 KB page hits/reads/temp spills.
2. **Read bottom-up and compare estimated vs. actual rows per loop:** compare planner `rows=X` directly against `actual rows=Y` **per loop** (multiply `actual rows × loops` only to gauge total work done across the node). Large per-loop misestimates cause poor join choices — fix with `ANALYZE table_name` or `CREATE STATISTICS`.
3. **Inspect `Buffers: shared hit=... read=... temp read/written=...`:** high `shared hit + read` indicates excessive page scans (missing/unselective index or heavy `Filter:` discards); attribute `temp read/written` to the **specific node** that produced it (`Sort`, `Hash`, `Materialize`, CTE/tuplestore, etc.) before tuning `work_mem` or rewriting the query.
4. **Check why an index was skipped or inefficient:** verify predicates are **SARGable** (avoid `WHERE LOWER(email) = ...` unless an expression index exists; avoid leading wildcards `LIKE '%foo'` without `pg_trgm`), match composite index column order (`equality` columns first, then `range`/`ORDER BY`), and watch for Heap Fetches on stale visibility maps.
5. **Re-run `EXPLAIN (ANALYZE, BUFFERS)` after each change** on realistic data volumes (warm + cold cache) and verify both latency and total buffer reads dropped.

## Pitfalls
- Running `EXPLAIN ANALYZE DELETE FROM ...` outside a `BEGIN ... ROLLBACK` block and actually deleting production rows.
- Benchmarking only against a tiny 500-row dev table where PostgreSQL rightly prefers a `Seq Scan` over an index.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
