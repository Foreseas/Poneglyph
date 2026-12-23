---
name: query-postgres-jsonb-efficiently
description: "Use this when storing and querying JSON documents in PostgreSQL jsonb columns. Covers GIN index operator classes (jsonb_ops vs jsonb_path_ops), expression indexes for single keys, containment vs ->> comparisons, updating nested keys, and when to promote fields to real columns."
metadata:
  version: "1.0.0"
  tags: "jsonb, postgres-json, gin-index, jsonb-path-ops, expression-index, postgresql"
  example-task: "Queries filtering events by payload->>'customer_id' are slow on 50M rows, and a GIN index we added is not used. Fix the indexing."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Query postgres jsonb efficiently

## Decision table

| Situation | Do |
| --- | --- |
| Filter on one known key | btree expression index on ((payload->>'customer_id')) |
| Arbitrary containment queries (@>) | GIN with jsonb_path_ops (smaller, supports @> and jsonpath @? @@) |
| Key existence (?, ?\|, ?&) | default jsonb_ops GIN |
| Field used in joins, constraints or most queries | promote to a column (generated column works) |

## Commands and code

```sql
CREATE INDEX ON events ((payload->>'customer_id'));
SELECT * FROM events WHERE payload->>'customer_id' = '42';
CREATE INDEX ON events USING gin (payload jsonb_path_ops);
SELECT * FROM events WHERE payload @> '{"type":"refund"}';
ALTER TABLE events ADD COLUMN customer_id bigint GENERATED ALWAYS AS ((payload->>'customer_id')::bigint) STORED;
UPDATE events SET payload = jsonb_set(payload, '{status}', '"done"') WHERE id = 1;
```

## Pitfalls

- A GIN index does not help ->> equality; the query must use @> or the expression index must match exactly.
- ->> returns text: comparing to a number needs a cast in both index and query.
- Every jsonb update rewrites the whole value; large documents updated often cause bloat.
- Planner statistics on jsonb keys are poor; extended stats or promoted columns improve estimates.
