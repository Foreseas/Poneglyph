# Index and query plan tables

Measured on a Linux test machine, 8 October 2026: Debian 13, PostgreSQL
17.11 (local, Unix socket, `shared_buffers` 128 MB, `work_mem` 4 MB,
database collation C.UTF-8), psycopg 3.3.6. Table `orders`: 600,000
rows, one per minute from 2025-01-01, `customer_id` uniform 0..20,000,
`status` = `done` 576,240 / `refunded` 12,000 (ids 1..12,000, i.e. the
oldest rows) / `failed` 11,172 / `pending` 588, `email` = 100,000
distinct mixed-case values. All plans `EXPLAIN (ANALYZE, BUFFERS,
TIMING OFF)` after `VACUUM ANALYZE`. Buffers = shared hit + read for the
whole statement's top node. The author's
scripts (`lab.py`, `lab2.py`, `lab3.py`) are not part of this library.

## Access paths

| # | Query / index | Plan | Buffers | Time |
|---|---|---|---|---|
| E1a | `status='pending' AND created_at` 3-month range, index `(created_at, status)` | Index Only Scan, 132 rows | 512 | 46.3 ms |
| E1b | same, index `(status, created_at)` | Index Only Scan, 132 rows | 4 | 0.10 ms |
| E2a | `lower(email) = ?`, plain index on `email` | Parallel Index Only Scan, rows removed by filter 199,998 x 3 | 1,047 | |
| E2b | same, expression index on `lower(email)` | Index Scan, 6 rows | 9 | 0.10 ms |
| E2c | `created_at::date = '2025-03-03'`, index on `created_at` | Parallel Index Only Scan, rows removed 199,520 x 3 | 1,645 | |
| E2d | `created_at >= '2025-03-03' AND < '2025-03-04'` | Index Only Scan, 1,440 rows | 8 | 0.25 ms |
| E9a | `email_icu LIKE 'User4242@%'`, column collation `en-US-x-icu`, default opclass | Parallel Index Only Scan (full) | 1,089 | |
| E9b | same, index with `text_pattern_ops` | Index Only Scan, 6 rows | 4 | |

## ORDER BY ... LIMIT trap

| # | Query / index | Plan | Buffers | Time |
|---|---|---|---|---|
| E4a | `status='refunded' ORDER BY created_at DESC LIMIT 10`, index on `created_at` | Limit, Index Scan Backward, estimated cost 27.87, rows removed by filter 588,000 | 12,877 | 87.8 ms |
| E4b | same, index `(status, created_at)` | Limit, Index Scan Backward | 4 | 0.08 ms |
| E3 | rare customer (single-column indexes on `customer_id` and `created_at`) | Bitmap Heap Scan + Sort (planner chose correctly: matches not clustered) | 15 | |

## Statistics

Table `people`: 500,000 rows, `city = g % 1000`, `zip = city*10 + (g%7=0)`.

| # | Query | Without extended stats | With extended stats | Actual |
|---|---|---|---|---|
| E5 | `city=42 AND zip=420` | 1 row per worker | 138 per worker (`dependencies`) | 214 per worker (2 processes) |
| E5b | `GROUP BY city, zip` | 50,000 groups | 1,994 (`ndistinct`) | 2,000 |

## Prepared statements and generic plans

`PREPARE s(text) AS SELECT count(*), sum(total) FROM orders WHERE status = $1`, index on `status`, `plan_cache_mode = auto`.

| # | Sequence | Result |
|---|---|---|
| E6a | `EXPLAIN (GENERIC_PLAN)` | Index Scan, estimated 150,000 rows for any value (actual 588 to 576,240) |
| E6b | 6 executions with `'done'`, then `'pending'` | `generic_plans = 3, custom_plans = 5`; `'pending'` ran the generic plan (estimate 150,000, actual 588) |
| E6c | after the switch, `'done'` | Parallel Index Scan over 576,240 rows (estimate 62,500 per worker, actual 192,080), ~48 ms, about the same as the custom seq scan because the table was cached |
| E6d | 6 executions with `'pending'`, then `'done'` | `generic_plans = 0, custom_plans = 7`; `'done'` got a custom Parallel Seq Scan |
| E10c | `EXPLAIN (GENERIC_PLAN)` with only a partial index `WHERE status='pending'` | Parallel Seq Scan (partial index not provably usable for `$1`) |

## Index-only scans and vacuum

Index `(customer_id) INCLUDE (total)`, query `sum(total) WHERE customer_id BETWEEN 100 AND 400` (9,032 rows).

| # | State | Heap Fetches | Buffers |
|---|---|---|---|
| E7a | after `VACUUM` | 0 | 39 |
| E7b | after updating those 9,032 rows, autovacuum off | 12,150 | 11,822 |
| E7c | after `VACUUM` again | 0 | 74 |

## Write cost

| # | Setup | Result |
|---|---|---|
| E11a | insert 300,000 rows, no secondary index | 0.64 s, 29 MB total |
| E11b | same, 6 secondary B-tree indexes on random-valued columns | 6.88 s, 94 MB total |
| E8a | table `h` 200,000 rows, `fillfactor=100`, update unindexed `v` on 20,000 rows | 20,000 updates, 0 HOT |
| E8b | same, `fillfactor=85` | 20,000 updates, 3,471 HOT |
| E8c | update indexed `k` on 20,000 rows (either fillfactor) | 0 HOT |
| E10a | full index `(created_at, status)` vs partial `(created_at) WHERE status='pending'` | 18 MB vs 32 kB |
| E10b | literal `status='pending' AND created_at > '2025-10-01'` | partial index used, 3 buffers |

## Plan-reading checklist of symptoms

| Symptom in plan | Usual cause | First move |
|---|---|---|
| estimate 1, actual thousands, under a Nested Loop | correlated predicates, stale stats, unknown function selectivity | `ANALYZE`, extended statistics, rewrite predicate |
| `Rows Removed by Filter` large under an index scan | predicate column not in index range part, or non-sargable | reorder composite index, expression index, rewrite |
| `Limit` over `Index Scan Backward` with large removed count | ORDER BY ... LIMIT trap | composite index filter columns then sort column |
| `Index Only Scan` with high `Heap Fetches` | visibility map not current | vacuum more often (autovacuum scale factor per table) |
| plan shows `$1` and wrong estimate | generic plan | `EXPLAIN (GENERIC_PLAN)`, `plan_cache_mode`, literals for skewed columns |
| `Sort Method: external merge Disk` | `work_mem` too small or missing sort index | index that provides the order, or per-query `work_mem` |
| fast on second run only | cache effect | compare buffers, test cold |

## Version notes

- PostgreSQL 16 added `EXPLAIN (GENERIC_PLAN)`.
- PostgreSQL 18: B-tree skip scan, `BUFFERS` included with `ANALYZE`,
  `Index Searches` line, fractional row counts, `pg_upgrade` keeps
  planner statistics except those from `CREATE STATISTICS`
  (`vacuumdb --analyze-in-stages --missing-stats-only` fills the gap).
- PostgreSQL 19: `pg_upgrade` keeps extended statistics too; new modules
  `pg_plan_advice` and `pg_stash_advice` to influence plans per query.
- psycopg 3 and pgJDBC prepare server-side after 5 executions by default
  (`prepare_threshold` / `prepareThreshold`); PgBouncer transaction mode
  needs its prepared-statement support (`max_prepared_statements` above 0) or
  prepares turned off.
