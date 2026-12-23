---
name: rerun-etl-jobs-safely
description: "Use this when building batch ETL/ELT jobs (Airflow, dbt, Spark, cron scripts) that must be safe to rerun after failures or backfills. Covers partition-overwrite instead of append, deterministic run windows from logical dates, MERGE with natural keys, staging tables and atomic swaps, and late-arriving data."
metadata:
  version: "1.0.1"
  tags: "etl, rerunnable-jobs, data-pipelines, backfill, partition-overwrite, merge, data-engineering"
  example-task: "Our nightly job appends yesterday's orders to the warehouse; reruns after failures create duplicates and backfills double-count revenue. Make it idempotent."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Rerun etl jobs safely

## Decision table

| Situation | Do |
| --- | --- |
| Daily batch by date | overwrite the target partition for the run's logical date (INSERT OVERWRITE / delete+insert in one transaction) |
| Upserts by business key | MERGE on natural key with updated_at guard |
| Multi-step loads | write to staging, validate, then atomic swap/rename or partition exchange |
| Window selection | derive from the scheduler's logical date (data_interval_start/end), never now() |

## Commands and code

```sql
BEGIN;
DELETE FROM fact_orders WHERE order_date = :ds;
INSERT INTO fact_orders SELECT ... FROM staging_orders WHERE order_date = :ds;
COMMIT;
-- Spark: spark.conf.set('spark.sql.sources.partitionOverwriteMode', 'dynamic')
-- df.write.mode('overwrite').insertInto('fact_orders')  (positional: select columns in table order)
```

## Pitfalls

- Spark's default static overwrite deletes all partitions matching the partition spec (the whole table if none is given); in dynamic mode a rerun that yields zero rows leaves the old partition in place.
- Using now() in queries makes reruns process a different window.
- Late data for already-closed partitions needs a lookback window (reprocess last N days).
- Side effects (emails, API calls) inside ETL are not idempotent; move them out or record sent state.
