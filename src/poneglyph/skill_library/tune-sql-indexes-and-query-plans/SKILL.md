---
name: tune-sql-indexes-and-query-plans
description: "Make slow SQL queries fast and keep them fast by reading the execution plan the database actually ran, not by guessing indexes. Compare estimated with actual rows to find cardinality misestimates, count buffers instead of trusting timings on a warm cache, design composite indexes with equality columns before range and sort columns, keep predicates sargable (no function or cast wrapped around an indexed column unless an expression index matches), avoid the ORDER BY ... LIMIT trap where the planner walks the sort index and filters most of the table, give correlated columns extended statistics, watch prepared statements switch to a generic plan after five executions, keep index-only scans index-only with vacuum, use partial and covering indexes deliberately, and pay for every index on the write path (HOT updates, insert cost); proven with before-and-after EXPLAIN (ANALYZE, BUFFERS) on production-shaped data."
metadata:
  version: "1.0.3"
  tags: "slow-query, slow-sql, query-optimization, query-tuning, sql-performance, database-performance, postgres-performance, postgresql, mysql, explain, explain-analyze, explain-buffers, query-plan, execution-plan, planner, query-planner, optimizer, cost-based-optimizer, cardinality-estimation, row-estimate, misestimate, estimated-vs-actual-rows, statistics, analyze, stale-statistics, extended-statistics, create-statistics, functional-dependencies, ndistinct, mcv, correlated-columns, index, indexes, indexing, add-index, missing-index, which-index, composite-index, multicolumn-index, column-order, index-column-order, equality-before-range, leftmost-prefix, skip-scan, b-tree, btree, sargable, non-sargable, function-on-column, expression-index, functional-index, lower-email, cast-on-column, date-trunc-index, like-prefix, text-pattern-ops, collation, icu-collation, order-by-limit, limit-trap, top-n-query, sort-index, index-scan-backward, rows-removed-by-filter, seq-scan, sequential-scan, full-table-scan, bitmap-heap-scan, index-only-scan, heap-fetches, visibility-map, vacuum, autovacuum, covering-index, include-columns, partial-index, filtered-index, prepared-statement, generic-plan, custom-plan, plan-cache-mode, parameter-sniffing, plan-regression, hot-update, heap-only-tuple, fillfactor, write-amplification, index-bloat, unused-index, duplicate-index, pg-stat-statements, auto-explain, pg-stat-user-indexes, join-order, nested-loop, hash-join, n-plus-one, create-index-concurrently, use-the-index-luke"
  requires: "code-reading, database-access, test-execution"
  example-task: "Our PostgreSQL orders API got slow as the table grew to 40 million rows: the 'latest 20 refunded orders' page takes 4 seconds, the login lookup by lower(email) does a full scan, a dashboard query filtering on city and zip picks a nested loop that runs for minutes, and the same prepared statement is fast in psql but slow from the app. Someone proposed adding an index on every filtered column. Find out what each query is really doing, fix it with the fewest indexes and statistics changes, and prove the fix without slowing down writes."
  resources: "references/index-plan-tables.md"
  status: "verified"
  verified-by: "compared the PostgreSQL 19 manual (multicolumn and partial indexes, operator classes, index-only scans, EXPLAIN, PREPARE, HOT, statistics, pg_upgrade), the release notes of 18 and 19, plancache.c, the optimizer studies of 2015 and 2025 and the psycopg, pgJDBC and PgBouncer documentation"
  sources-checked: "2026-12-25"
  not-checked: "the measurements on PostgreSQL 17.11 were not run again; the remarks on SQL Server, Oracle and MySQL were not compared"
---

# Tune SQL Indexes and Query Plans

Use when a SQL query is slow or got slower, when deciding which indexes a
table needs, when reviewing a migration that adds or drops indexes, when
a query is fast in a console but slow from the application, when the
plan changed after a data load, upgrade or deploy, and when writes slowed
down after indexes were added. Inputs are the exact statement as the
application sends it (with parameter style), the database engine and
version, table sizes and data distribution (skew, correlation, how values
change over time), existing indexes, and the write rate. Produce, per
query, the plan before and after with estimated versus actual rows and
buffer counts, the index or statistics change and why it is the smallest
one, the write-side cost, and a regression check.

Examples are PostgreSQL unless stated; the mechanisms (B-tree order,
cardinality estimation, plan caching, write cost of indexes) exist in
MySQL/InnoDB, SQL Server and Oracle under other names. Measurements are
from PostgreSQL 17.11 on 600,000 rows; see the
[tables](references/index-plan-tables.md).

