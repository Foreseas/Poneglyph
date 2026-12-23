---
name: write-upserts-correctly
description: "Use this when inserting or updating rows atomically (sync jobs, counters, idempotent writes) in PostgreSQL, MySQL or SQL Server. Covers ON CONFLICT targets and conditions, EXCLUDED, MySQL ON DUPLICATE KEY pitfalls, MERGE race conditions, returning ids, and counter increments."
metadata:
  version: "1.0.1"
  tags: "upsert, on-conflict, merge, on-duplicate-key, idempotent-write, postgresql, mysql"
  example-task: "Our sync job does SELECT then INSERT or UPDATE and occasionally creates duplicates or loses updates. Replace it with proper upserts on PostgreSQL and SQL Server."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write upserts correctly

## Decision table

| Situation | Do |
| --- | --- |
| PostgreSQL | INSERT ... ON CONFLICT (unique cols) DO UPDATE SET col = EXCLUDED.col |
| Only update when newer | add WHERE target.updated_at < EXCLUDED.updated_at |
| MySQL | INSERT ... ON DUPLICATE KEY UPDATE col = VALUES(col) (or row alias in 8.0.19+) |
| SQL Server MERGE | add WITH (HOLDLOCK) or use UPDATE then INSERT inside a serializable transaction |

## Commands and code

```sql
INSERT INTO product (sku, name, updated_at) VALUES (:sku, :name, :ts)
ON CONFLICT (sku) DO UPDATE SET name = EXCLUDED.name, updated_at = EXCLUDED.updated_at
WHERE product.updated_at < EXCLUDED.updated_at
RETURNING id, (xmax = 0) AS inserted;
INSERT INTO counters (k, n) VALUES (:k, 1) ON CONFLICT (k) DO UPDATE SET n = counters.n + 1;
```

## Pitfalls

- ON CONFLICT needs a unique index or constraint matching the target; for a partial unique index add a WHERE predicate that implies the index predicate.
- DO NOTHING returns no row on conflict; RETURNING then yields nothing, so fetch the existing id separately.
- MySQL ON DUPLICATE KEY fires on any unique key, not just the one you meant, and burns auto-increment values.
- A single statement cannot affect the same row twice: duplicate keys in one multi-row INSERT raise an error in PostgreSQL.
