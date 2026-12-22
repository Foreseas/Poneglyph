---
name: profile-sql-queries-with-explain-analyze
description: "use this when a SQL query slows down as tables grow and you need real execution plan timings, row-estimate drift, index-usage checks and buffer reads using EXPLAIN (ANALYZE, BUFFERS). Not for full database hardware sizing or replication lag debugging."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-22"
  resources: "references/background.md"
  tags: "dev, sql, postgresql, performance, database"
  example-task: "Diagnose why a Postgres order-history query dropped from 15 ms to 4 s using EXPLAIN (ANALYZE, BUFFERS) and eliminate a costly sequential scan or misestimated nested loop."
---
# Profile SQL queries with EXPLAIN ANALYZE

## When to use / not
- Use for PostgreSQL (and analogous SQLite EXPLAIN QUERY PLAN / MySQL EXPLAIN ANALYZE) query optimization.
- Not for blind index-spamming without measuring write overhead or running destructive UPDATE/DELETE EXPLAIN ANALYZE un-wrapped in production.

## Steps
1. Run `EXPLAIN (ANALYZE, BUFFERS)` on realistic parameters in an **isolated staging/clone database**—if you must test mutating statements (`INSERT`/`UPDATE`/`DELETE`), wrap in `BEGIN; EXPLAIN (ANALYZE, BUFFERS) ...; ROLLBACK;` ONLY in isolation (remember `ROLLBACK` does NOT undo sequence increments, `NOTIFY`/external trigger side effects or locks held during execution!).
2. Read the plan bottom-up / deepest nodes first looking for the highest actual time × loops product (remember inner nodes repeat for each outer loop).
3. Compare estimated rows vs actual rows at every node: orders-of-magnitude mismatch (e.g. est=10 vs act=50000) causes bad join choices—run ANALYZE <table>, check stale stats, correlated columns (CREATE STATISTICS), or non-sargable predicates wrapping indexed columns (e.g. LOWER(email) or DATE(created_at)).
4. Check Buffers (shared hit vs shared read vs temp read/written): heavy temp written means work_mem spilled sorts/hashes to disk; high shared read indicates missing selective index or cold cache.
5. Measure before and after adding a targeted composite or partial index (equality columns first, range/order columns last), verifying write cost stays reasonable and rerun on cold + warm runs.

## Pitfalls
- Running EXPLAIN ANALYZE on a DELETE/UPDATE in production without BEGIN...ROLLBACK: actually deletes or modifies live rows.
- Wrapping an indexed column in a non-sargable expression in `WHERE` (e.g. `WHERE EXTRACT(YEAR FROM ts) = 2026` instead of `ts >= '2026-01-01' AND ts < '2027-01-01'`) and wondering why Postgres ignores the B-tree index.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
