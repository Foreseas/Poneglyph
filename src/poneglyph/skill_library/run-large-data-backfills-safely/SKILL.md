---
name: run-large-data-backfills-safely
description: "Use this when backfilling or rewriting millions of rows in a production database (new column values, data fixes, re-encryption). Covers batching by primary key ranges, transaction size, throttling against replication lag, resumability, avoiding long locks and WAL spikes, and verification."
metadata:
  version: "1.0.0"
  tags: "backfill, batch-update, data-migration, replication-lag, throttling, postgresql, mysql"
  example-task: "Backfill a new normalized_email column for 80M users without hurting production or replicas. Write the job."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Run large data backfills safely

## Decision table

| Situation | Do |
| --- | --- |
| Big table update | batches of 1k-10k rows by id range, each its own transaction |
| Replicas present | pause when replica lag exceeds a threshold |
| Must survive restarts | persist the last processed id; make each batch idempotent (WHERE normalized_email IS NULL) |
| Rows written during backfill | dual-write in app first, then backfill old rows |

## Commands and code

```python
last = load_checkpoint()
while True:
    rows = db.execute("""UPDATE users SET normalized_email = lower(trim(email))
        WHERE id > %s AND id <= %s + 5000 AND normalized_email IS NULL RETURNING id""", (last, last))
    last += 5000; save_checkpoint(last)
    if last > max_id: break
    while replica_lag_seconds() > 5: time.sleep(5)
    time.sleep(0.05)
```

## Pitfalls

- UPDATE ... WHERE id IN (SELECT ... LIMIT n) without ORDER BY rescans; range batches by indexed key are cheaper.
- A single huge UPDATE holds row locks for its duration and creates massive bloat and WAL.
- OFFSET-based batching gets slower each batch; use keyset ranges.
- Triggers and ORM hooks fire per row; disable app-side hooks or use raw SQL deliberately.
