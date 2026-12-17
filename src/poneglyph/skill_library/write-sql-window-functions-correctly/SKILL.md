---
name: write-sql-window-functions-correctly
description: "use this when writing or debugging SQL that uses window functions (OVER, PARTITION BY, ROW_NUMBER, RANK, LAG, LEAD, FIRST_VALUE, LAST_VALUE, running totals, moving averages, top-N per group, percent of total) in PostgreSQL, SQL Server, MySQL 8, SQLite, BigQuery, Snowflake or DuckDB and the results look wrong or duplicated: default frame behaviour with ORDER BY, ROWS versus RANGE, ties and deterministic ordering, filtering on window results, gaps in time series, NULL ordering, and indexes. Not for query plan tuning in general (tune-sql-indexes-and-query-plans)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-17: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "databases, sql, window-functions, row-number, running-total, lag-lead, top-n-per-group, analytics-sql, fensterfunktionen"
  example-task: "LAST_VALUE(price) OVER (PARTITION BY product ORDER BY changed_at) returns the current row's price instead of the latest, and our running total jumps on days with two orders. Fix both queries."
---

# Write SQL window functions correctly

## When to use / not

Use for analytic queries with OVER(). Not for general index tuning (tune-sql-indexes-and-query-plans) or upserts.

## The default frame trap

- With ORDER BY and no frame clause, the frame is **RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW**. Effects:
  - LAST_VALUE(x) returns the current row (or its last peer), not the partition's last value. Use FIRST_VALUE(x) OVER (... ORDER BY t DESC) or add `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`.
  - Running SUM includes all **peers** (rows with the same ORDER BY value): two orders on the same day both show the day's full total. Use `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` plus a unique tie-breaker.
- Without ORDER BY the frame is the whole partition (fine for SUM(x) OVER (PARTITION BY g) as group total).

## Ties and determinism

- ROW_NUMBER over non-unique ordering returns arbitrary, run-to-run different results: always add a unique tie-breaker (ORDER BY created_at, id).
- RANK leaves gaps after ties (1,1,3), DENSE_RANK does not (1,1,2); choose by business rule ("top 3 prices" vs "top 3 products").

## Filtering on window results

Window functions run after WHERE, GROUP BY and HAVING, so they cannot be used there. Wrap in a CTE or subquery: `WITH r AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY ordered_at DESC, id DESC) AS rn FROM orders) SELECT * FROM r WHERE rn = 1`. QUALIFY works in BigQuery, Snowflake, DuckDB, Databricks and Teradata, not in PostgreSQL, SQL Server or MySQL. PostgreSQL alternative for latest-per-group: DISTINCT ON.

## Time series

- LAG/LEAD look at the previous **row**, not the previous day; missing days give wrong deltas. Join to a calendar table (generate_series in PostgreSQL) first, or use a value-based frame.
- "7-day moving average" with `ROWS 6 PRECEDING` is 7 rows; for 7 calendar days use `RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW` (PostgreSQL 11+, MySQL 8, Oracle; SQL Server allows RANGE only with UNBOUNDED/CURRENT ROW).
- LAG(x, 1, 0) supplies a default instead of NULL for the first row.

## Other pitfalls

- NULL ordering differs: PostgreSQL and Oracle sort NULLs last in ascending order, SQL Server, MySQL and SQLite first. Write NULLS FIRST/LAST where supported, or sort on a CASE expression.
- Percent of total: `100.0 * x / SUM(x) OVER ()`; integer columns divide as integers in PostgreSQL and SQL Server otherwise.
- Window over aggregates is allowed: `SUM(SUM(amount)) OVER ()` after GROUP BY.
- COUNT(DISTINCT ...) OVER is not supported in PostgreSQL and SQL Server; use DENSE_RANK tricks or a pre-aggregated subquery.
- Reuse one ordering via the WINDOW clause (PostgreSQL, MySQL, SQLite, SQL Server 2022) to avoid repeated sorts.

## Performance

An index on (partition columns, order columns) can remove the sort; many different PARTITION/ORDER combinations each need a sort. Filter rows before the window step where the logic allows.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
