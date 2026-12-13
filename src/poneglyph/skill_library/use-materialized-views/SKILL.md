---
name: use-materialized-views
description: "use this when repeated PostgreSQL aggregates are slow and some staleness is acceptable. Choose a materialized view, create a qualifying unique index and schedule non-overlapping REFRESH MATERIALIZED VIEW CONCURRENTLY jobs."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 17/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "materialized-views, postgresql, concurrent-refresh, scheduling, sql"
  example-task: "Speed up a daily totals dashboard without blocking readers during refreshes."
---

# Use materialized views for expensive aggregations

## When to use

Measure the query, read frequency, refresh cost and maximum acceptable lag. Use a regular view or direct query for transaction-current results. Consider incremental maintenance if a full rebuild exceeds the budget.

## Prerequisites

Assume `public.orders(placed_at timestamptz NOT NULL, amount numeric NOT NULL)` and a `reporting` schema. Use PostgreSQL 17–18 with `MAINTAIN` on the view for refresh. PostgreSQL 16 requires ownership. The initial load and index creation here run as the owner. Run psql from a scheduler with a pinned database and login role.

## Decision table

| Situation | Action |
| --- | --- |
| First load or maintenance window | Plain refresh usually uses fewer resources but can block readers. |
| Readers must keep working | Use `CONCURRENTLY` after initial population with a qualifying unique index. |
| Job overlap or long lock waits | Skip duplicate runs, bound lock waits and alert on age since last success. |

## Steps / commands

1. Inspect the base plan with `EXPLAIN`. Compare actual plans on representative read-only queries with `EXPLAIN (ANALYZE, BUFFERS)`, which executes the query. Choose a stable grouping key and explicit time zone.
2. Create and populate the view once. Direct dashboard reads to it only after this succeeds.

```sql
CREATE MATERIALIZED VIEW reporting.daily_totals AS
SELECT (placed_at AT TIME ZONE 'UTC')::date AS day_utc,
       count(*) AS orders, sum(amount) AS gross
FROM public.orders
GROUP BY 1
WITH NO DATA;
CREATE UNIQUE INDEX daily_totals_day ON reporting.daily_totals(day_utc);
REFRESH MATERIALIZED VIEW reporting.daily_totals;
ANALYZE reporting.daily_totals;
```

3. Save this as `refresh.sql`. Reserve the advisory lock key for this view across all launchers. A transaction-scoped lock releases on commit or disconnect.

```sql
BEGIN;
SET LOCAL lock_timeout = '3s';
SET LOCAL statement_timeout = '4min';
SELECT pg_try_advisory_xact_lock(72001) AS acquired \gset
\if :acquired
  REFRESH MATERIALIZED VIEW CONCURRENTLY reporting.daily_totals;
  COMMIT;
  \echo refreshed
\else
  ROLLBACK;
  \echo skipped
\endif
```

4. Schedule `psql -X -v ON_ERROR_STOP=1 -d "$db" -f refresh.sql`, for example every five minutes. Advance the success timestamp only on exit zero with `refreshed`. Budget schedule interval plus runtime, source delay and retries for freshness.

## Pitfalls

- `WITH NO DATA` leaves the view unscannable. Concurrent refresh requires a populated view and a unique index covering all rows using plain columns. Partial and expression indexes do not qualify.
- Concurrent refresh still executes the defining query. PostgreSQL allows only one refresh per view at a time. Add `ORDER BY` to consumer queries for stable ordering.

## Result format and failure cases

See [references/background.md](references/background.md).

Sources: see [references/background.md](references/background.md).