## Knowledge that changes decisions

### The plan is the evidence, and estimates are the usual culprit

A cost-based optimizer picks a plan from row-count estimates. Leis et
al. ("How Good Are Query Optimizers, Really?", PVLDB 2015, Join Order
Benchmark: 113 queries on real IMDB data) found that every industrial
estimator routinely errs by a factor of 1000 or more on multi-join
queries, mostly underestimating, and that these cardinality errors, not
the cost model, dominate bad plans; PostgreSQL 9.4 could not finish
about 10% of the queries in reasonable time for that reason (their 2025
retrospective). So the first diagnostic is not "which index is missing"
but "where do estimated rows and actual rows diverge, and from which node
upward". A plan whose estimates are right and is still slow needs a
different access path; a plan with a wrong estimate needs better
information first, or the next index will be misused too.

Read `EXPLAIN (ANALYZE, BUFFERS)`, not bare `EXPLAIN`: only `ANALYZE`
shows actual rows, loops and `Rows Removed by Filter`. It executes the
statement, so wrap `INSERT/UPDATE/DELETE` in `BEGIN; ... ROLLBACK;`.
Compare buffers (pages touched), not milliseconds: on a warm cache a bad
plan can look fast (measured: a generic plan that index-scanned 576,240
rows took the same ~50 ms as the seq scan because everything was in
memory). Buffers predict what happens when the data is not cached.
PostgreSQL 18 includes `BUFFERS` automatically with `ANALYZE` and adds
an `Index Searches` count per index node. Per-node row counts are per
loop and, under parallel query, per process: multiply by `loops`.

Capture the real statement. ORMs add casts, `IN` lists and `LIMIT`s;
drivers may prepare statements (see generic plans below). Use
`pg_stat_statements` to rank by total time and `auto_explain` with
`log_min_duration` to catch the plan that ran in production, because a
plan reproduced by hand with literals can differ from the one the app
got with parameters.

### Index column order: equality first, then range, then sort

A B-tree is sorted by its first column, then by the second within equal
first values, and so on. A range condition on a column stops later
columns from narrowing the scan: they are only checked row by row inside
the range (PostgreSQL docs 11.3; Winand, Use The Index, Luke). For
`status = 'pending' AND created_at in a 3-month window`:
`(created_at, status)` read 512 buffers and 46 ms; `(status, created_at)`
read 4 buffers and 0.1 ms for the same 132 rows. The rule is "columns
compared with `=` first, then one range or sort column", not "most
selective column first". Columns after the range column still help as
filters and for index-only scans, but do not reduce pages read.

PostgreSQL 18 adds B-tree skip scan: an index on `(x, y)` can serve
`WHERE y = ?` by repeated searches for each `x` when `x` has few distinct
values. That makes a leading low-cardinality column less harmful, but it
is a planner choice, not a guarantee; design for the common predicates.

### Keep predicates sargable

An index on `col` serves conditions on `col`, not on `f(col)`.
`lower(email) = ?` with a plain index on `email` scanned the whole index
(1,047 buffers, about 600,000 rows removed by filter); an expression
index on `lower(email)` read 9 buffers. `created_at::date = '2025-03-03'`
read 1,645 buffers; the equivalent half-open range
`created_at >= '2025-03-03' AND created_at < '2025-03-04'` read 8.
Rewrite the predicate when you can (ranges instead of date functions,
store normalized values); create an expression index whose expression
matches the query text exactly when you cannot. Implicit casts count:
comparing a column with a parameter of a different type can wrap the
column in a cast. Check `Index Cond` in the plan; a condition that only
appears under `Filter` did not use the index to narrow the scan.

`LIKE 'prefix%'` is a range on a B-tree only under the C collation. On
an ICU (`en-US-x-icu`) column the default index scanned fully (1,089
buffers); an index with `text_pattern_ops` read 4. That index does not
serve `<`/`>`/`ORDER BY` in the linguistic collation, so it is often an
additional index. Leading wildcards (`'%term'`) need trigram (`pg_trgm`)
or full-text indexes.

### The ORDER BY ... LIMIT trap

For "latest 10 rows matching X" the planner may walk an index on the
sort column backwards and filter rows until it has 10, assuming matches
are spread evenly. When they are clustered at the far end (old refunds,
inactive tenants, archived rows), it reads almost everything: 2% of rows
had status `refunded`, all of them old; with an index on `created_at`
the plan read 12,877 buffers, removed 588,000 rows by filter and took
88 ms with a cost estimate of 28. A composite `(status, created_at)`
index read 4 buffers in 0.08 ms. Symptom: `Limit` over
`Index Scan [Backward]` with a large `Rows Removed by Filter`. Fix with
an index that has the filter columns first and the sort column last, so
the first 10 entries in the range are the answer (this is also the index
keyset pagination needs).

