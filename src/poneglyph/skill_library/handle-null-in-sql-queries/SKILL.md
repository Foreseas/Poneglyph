---
name: handle-null-in-sql-queries
description: "Use this when SQL queries give wrong results around NULL: NOT IN returning nothing, counts that ignore rows, joins dropping rows, unique constraints allowing duplicates. Covers three-valued logic, NOT EXISTS vs NOT IN, IS DISTINCT FROM, COUNT(*) vs COUNT(col), NULLS NOT DISTINCT, and aggregate behavior."
metadata:
  version: "1.0.1"
  tags: "sql-null, three-valued-logic, not-in, not-exists, is-distinct-from, aggregates, sql"
  example-task: "Report 'customers without orders' returns zero rows since a NULL customer_id appeared in orders. Fix this and audit similar queries."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle null in sql queries

## Decision table

| Situation | Do |
| --- | --- |
| Anti-join | NOT EXISTS (subquery), never NOT IN over a nullable column |
| Compare possibly-null values | a IS DISTINCT FROM b (MySQL: NOT (a <=> b)) |
| Count rows vs values | COUNT(*) counts rows, COUNT(col) skips NULLs |
| Unique should treat NULLs equal | UNIQUE NULLS NOT DISTINCT (PG 15+) or partial index |

## Commands and code

```sql
SELECT c.id FROM customer c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id);
SELECT * FROM t WHERE status IS DISTINCT FROM 'done';  -- includes NULL status
SELECT coalesce(sum(amount), 0) FROM orders WHERE false;  -- sum of no rows is NULL
CREATE UNIQUE INDEX ON t (a, b) NULLS NOT DISTINCT;
```

## Pitfalls

- x NOT IN (1, NULL) is never true: it is false when x = 1 and NULL otherwise, so no row passes.
- WHERE status != 'done' drops NULL status rows silently.
- A null-rejecting WHERE condition on a LEFT JOINed table (b.x = 5) turns it into an inner join; move it into ON. WHERE b.id IS NULL (anti-join) is fine.
- Oracle treats empty string as NULL; portable code must not rely on '' vs NULL.
