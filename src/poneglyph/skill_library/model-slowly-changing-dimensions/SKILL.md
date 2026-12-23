---
name: model-slowly-changing-dimensions
description: "Use this when a warehouse needs history of changing attributes (customer address, plan, price) for correct historical reporting. Covers SCD type 1 vs type 2, valid_from/valid_to with half-open intervals, current flags, surrogate keys, dbt snapshots, point-in-time joins, and late corrections."
metadata:
  version: "1.0.0"
  tags: "scd, slowly-changing-dimensions, data-warehouse, dbt-snapshots, type-2, dimensional-modeling, history"
  example-task: "Revenue by customer segment changes retroactively when customers change segment. Model customer history correctly."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Model slowly changing dimensions

## Decision table

| Situation | Do |
| --- | --- |
| Only current value matters | type 1 overwrite |
| Reports must use the value at event time | type 2 rows with valid_from, valid_to (exclusive), is_current |
| Source has updated_at | dbt snapshot strategy timestamp; otherwise check strategy on chosen columns |
| Fact joins | join on natural key AND event_time >= valid_from AND event_time < valid_to |

## Commands and code

```sql
SELECT f.order_id, d.segment
FROM fct_orders f
JOIN dim_customer_history d
  ON d.customer_id = f.customer_id
 AND f.ordered_at >= d.valid_from
 AND f.ordered_at <  coalesce(d.valid_to, 'infinity');
-- dbt: {% snapshot customers_snapshot %} {{ config(unique_key='id', strategy='timestamp', updated_at='updated_at') }}
```

## Pitfalls

- Inclusive valid_to (BETWEEN) double-matches events at boundary timestamps; use half-open intervals.
- Hard deletes in the source are invisible to timestamp snapshots unless invalidate_hard_deletes / hard_deletes is configured.
- Back-dated corrections require rewriting history rows; decide policy explicitly.
- Type 2 on fast-changing columns explodes row counts; split those into a separate mini-dimension.
