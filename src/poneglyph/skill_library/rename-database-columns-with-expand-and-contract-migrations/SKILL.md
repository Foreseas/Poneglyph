---
name: rename-database-columns-with-expand-and-contract-migrations
description: "use this when renaming or changing the type of a production database column across rolling application deploys using the multi-step expand-and-contract pattern so old and new app instances stay compatible with zero downtime. Not for offline maintenance windows."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, databases, migrations, zero-downtime, sql, deployment"
  example-task: "You need to rename `users.full_name` to `users.display_name` while old and new app containers run side by side during a rolling release."
---
# Rename database columns with expand-and-contract

## When to use / not
- Use for any destructive schema change (column rename, type change, column split) in services using rolling or canary deployments.
- Not needed when the entire application can be stopped cleanly during a scheduled maintenance window.

## Steps
1. **Step 1 — Expand:** Add the new nullable column (`display_name`) in migration 1 while leaving the old column (`full_name`) untouched; deploy this schema before any app code reads the new column.
2. **Step 2 — Dual-write:** Deploy app version A that writes to **both** `full_name` and `display_name` (or add a lightweight DB trigger if multiple services write to the table), while still reading from `full_name` (with fallback).
3. **Step 3 — Drain/sync old-only writers, then Backfill & Reconcile:** ensure all old-only app instances are drained (or covered by a DB sync trigger) before backfilling; copy historical rows in throttled batches, explicitly **handle legitimate `NULL`s and reconcile any divergent non-null rows** (`full_name IS DISTINCT FROM display_name`), then add `NOT NULL` via `NOT VALID` + `VALIDATE CONSTRAINT` if required.
4. **Step 4 — Switch reads & test mixed-version writes:** deploy app version B reading from `display_name` while still dual-writing `full_name`, and verify mixed-version concurrent writes (version A + version B) in staging so rollback remains safe.
5. **Step 5 — Contract:** First **drop `NOT NULL` on the old `full_name` column** (so new-only inserts do not fail), deploy app version C that stops writing `full_name`, verify zero reads/writes of `full_name`, and finally drop `full_name` in a separate cleanup migration.

## Pitfalls
- Running `ALTER TABLE RENAME COLUMN` in the same deploy as app code changes — crashes every running instance of the previous app version during rollout.
- Dropping the old column before all old app pods and read-replica queries have stopped referencing it.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
