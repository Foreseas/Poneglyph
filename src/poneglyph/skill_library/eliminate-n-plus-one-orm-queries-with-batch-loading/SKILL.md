---
name: eliminate-n-plus-one-orm-queries-with-batch-loading
description: "use this when an API endpoint or GraphQL resolver issues one database query for a parent list and then N separate queries in a loop for child records, causing latency spikes as list size grows. Not for single-row point lookups."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, databases, orm, performance, sql, graphql"
  example-task: "Loading 50 orders triggers 51 SQL queries because each order template lazily fetches its customer row; collapse it to 2 queries."
---
# Eliminate N+1 ORM queries with eager or batch loading

## When to use / not
- Use when SQL logs or APM traces show repeated identical parameterized queries (`SELECT ... WHERE id = ?`) inside a single request.
- Not for single-record detail endpoints or write-heavy bulk inserts.

## Steps
1. Confirm the N+1 pattern by enabling per-request SQL query counting/logging or inspecting APM trace spans on a realistic multi-row dataset (e.g. 50–100 items).
2. For **ORM list endpoints**, replace lazy relationship access with explicit **eager loading**: use a separate `IN (...)` batch query (`selectinload` in SQLAlchemy, `prefetch_related` in Django, `includes` in ActiveRecord) for one-to-many relations, or `JOIN` (`joinedload`/`select_related`) for many-to-one relations.
3. For **GraphQL or composable service layers**, wrap child lookups in a **per-request DataLoader / batcher** that coalesces keys within one tick into a single `WHERE id = ANY($1)` query and maps results back in input key order.
4. Avoid **Cartesian-product row explosions** when joining multiple one-to-many tables simultaneously — prefer two clean `IN` queries over one massive multi-join.
5. Add an automated **query-count assertion test** comparing query counts across small vs. larger datasets—including across any **batch-chunk boundary**—so query counts stay bounded by batch size rather than growing linearly per row.

## Pitfalls
- Sharing a DataLoader instance across HTTP requests — leaks cached data between users and grows memory unboundedly.
- Using `JOIN` eager loading with `LIMIT` on a one-to-many relation without checking your ORM's SQL (raw joins can truncate child rows; ORMs like SQLAlchemy may wrap limited joined loads in a subquery—inspect the generated SQL).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