### Statistics: correlation, skew and staleness

The planner assumes columns are independent and multiplies
selectivities. For `city = 42 AND zip = 420`, where zip depends on city,
it estimated 1 row per worker against 214 actual; after
`CREATE STATISTICS ... (dependencies) ON city, zip` and `ANALYZE` it
estimated 138. `GROUP BY city, zip` was estimated at 50,000 groups
against 2,000 actual; with `(ndistinct)` statistics, 1,994. One-row
underestimates are what make the planner choose nested loops that then
run millions of times; fix the estimate before adding indexes.
Single-column statistics also miss skew beyond the most-common-values
list and go stale after bulk loads until autoanalyze runs. Run `ANALYZE`
after large loads and after every `pg_upgrade`: before PostgreSQL 18 no
statistics survive it, 18 keeps the normal ones but not those from
`CREATE STATISTICS`, and only 19 keeps both; raise the statistics target on skewed
columns that matter.

### Prepared statements switch to a generic plan

PostgreSQL plans a prepared statement for its actual parameter values
for the first five executions, then compares a generic plan (built
without values) with the average custom-plan cost and, if not much more
expensive, keeps the generic plan from then on (`plancache.c`; the docs
call it "the current rule"). Drivers prepare automatically (psycopg 3
after 5 executions by default, JDBC after 5, many ORMs). Measured on a
status column with 588 to 576,240 rows per value: the generic plan
estimated 150,000 rows for any value (the per-value average) and was
adopted after five executions with a common value; started with the
rare value, the statement kept custom plans. A partial index
`WHERE status = 'pending'` is unusable by a generic plan with
`status = $1` (measured: parallel seq scan), because the planner cannot
prove the parameter matches. Diagnose with `EXPLAIN (GENERIC_PLAN)` (PG
16+) or by checking for `$1` in `EXPLAIN EXECUTE`, and
`pg_prepared_statements.generic_plans`. Fixes: `plan_cache_mode =
force_custom_plan` for the session or role where skew matters, literal
values for the few skewed columns that select partial indexes, or
separate statements per value class. SQL Server's "parameter sniffing"
is the same problem with a different default (first value wins).

### Index-only scans depend on vacuum

An index-only scan avoids the table only for pages marked all-visible in
the visibility map. After vacuum: 0 heap fetches, 39 buffers. After
updating the matching 9,032 rows with autovacuum off: 12,150 heap
fetches and 11,822 buffers for the same "index-only" plan. After
`VACUUM`: 0 heap fetches again. A covering index (`INCLUDE (cols)`)
only pays off on tables that vacuum keeps up with; check `Heap Fetches`.

### Every index taxes writes

Inserting 300,000 rows took 0.64 s with no secondary index and 6.88 s
with six (random-valued) secondary indexes, and the table plus indexes
grew from 29 MB to 94 MB. Updates pay too: a heap-only tuple (HOT)
update avoids touching indexes only if no indexed column changes (BRIN
indexes do not count) and the new row version fits on the same page. Updating an unindexed column
gave 0 HOT updates at `fillfactor = 100` and 3,471 of 20,000 at
`fillfactor = 85`; updating an indexed column gave 0 HOT updates at
either setting. So adding an index on a frequently updated column can
turn cheap updates into index-maintaining ones, and `INCLUDE` columns
count as indexed. "Index every filtered column" multiplies this cost and
gives the planner more ways to pick a wrong plan when estimates are off
(Leis et al. observed larger degradation with more indexes available).

### Partial indexes are small but literal

An index on `created_at WHERE status = 'pending'` was 32 kB against
18 MB for `(created_at, status)` and served the literal query with 3
buffers. It is chosen only when the query's predicate provably implies
the index predicate (literal values, not parameters under a generic
plan), and it must be kept in sync with the code that writes the status.

## Method

1. Rank and capture. From `pg_stat_statements` (or the slow log), take
   the statements with the largest total time, not the single slowest
   call. Get the plan the application really ran (`auto_explain`, or
   reproduce with the same parameter style and prepared-statement
   behaviour). Note table sizes and the distribution of the filtered
   columns.
