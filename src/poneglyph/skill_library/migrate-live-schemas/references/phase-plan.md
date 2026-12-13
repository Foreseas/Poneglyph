# Phase plan template

Fill one row per deploy. A phase is ready to start only when the previous
phase's gate holds.

| Phase | Deploy contents | Locks and duration | Rollback | Gate before next phase |
| --- | --- | --- | --- | --- |
| Expand | Additive DDL only | Lock type, timeout, expected time on production size | Drop the added object | DDL applied, old code unaffected |
| Dual-write | Code writes old and new shape | None beyond normal writes | Turn off the flag | All write paths covered, error rate flat |
| Backfill | Batched job, separate from DDL | Row locks per batch, replica lag budget | Stop job; data is additive | Job finished, rerun changes nothing |
| Verify | Parity checks or shadow reads | Read load only | Not needed | Zero mismatches over the agreed window |
| Read cutover | Reads use new shape | None | Switch reads back | New reads correct, old reads at zero |
| Write cutover and enforce | Drop NOT NULL on the old column first, stop old writes, flip the trigger direction (new to old), validate; `SET NOT NULL` only on PostgreSQL 12+ after a valid check | Validation scan (SHARE UPDATE EXCLUSIVE), lock timeout on every statement | Resume old writes, flip the trigger back | Constraint valid, no old writes |
| Contract | Drop old column, table, field, or endpoint | Exclusive lock, usually brief | Restore from backup only | No old readers, rollback window passed |

## Worked example: rename a column

Goal: rename `users.email_address` to `users.email` with rolling deploys.

1. Expand: add `email` as nullable. No code change.
2. Dual-write: every insert and update sets both columns. Start the backfill
   only after no old-code instance remains, or keep a sync trigger: an old
   writer that updates an already backfilled row leaves a stale `email` that
   later batches (null-only) skip.
3. Backfill: in id ranges of a few thousand rows, set `email = email_address`
   where `email` is null. Only filling nulls keeps it idempotent and avoids
   overwriting values that dual-write already set.
4. Verify: count rows where the two columns differ or `email` is null; shadow
   read both and log mismatches.
5. Read cutover: code reads `email`. Write cutover: stop writing
   `email_address`, then add NOT NULL on `email` through a not yet validated
   check constraint that is validated separately, if the engine supports it.
6. Contract: once no deployed version reads `email_address`, drop it.

A shortcut some teams use is a view or generated column that exposes the old
name during the migrate phase; it still needs the same contract step.

## Lock checklist for each DDL statement

- Which lock does it take, and does it block reads, writes, or both?
- Does it rewrite or scan the whole table under that lock?
- Is there a non-blocking variant, and can it run inside a transaction?
- What happens on failure, for example an invalid index left behind?
- Is a lock timeout set so it gives up instead of queueing all traffic?
- Is any long transaction or report running that it would wait behind?