2. Read the plan bottom-up. For each node compare estimated rows with
   actual rows times loops; mark the lowest node where they diverge by
   10x or more. Note buffers, `Rows Removed by Filter`, `Heap Fetches`,
   sorts spilling to disk, and nested loops with large `loops`.
3. Fix information before access paths. Misestimate on a single table:
   `ANALYZE`, higher statistics target, extended statistics for
   correlated columns, expression statistics for expressions. Generic
   plan: confirm with `EXPLAIN (GENERIC_PLAN)` and choose a plan-cache
   fix. Non-sargable predicate: rewrite the query.
4. Choose the smallest index that turns the scan into a narrow range.
   Order columns: equality predicates, then the one range or sort column,
   then optional `INCLUDE` columns for index-only scans. Prefer extending
   an existing index whose leading columns already match over adding a
   new one; consider partial indexes for small hot subsets queried with
   literals; use expression indexes or `text_pattern_ops` where the
   predicate needs them.
5. Price the write side. List indexes on the table, the columns each
   update changes, and whether those updates are HOT today
   (`n_tup_hot_upd` / `n_tup_upd`). Check `pg_stat_user_indexes.idx_scan`
   for unused or duplicate indexes to drop (after a full business cycle
   and on every replica that serves reads).
6. Apply safely. Create indexes with `CREATE INDEX CONCURRENTLY` on live
   tables and check for an `INVALID` index if it fails (see
   migrate-live-schemas); run `ANALYZE` after.
7. Prove it. On production-shaped data (copy of statistics or a sampled
   copy with the same skew; a 1,000-row dev table proves nothing), record
   before/after plans with buffers for the rare, the common and the worst
   parameter values, through the same prepared-statement path as the
   application. Re-run after the sixth execution. Keep the plans in the
   change description and add a regression check (plan shape or buffer
   budget in a test against a seeded database, or an alert on
   `pg_stat_statements` mean time).

## Boundaries and failure modes

- Not every slow query is an index problem: lock waits, connection pool
  exhaustion, N+1 query patterns, returning far too many rows, network
  round trips and missing pagination look like slow SQL (see
  profile-performance-bottlenecks and paginate-with-keyset-cursors).
- Planner hints (`pg_hint_plan`, `pg_plan_advice` in PostgreSQL 19, `SET
  enable_seqscan = off`) are diagnostic tools; leaving them in code freezes a plan that will be
  wrong when data changes.
- Timings from a second run measure the cache. Measure cold or count
  buffers, and compare like with like.
- A seq scan is the right plan when a large fraction of the table
  matches or the table is small; forcing an index there is slower.
- Engines differ: InnoDB secondary indexes point to the primary key, so
  covering and primary-key width work differently; MySQL has no partial
  indexes; SQL Server and Oracle cache plans differently. Re-check the
  mechanism in your engine's docs.
- The numbers here are from one version, one machine and synthetic data
  with deliberate skew and correlation; reproduce on your own data before
  quoting them.

## Sources

- Leis, Gubichev, Mirchev, Boncz, Kemper, Neumann: "How Good Are Query
  Optimizers, Really?", PVLDB 9(3) 2015; extended in VLDB Journal 2018;
  retrospective "Still Asking: How Good Are Query Optimizers, Really?",
  PVLDB 18 (2025).
- Markus Winand: Use The Index, Luke (multicolumn index order, function
  on column, top-N queries, partial indexes).
- PostgreSQL documentation: 11.3 Multicolumn Indexes (range on leading
  column, skip scan in 18), 11.9 Operator Classes (`text_pattern_ops`),
  11.11 Index-Only Scans and Covering Indexes, 14.1 Using EXPLAIN, 14.2
  Statistics Used by the Planner and `CREATE STATISTICS`, `PREPARE`
  (generic versus custom plans), `plan_cache_mode`, storage page layout
  and HOT; release notes 18 (skip scan, `BUFFERS` default, statistics
  kept by `pg_upgrade`, extended statistics not) and 19.
- PostgreSQL source `src/backend/utils/cache/plancache.c`,
  `choose_custom_plan` (five custom plans, then cost comparison).
- Local measurements, October 2026, see the
  [tables](references/index-plan-tables.md).
- GitHub skill reviewed as comparison: supabase/agent-skills
  `supabase-postgres-best-practices` (v1.1.1). Its query rules ("add
  indexes on WHERE and JOIN columns", index type list, partial indexes)
  are rule cards with unmeasured "10-1000x" impact labels; they do not
  cover column order with ranges, estimate-versus-actual diagnosis,
  generic plans, the LIMIT trap, visibility-map dependence or the write
  cost of indexes, so it was not used as a base.
